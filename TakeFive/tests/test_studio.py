"""Exercise the actual loopback boundary without starting a browser or sending a model request."""
from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

from generation import studio
from takefive import studio_data as data


class StudioTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base=Path(tmp.name).resolve()
        self.addCleanup(patch.stopall)
        patch.object(studio,"CACHE",base).start()
        patch.object(studio,"SERIES",base/"series").start()
        patch.object(studio,"DIRECT_RUNS",base/"direct-guide").start()
        self.root=base
        self.http=studio.server()
        self.thread=Thread(target=self.http.serve_forever,daemon=True,kwargs=dict(poll_interval=.02))
        self.thread.start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)

    def fetch(self,path="",payload=None,headers=None):
        with_connection=HTTPConnection("127.0.0.1",self.http.server_port,timeout=3)
        try:
            with_connection.request("GET" if payload is None else "POST",self.http.prefix+path,
                                    None if payload is None else json.dumps(payload),headers=headers or {})
            response=with_connection.getresponse()
            return response.status,response.read(),response.getheader("Content-Range")
        finally:
            with_connection.close()

    def test_editor_prioritizes_the_retained_take_and_preserves_visual_observations(self):
        observations=[dict(shot="shot001",issue="Action uncertain. Check the case.")]
        (self.root/"run.json").write_text(json.dumps(dict(review_flags=observations)))
        early=dict(inspection=dict(review=["speech timing"],dialogue=dict(mouth_lag_frames=-7)))
        good=dict(inspection=dict(review=[]))
        drift=dict(inspection=dict(review=["locked camera drift"]))
        selection=dict(selected=dict(shot001=0,shot002=1,shot003=1),
                       attempts=dict(shot001=[early,good],shot002=[early,good],shot003=[good,drift]))
        (self.root/"take-selection.json").write_text(json.dumps(selection))
        report=data.costs(self.root)
        self.assertEqual(report["flags"],observations)
        self.assertEqual([f["shot"] for f in report["selected_concerns"]],["shot001","shot003"])
        self.assertIn("7 frames early",report["selected_concerns"][0]["issue"])

    def test_picture_check_is_visible_when_stopped_before_motion(self):
        notes=[dict(shot="shot002",frame=51,issue="Check the scale in the ending photo.")]
        (self.root/"review-flags.json").write_text(json.dumps(notes))
        self.assertEqual(data.costs(self.root)["flags"],notes)
        (self.root/"run.json").write_text(json.dumps(dict(review_flags=[])))
        self.assertEqual(data.costs(self.root)["flags"],[])

    def test_local_address_and_browser_origin(self):
        self.assertIn(b"TakeFive Studio",self.fetch()[1])
        self.assertEqual(self.fetch(headers={"Host":"example.org"})[0],403)
        self.assertEqual(self.fetch("../studio.py")[0],404)
        self.assertEqual(self.fetch("status",{})[0],403)
        headers={"Origin":"http://other-site.invalid","Content-Type":"application/json"}
        self.assertEqual(self.fetch("status",{},headers)[0],403)
        headers["Origin"]="http://127.0.0.1:"+str(self.http.server_port)
        self.assertFalse(json.loads(self.fetch("status",{},headers)[1])["running"])

    def test_range_requests_are_bounded_and_scoped(self):
        video=self.root/"series"/"review.mp4"
        video.parent.mkdir()
        video.write_bytes(b"0123456789")
        route=self.http.studio.media(video)
        self.assertEqual(self.fetch(route,headers={"Range":"bytes=3-6"}),(206,b"3456","bytes 3-6/10"))
        self.assertEqual(self.fetch(route,headers={"Range":"bytes=-2"})[1],b"89")
        self.assertEqual(self.fetch(route,headers={"Range":"bytes=22-"})[0],416)
        self.assertIsNone(self.http.studio.media(Path(__file__)))
        video.write_bytes(b"longer replacement")
        self.assertEqual(self.fetch(route)[0],404)
        for key in ("../TakeFive","unit/e01/..","g/../unit/e01/cut-01"):
            with self.assertRaises(ValueError):
                data.lookup(key)

    def test_explicit_remote_authorization_and_filename_isolation(self):
        text="  The Jeep goes past Zoë.\r\nThe dinosaur follows.\r\n"
        draft=dict(action="create",text=text)
        args=studio.command(draft)
        self.assertEqual(Path(args[3]).name,"make_film.py")
        self.assertNotIn("--submit",args)
        self.assertEqual(args[-3:],["--through","film","--preview"])
        source=Path(args[4])
        self.assertTrue(source.is_relative_to(self.root))
        self.assertEqual(source.read_bytes(),text.encode("utf8"))
        remote=dict(draft,submit=True,budget=".25")
        with self.assertRaisesRegex(ValueError,"Approve"):
            studio.command(remote)
        self.assertEqual(studio.command(dict(remote,send=True))[-2:],["--submit","--budget-usd=.25"])
        self.assertEqual(studio.command(dict(remote,send=True,uncapped=True))[-2:],["--submit","--uncapped"])
        guides=studio.command(dict(remote,send=True,through="guides"))
        self.assertEqual(guides[guides.index("--through")+1],"guides")
        self.assertIn("--run-generated",guides)
        self.assertNotIn("--run-generated",studio.command(dict(remote,send=True,through="plan")))
        with self.assertRaisesRegex(ValueError,"how far"):
            studio.command(dict(draft,through="frames"))
        with self.assertRaises(ValueError):
            self.http.studio.uploaded(".exe",b"bad")

    def test_phone_copy_uses_the_current_movie_without_directing_or_rendering(self):
        form=dict(key="first/e01/cut-10",token="test",action="export")
        folder=data.projects.PROJECTS/form["key"]
        with patch.object(data,"fresh",return_value=(folder,{})), patch.object(data,"revision"), \
             patch.object(data.projects,"up_to_date",return_value=True) as ready:
            for choice,flag in ((False,"--score"),(True,"--social"),("false","--score")):
                args=studio.command(dict(form,captions=choice))
                self.assertEqual(args[-3:],["--project",str(folder),flag])
                self.assertNotIn("--render-changes",args)
                self.assertNotIn("--run-director",args)
            ready.return_value=False
            with self.assertRaisesRegex(ValueError,"Render the saved changes"):
                studio.command(form)

    def test_revised_script_starts_a_guide_and_saved_render_never_directs(self):
        cut=data.projects.PROJECTS/"first/e01/cut-10"
        sample=dict(key="first/e01/cut-10",token="test",text="A new idea.")
        with patch.object(data,"fresh",return_value=(cut,{})):
            with self.assertRaisesRegex(ValueError,"Choose a project action"):
                studio.command(dict(sample,action="overwrite"))
            guide=studio.command(dict(sample,action="new"))
            self.assertEqual(Path(guide[3]).name,"make_film.py")
            self.assertNotIn("--project",guide)
            self.assertNotIn("--submit",guide)
            render=studio.command(dict(sample,action="render"))
            self.assertIn("--render-changes",render)
            self.assertEqual(render[render.index("--project")+1],str(cut))
            self.assertNotIn("--director-model",render)
            self.assertNotIn("--run-director",render)

    def test_new_film_serves_only_the_expected_local_outputs(self):
        paths=(studio.DIRECT_RUNS/"film-example/film.mp4",studio.DIRECT_RUNS/"build-example/guide.blend",
               studio.DIRECT_RUNS/"run-example/response.bin",studio.SERIES/"film.mp4")
        for path in paths:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(path.name.encode())
        movie,guide,response,other=paths
        lines=[f"Last completed movie {movie}\n",f"Editable guide {guide}\n",
               f"Editable guide {response}\n",f"Last completed movie {other}\n"]
        with patch.object(studio.subprocess,"Popen") as create:
            child=create.return_value.__enter__.return_value
            child.stdout=lines
            child.wait.return_value=0
            self.http.studio.process([],dict(action="create",submit=True))
        self.assertEqual(self.fetch(self.http.studio.status["movie"])[1],b"film.mp4")
        self.assertEqual(self.fetch(self.http.studio.status["guide"])[1],b"guide.blend")
        self.assertIsNone(self.http.studio.media(response))
