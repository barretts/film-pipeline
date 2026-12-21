"""Everyday drop launcher. The renderer remains the standard episodes.run path."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"generation"))
import episode_start as start
from takefive.script import dump


class DropTests(unittest.TestCase):
    def test_editable_phone_export_checks_the_selected_finished_revision(self):
        import editable
        info={"episode":4,"published":{"sha256":"selected"}}
        args=SimpleNamespace(score=True,social=False,through="film",sample=None,forecast=False)
        with patch.object(editable,"_start",return_value=Path("cut")) as run, \
             patch.object(editable.projects,"open_project",return_value=info), \
             patch.object(editable.projects,"up_to_date",return_value=True) as ready, \
             patch.object(editable.projects,"revision",return_value=Path("saved")), \
             patch.object(editable,"read_json",return_value={"sha256":"selected"}) as receipt, \
             patch.object(start.episodes,"deliver",return_value=Path("episode.mp4")) as deliver:
            for captions in (False,True):
                args.social=captions
                self.assertEqual(editable.start(args),Path("cut"))
                self.assertFalse(run.call_args.args[0].score or run.call_args.args[0].social)
                source,options=deliver.call_args.args
                self.assertEqual(source,Path("saved"))
                self.assertEqual((options.episode,options.social,options.defer_publication),(4,captions,True))
            deliver.reset_mock()
            receipt.return_value={"sha256":"other"}
            with self.assertRaisesRegex(ValueError,"no longer match"):
                editable.start(args)
            ready.return_value=False
            with self.assertRaisesRegex(ValueError,"Render the saved"):
                editable.start(args)
            args.forecast=True
            with self.assertRaisesRegex(ValueError,"Finished film"):
                editable.start(args)
            deliver.assert_not_called()

    def test_studio_uses_local_direction_and_optional_alignment(self):
        import argparse
        cli = argparse.ArgumentParser()
        start.episodes.options(cli)
        args = cli.parse_args(["--studio"])
        with patch("takefive.alignment.HOME",self.home):
            preset = start.episodes.studio_options(args)
            self.assertTrue(preset.scene_director)
            self.assertEqual(preset.director_model,"local")
            self.assertEqual(preset.speech_handles,["all"])
            self.assertEqual(args.speech_handles,[])
            self.assertFalse(preset.align_words)
            (self.home/"base.en.pt").touch()
            args.reuse_direction = Path("saved.json")
            preset = start.episodes.studio_options(args)
            self.assertTrue(preset.align_words)
            self.assertIsNone(preset.director_model)
            args.director_model = "example/paid"
            with self.assertRaisesRegex(ValueError,"local direction"):
                start.episodes.studio_options(args)

    def test_drop_can_start_director_and_open_local_review(self):
        with patch.object(sys.stdin,"isatty",return_value=True), \
                patch("builtins.input",side_effect=["4","R"]), \
                patch.object(start,"produce",return_value=("movie",self.home)) as run, \
                patch.object(start.os,"startfile",create=True) as open_file:
            start.start(self.options)
        self.assertEqual(run.call_args.args[-1],"preview")
        self.assertTrue(run.call_args.args[0].studio)
        open_file.assert_called_once_with(self.home/"review.html")

    def test_explorer_offers_rehearsal_preview_and_production_with_or_without_ai(self):
        for i,mode in enumerate(("preview","guides","production")*2,1):
            options = SimpleNamespace(**vars(self.options),studio=False)
            with self.subTest(choice=i), patch.object(sys.stdin,"isatty",return_value=True), \
                    patch("builtins.input",side_effect=[str(i),""]), \
                    patch.object(start,"produce",return_value=("movie",self.home)) as run:
                start.start(options)
                opts,jobs,actual = run.call_args.args
                self.assertEqual(actual,mode)
                self.assertEqual(opts.studio,i>3)
                self.assertEqual(getattr(opts,"studio_menu",False),i>3)
                self.assertEqual(jobs,[("my-hotel",1,self.scripts[0])])

    def test_local_menu_reuses_only_compatible_completed_directions_for_that_episode(self):
        opts = SimpleNamespace(studio_menu=True,reuse_direction=None,reuse_unchanged=False)
        folder = self.home/"e01"
        source = folder/("a"*16)/"director.json"
        source.parent.mkdir(parents=True)
        saved = dict(version=2,model="local/planner.gguf",dependencies={"shot001":"key"})
        dump(source,dict(scene_direction=saved))
        start.continue_direction(opts,folder)
        self.assertIsNone(opts.reuse_direction)
        dump(folder/"current.json",dict(version=source.parent.name))
        for change in [dict(version=1),dict(legacy_seeds=True),dict(model="local"),dict(dependencies={})]:
            dump(source,dict(scene_direction={**saved,**change}))
            start.continue_direction(opts,folder)
            self.assertFalse(opts.reuse_unchanged)
        dump(source,dict(scene_direction=saved))
        opts.studio_menu = False
        start.continue_direction(opts,folder)
        self.assertFalse(opts.reuse_unchanged)
        opts.studio_menu = True
        opts.reuse_direction = self.home/"explicit.json"
        start.continue_direction(opts,folder)
        self.assertEqual(opts.reuse_direction,self.home/"explicit.json")
        self.assertFalse(opts.reuse_unchanged)
        opts.reuse_direction = None
        start.continue_direction(opts,folder)
        self.assertEqual(opts.reuse_direction,source)
        self.assertTrue(opts.reuse_unchanged)

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name)
        self.show = self.home/"My Hotel"
        self.show.mkdir()
        self.scripts = [self.show/f for f in ("01.txt","Episode 2 - The Lift.txt","Flowers.txt")]
        for f in self.scripts:
            f.write_text(f.stem,encoding="utf-8-sig")
        self.options = SimpleNamespace(out=self.home/"series",library=self.home/"actors",seed=None,
            through="film",episode_files=self.scripts[:1],story=None,episode=1,series=None,preview=False,
            score=False,social=False,sample=None,extend=None)

    def test_folder_series_number_and_order(self):
        jobs = start.scripts(self.scripts[:2][::-1])
        self.assertEqual(jobs,[("my-hotel",1,self.scripts[0]),("my-hotel",2,self.scripts[1])])
        self.assertEqual(start.scripts(self.scripts[2:]),[("flowers",1,self.scripts[2])])
        with self.assertRaisesRegex(ValueError,"Two scripts"):
            start.scripts([self.scripts[0]]*2)

    def test_watch_check_uses_linked_cut_and_verifies_both_movies(self):
        from takefive.review import watch_source, episode_folder
        folder = self.home/"my-hotel"/"e01"
        watch = self.home/"Watch"/"my-hotel"/"01-preview.mp4"
        watch.parent.mkdir(parents=True)
        watch.write_bytes(b"same picture")
        for char in ("a","b"):
            project = folder/(char*16)
            movie = project/"exports"/"score"/"episode.mp4"
            movie.parent.mkdir(parents=True)
            movie.write_bytes(watch.read_bytes())
            dump(movie.parent/"delivery.json",{"files":{"episode.mp4":start.checksum(movie)}})
            dump(project/"run.json",{})
            (project/"review.html").write_text("review")
            if char=="a":
                first = movie
                start.watch_link(project,movie,watch)
        dump(folder/"current.json",{"version":"b"*16})
        self.assertEqual(watch_source(watch),first.resolve())
        self.assertEqual(episode_folder(watch),first.resolve().parents[2])
        first.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"changed reference"):
            watch_source(watch)
        watch.write_bytes(b"unrelated")
        with self.assertRaisesRegex(ValueError,"does not match"):
            watch_source(watch)
        watch.with_suffix(".html").write_text('<a href="../../elsewhere/review.html">Look</a>')
        with self.assertRaisesRegex(ValueError,"Cannot identify"):
            watch_source(watch)
        watch.with_suffix(".html").unlink()
        with self.assertRaisesRegex(ValueError,"matching HTML"):
            watch_source(watch)

    def test_rehearsal_review_stays_on_blender_after_a_finished_preview(self):
        from takefive.screenplay import screenplay
        self.options.reuse_direction = None
        self.options.reuse_unchanged = False
        p = self.options.out/"my-hotel"/"e01"/("a"*16)
        draft = p/"blocking"/"preview.mp4"
        draft.parent.mkdir(parents=True)
        draft.write_bytes(b"clay rehearsal")
        (p/"film.mp4").write_bytes(b"finished picture")
        plan = screenplay("Cast May (Kristin): Black hair\nINT. Bar\n[beat:truth]\nMay: It's mine!")
        dump(p/"director.json",plan)
        dump(p/"scene.json",plan)
        dump(p/"render.json",{"timing":{"starts":[0],"lengths":[24],"frames":24}})
        completed = start.write(p,selectors={"May":"hotel-may@abcd1234abcd1234"})
        before = completed.read_bytes()
        with patch.object(start,"ROOT",self.home), \
                patch.object(start.episodes,"run",return_value=draft), \
                patch.object(start.episodes,"publish") as publish, \
                patch.object(start,"save_actor") as save, \
                patch.object(sys.stdin,"isatty",return_value=True), \
                patch("builtins.input",side_effect=["5","R"]), \
                patch.object(start.os,"startfile",create=True) as opened:
            start.start(self.options)
        publish.assert_not_called()
        save.assert_not_called()
        review = p/"rehearsal.html"
        opened.assert_called_once_with(review)
        self.assertIn('src="blocking/preview.mp4"',review.read_text(encoding="utf8"))
        self.assertEqual(completed.read_bytes(),before)
        copy = self.options.out/"Watch"/"my-hotel"/"01-blender.mp4"
        self.assertEqual(copy.read_bytes(),draft.read_bytes())
        self.assertIn(p.name+"/rehearsal.html",copy.with_suffix(".html").read_text())

    def test_production_keeps_a_verified_watch_copy_and_saves_the_cast(self):
        def render(text,args):
            self.assertTrue(args.defer_publication)
            self.assertEqual((text,args.series,args.episode,args.seed),("01","my-hotel",1,4101))
            self.assertTrue(args.score)
            self.assertFalse(args.preview)
            p = args.out/args.series/"e01"/("a"*16)
            out = p/"exports"/"score"/"episode.mp4"
            out.parent.mkdir(parents=True)
            out.write_bytes(b"selected")
            (p/"review.html").write_text("review")
            dump(p/"continuity.json",{"people":{"Nora":{}}})
            return out
        with patch.object(start.episodes,"run",side_effect=render), \
                patch.object(start,"save_actor",return_value="my-hotel-nora@abcdef1234567890") as save, \
                patch.object(start,"write") as review:
            film,project = start.produce(self.options,start.scripts(self.scripts[:1]),"production")
        review.assert_called_once_with(project,project/"exports"/"score"/"episode.mp4",
                                        selectors={"Nora":"my-hotel-nora@abcdef1234567890"})
        self.assertIn(project.name+"/review.html",film.with_suffix(".html").read_text())
        self.assertEqual(start.episodes.current(project.parent),project)
        start.watch_link(project,film,film)
        film.with_suffix(".html").write_text("a separate page")
        with self.assertRaisesRegex(ValueError,"Another file"):
            start.watch_link(project,film,film)
        self.assertEqual(film.read_bytes(),b"selected")
        self.assertEqual(film.name,"01.mp4")
        save.assert_called_once_with(project,self.options.library,"Nora","my-hotel-nora")
        other = self.home/"new.mp4"
        other.write_bytes(b"later")
        with self.assertRaisesRegex(ValueError,"matching Watch"):
            start.watch_link(project,other,film)
        start.watch_copy(other,film)
        start.watch_copy(other,film)
        self.assertEqual(film.read_bytes(),b"later")
        self.assertEqual([p.read_bytes() for p in (film.parent/"Earlier").iterdir()],[b"selected"])

    def test_failed_delivery_does_not_replace_the_previous_story(self):
        folder = self.home/"out"/"show"/"e01"
        before,after = folder/("a"*16),folder/("b"*16)
        before.mkdir(parents=True)
        after.mkdir()
        start.episodes.publish(before)
        dump(after/"scene.json",{})
        with patch("takefive.review.review",return_value={"picture_warnings":["black"]}), \
                self.assertRaisesRegex(ValueError,"before sharing"):
            start.episodes.deliver(after,self.options)
        self.assertEqual(start.episodes.current(folder),before)
        with patch("takefive.review.review",return_value={"picture_warnings":[]}), \
                patch("takefive.dailies.write",return_value=after/"review.html"):
            self.options.defer_publication = True
            start.episodes.deliver(after,self.options)
            self.assertEqual(start.episodes.current(folder),before)
            self.options.defer_publication = False
            start.episodes.deliver(after,self.options)
            self.assertEqual(start.episodes.current(folder),after)

    def test_missing_previous_episode_stops_before_spending_gpu_time(self):
        with patch.object(start.episodes,"run") as render,self.assertRaisesRegex(ValueError,"Make 01.txt"):
            start.produce(self.options,start.scripts(self.scripts[1:2]),"preview")
        render.assert_not_called()

    def test_drop_uses_preview_by_default_and_explicit_commands_do_not_prompt(self):
        for explicit in (False,True):
            self.options.preview = explicit
            with patch.object(sys.stdin,"isatty",return_value=True), \
                    patch("builtins.input",side_effect=["",""]) as ask, \
                    patch.object(start,"produce",return_value=("movie","revision")) as run:
                start.start(self.options)
                self.assertEqual(run.call_args.args[-1],"preview")
                self.assertEqual(ask.call_count,0 if explicit else 2)
