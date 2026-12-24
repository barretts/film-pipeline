"""Exercise working folders with disposable stand-ins, without invoking a model."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from takefive import projects
from takefive.finishing import checksum
from takefive.script import dump


def finished(path, label):
    (path/"blocking").mkdir(parents=True)
    for rel in projects.FILES:
        (path/rel).write_bytes(f"{label} {rel}".encode())
    dump(path/"director.json",{"title":label,"shots":[]})
    dump(path/"render.json",{"width":360})
    dump(path/"run.json",dict(input_sha256=checksum(path/"input.txt"),seed=46,
                             sha256=checksum(path/"film.mp4")))
    return path


class Projects(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.root = self.work/"Projects"
        self.a = finished(self.work/"render"/"a","First")
        self.b = finished(self.work/"render"/"b","Second")
        self.cut = self.create(self.a)

    def create(self,src,**kw):
        return projects.create(src,series="Four",episode=1,root=self.root,**kw)

    def read(self,cut):
        return projects.open_project(cut,self.root)

    def test_replay_restores_settings_and_checks_bytes(self):
        meta = self.read(self.cut)
        self.assertEqual(meta["settings"]["seed"],46)
        self.assertEqual(projects.revision(self.cut,meta),self.a)
        self.assertTrue(projects.up_to_date(self.cut,meta))
        (self.cut/"film.mp4").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError,"changed"):
            projects.up_to_date(self.cut,meta)

    def test_edit_import_and_reopen(self):
        info = self.read(self.cut)
        name = projects.attach(self.cut,self.a/"mix.wav",{".wav"})
        edits = {"recording":{"line":name},"motion":{"departure":"pause"}}
        saved = projects.save_edits(self.cut,info,edits,root=self.root)
        self.assertEqual(saved,self.read(self.cut))
        with self.assertRaisesRegex(ValueError,"changed"):
            projects.save_edits(self.cut,info,{},root=self.root)
        self.assertFalse(projects.up_to_date(self.cut,saved))
        (self.cut/"stage.blend").write_bytes(b"my camera")
        key = projects.edit_key(self.cut,saved)
        update = projects.accept(self.cut,saved,self.b,key,root=self.root)
        self.assertTrue(projects.up_to_date(self.cut,update))
        self.assertEqual((self.cut/"stage.blend").read_bytes(),b"my camera")
        self.assertEqual(projects.imported(self.cut,name).read_bytes(),(self.a/"mix.wav").read_bytes())
        with self.assertRaisesRegex(ValueError,"Invalid import"):
            projects.imported(self.cut,"../outside.wav")
        self.assertEqual(projects.revision(self.cut,update,"origin"),self.a)
        self.assertEqual(projects.revision(self.cut,update),self.b)

    def test_overwrite_preserves_edits_made_while_directing(self):
        old = self.read(self.cut)
        before = projects.working_copy(self.cut)
        (self.cut/"source.txt").write_text("Rewrite during a long render")
        with self.assertRaisesRegex(ValueError,"changed during rendering"):
            self.create(self.b,overwrite=(self.cut,old),guard=before)
        self.assertEqual((self.cut/"source.txt").read_text(),"Rewrite during a long render")
        self.assertEqual(self.read(self.cut),old)

    def test_fresh_sibling_preserves_manual_edits_and_episode(self):
        (self.cut/"stage.blend").write_bytes(b"my camera")
        before = {p.name:checksum(p) for p in self.cut.iterdir()}
        fresh = self.create(self.b)
        self.assertNotEqual(fresh,self.cut)
        self.assertEqual(self.read(fresh)["episode"],1)
        self.assertEqual(self.read(fresh)["edits"],{})
        self.assertEqual(before,{p.name:checksum(p) for p in self.cut.iterdir()})
        (fresh/"stage.blend").write_bytes(b"new camera")
        self.assertEqual((self.cut/"stage.blend").read_bytes(),b"my camera")
        self.assertNotEqual((self.b/"blocking/stage.blend").read_bytes(),b"new camera")

    def test_overwrite_never_retargets_sequel(self):
        sequel = projects.create(self.b,series="four",episode=2,root=self.root,previous=self.a)
        saved = projects.save_edits(self.cut,self.read(self.cut),{"old":"data"},root=self.root)
        same = self.create(self.b,overwrite=(self.cut,saved))
        self.assertEqual(self.cut,same)
        self.assertEqual(self.read(same)["edits"],{})
        self.assertEqual(self.read(same)["title"],"Second")
        self.assertEqual(projects.revision(sequel,self.read(sequel),"previous"),self.a)
        self.assertTrue((self.a/"input.txt").exists())

    def test_no_overwrite_on_bad_input_interruption_or_foreign_file(self):
        src = self.read(self.cut)
        with patch.object(projects,"_swap",side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.create(self.b,overwrite=(self.cut,src))
        self.assertEqual(src,self.read(self.cut))
        (self.cut/"family.txt").write_text("leave alone")
        with self.assertRaisesRegex(ValueError,"family.txt"):
            self.create(self.b,overwrite=(self.cut,src))
        self.assertEqual(src,self.read(self.cut))
        (self.b/"film.mp4").write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError,"changed"):
            self.create(self.b,overwrite=(self.cut,src))
        self.assertEqual(src,self.read(self.cut))

    def test_rollback_between_swaps_and_recovery_on_open(self):
        info = self.read(self.cut)
        real = Path.rename
        def fail(what,where):
            if what.name=="new":
                raise OSError("simulated busy folder")
            return real(what,where)
        with patch.object(Path,"rename",fail), self.assertRaises(OSError):
            self.create(self.b,overwrite=(self.cut,info))
        self.assertEqual(self.read(self.cut),info)
        self.cut.rename(self.cut.with_name(".restore-"+self.cut.name))
        self.assertEqual(self.read(self.cut),info)

    def test_reject_unrelated_directories_or_switched_target(self):
        stranger = self.cut.parent/"other"
        stranger.mkdir()
        for target in [self.root,self.cut.parent,self.work,stranger,self.cut/"..",
                       self.cut.parent/".."/"e01"/self.cut.name]:
            with self.subTest(target=target),self.assertRaises(ValueError):
                self.create(self.b,overwrite=(target,self.read(self.cut)))
        with patch.object(projects,"_redirect",side_effect=lambda p:p==self.cut.parent):
            with self.assertRaises(ValueError):
                self.create(self.b)

    def test_manual_stage_or_prompt_change_while_rendering(self):
        info = self.read(self.cut)
        key = projects.edit_key(self.cut,info)
        (self.cut/"stage.blend").write_bytes(b"manual")
        self.assertFalse(projects.up_to_date(self.cut,info))
        with self.assertRaisesRegex(ValueError,"changed"):
            projects.accept(self.cut,info,self.b,key,root=self.root)
        self.assertEqual(self.read(self.cut),info)
        self.assertEqual((self.cut/"stage.blend").read_bytes(),b"manual")

    def test_rehearsal_preserves_last_watchable_movie(self):
        info = self.read(self.cut)
        base = self.work/"guides"
        (base/"blocking").mkdir(parents=True)
        for rel in ("blocking/preview.mp4","blocking/stage.blend","input.txt","render.json","director.json"):
            (base/rel).write_bytes((self.b/rel).read_bytes())
        step = projects.accept(self.cut,info,base,projects.edit_key(self.cut,info),root=self.root)
        self.assertTrue(projects.up_to_date(self.cut,step,"guides"))
        self.assertFalse(projects.up_to_date(self.cut,step,"film"))
        self.assertEqual(projects.film(self.cut,step).read_bytes(),(self.a/"film.mp4").read_bytes())
