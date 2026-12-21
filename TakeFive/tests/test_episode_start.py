"""Blender-first launcher routes and saved-film exports."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"generation"))
import direct_guide
import episode_start as start
import episodes
import make_film
from takefive.dailies import watch_link, write
from takefive.finishing import checksum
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
             patch.object(episodes,"deliver",return_value=Path("episode.mp4")) as deliver:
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

    def test_every_new_script_reaches_the_blender_director_without_rewriting(self):
        prose = " An open Jeep crosses the jungle. \r\nAn Allosaurus follows. \r\n"
        marked = "INT. Office\r\nAda: Wait for the train.\r\n"
        for source, text in zip(self.scripts[:2], (prose, marked), strict=True):
            source.write_bytes(text.encode("utf-8"))
            for arguments in ([str(source)], ["--episode-files", str(source)], ["--editable", str(source)]):
                with self.subTest(arguments=arguments), \
                        patch.object(sys, "argv", ["make_film.py", *arguments]), \
                        patch.object(direct_guide, "from_text") as direction, \
                        patch.object(episodes, "run") as render:
                    make_film.main()
                direction.assert_called_once()
                self.assertEqual(direction.call_args.args[0], text)
                self.assertFalse(direction.call_args.args[1].submit)
                render.assert_not_called()

    def test_explorer_pick_and_saved_project_redirection_use_the_same_director(self):
        source = self.scripts[0]
        project = self.home / "saved"
        project.mkdir()
        prompt = "Drive past the old pier."
        (project/"source.txt").write_text(prompt, encoding="utf-8")
        for arguments, expected in ((["--episode-files"], source.read_bytes().decode("utf-8")),
                                    (["--project", str(project), "--run-director", "new"], prompt)):
            with self.subTest(arguments=arguments), \
                    patch.object(sys, "argv", ["make_film.py", *arguments]), \
                    patch.object(sys.stdin, "isatty", return_value=True), \
                    patch.object(start, "pick", return_value=[source]), \
                    patch.object(direct_guide, "from_text") as direction:
                make_film.main()
            direction.assert_called_once()
            self.assertEqual(direction.call_args.args[0], expected)

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name)
        self.show = self.home/"My Hotel"
        self.show.mkdir()
        self.scripts = [self.show/f for f in ("01.txt","Episode 2 - The Lift.txt","Flowers.txt")]
        for f in self.scripts:
            f.write_text(f.stem,encoding="utf-8-sig")
        self.options = SimpleNamespace(through="film", episode=1, score=False, social=False)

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
            dump(movie.parent/"delivery.json",{"files":{"episode.mp4":checksum(movie)}})
            dump(project/"run.json",{})
            (project/"review.html").write_text("review")
            if char=="a":
                first = movie
                watch_link(project,movie,watch)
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
        p = self.home/"my-hotel"/"e01"/("a"*16)
        draft = p/"blocking"/"preview.mp4"
        draft.parent.mkdir(parents=True)
        draft.write_bytes(b"clay rehearsal")
        (p/"film.mp4").write_bytes(b"finished picture")
        plan = screenplay("Cast May (Kristin): Black hair\nINT. Bar\n[beat:truth]\nMay: It's mine!")
        dump(p/"director.json",plan)
        dump(p/"scene.json",plan)
        dump(p/"render.json",{"timing":{"starts":[0],"lengths":[24],"frames":24}})
        completed = write(p,selectors={"May":"hotel-may@abcd1234abcd1234"})
        before = completed.read_bytes()
        review = write(p, draft)
        self.assertEqual(review, p/"rehearsal.html")
        self.assertIn('src="blocking/preview.mp4"',review.read_text(encoding="utf8"))
        self.assertEqual(completed.read_bytes(),before)

    def test_watch_copy_keeps_the_previous_finished_film(self):
        watch = self.home/"Watch"/"01.mp4"
        original = self.home/"first.mp4"
        original.write_bytes(b"selected")
        start.watch_copy(original, watch)
        next_cut = self.home/"second.mp4"
        next_cut.write_bytes(b"later")
        start.watch_copy(next_cut, watch)
        start.watch_copy(next_cut, watch)
        self.assertEqual(watch.read_bytes(), b"later")
        self.assertEqual([p.read_bytes() for p in (watch.parent/"Earlier").iterdir()], [b"selected"])

    def test_failed_delivery_does_not_replace_the_previous_story(self):
        folder = self.home/"out"/"show"/"e01"
        before,after = folder/("a"*16),folder/("b"*16)
        before.mkdir(parents=True)
        after.mkdir()
        episodes.publish(before)
        dump(after/"scene.json",{})
        with patch("takefive.review.review",return_value={"picture_warnings":["black"]}), \
                self.assertRaisesRegex(ValueError,"before sharing"):
            episodes.deliver(after,self.options)
        self.assertEqual(episodes.current(folder),before)
        with patch("takefive.review.review",return_value={"picture_warnings":[]}), \
                patch("takefive.dailies.write",return_value=after/"review.html"):
            self.options.defer_publication = True
            episodes.deliver(after,self.options)
            self.assertEqual(episodes.current(folder),before)
            self.options.defer_publication = False
            episodes.deliver(after,self.options)
            self.assertEqual(episodes.current(folder),after)
