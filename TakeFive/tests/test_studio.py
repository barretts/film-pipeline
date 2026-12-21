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
        draft=dict(action="create",series="First",text="Story from a writer.",floor="sketch")
        with self.assertRaisesRegex(ValueError,"drawing|PNG"):
            studio.command(draft,{})
        upload=self.http.studio.uploaded(".png",b"test upload")["upload"]
        uploads=self.http.studio.uploads
        draft["floor"]=upload
        args=studio.command(draft,uploads)
        self.assertIn("local",args)
        self.assertNotIn("--director-budget",args)
        self.assertIn(str(uploads[upload]),args)
        self.assertTrue(uploads[upload].is_relative_to(self.root))
        remote=dict(draft,director=studio.REMOTE[0],budget=.25)
        with self.assertRaisesRegex(ValueError,"approve"):
            studio.command(remote,uploads)
        with self.assertRaises(ValueError):
            studio.command(dict(remote,send=True,budget=float("nan")),uploads)
        self.assertIn("--director-budget",studio.command(dict(remote,send=True),uploads))
        with self.assertRaises(ValueError):
            self.http.studio.uploaded(".exe",b"bad")

    def test_phone_copy_uses_the_current_movie_without_directing_or_rendering(self):
        form=dict(key="first/e01/cut-10",token="test",action="export")
        folder=data.projects.PROJECTS/form["key"]
        with patch.object(data,"fresh",return_value=(folder,{})), patch.object(data,"revision"), \
             patch.object(data.projects,"up_to_date",return_value=True) as ready:
            for choice,flag in ((False,"--score"),(True,"--social"),("false","--score")):
                args=studio.command(dict(form,captions=choice),{})
                self.assertEqual(args[-3:],["--project",str(folder),flag])
                self.assertNotIn("--render-changes",args)
                self.assertNotIn("--run-director",args)
            ready.return_value=False
            with self.assertRaisesRegex(ValueError,"Render the saved changes"):
                studio.command(form,{})

    def test_overwrite_names_folder_render_never_directs(self):
        cut=data.projects.PROJECTS/"first/e01/cut-10"
        sample=dict(key="first/e01/cut-10",token="test",text="A new idea.")
        with patch.object(data,"fresh",return_value=(cut,{})):
            with self.assertRaisesRegex(ValueError,"exact production"):
                studio.command(dict(sample,action="overwrite",confirm="first/e01/cut-01"),{})
            ready=studio.command(dict(sample,action="overwrite",confirm=sample["key"]),{})
            self.assertIn("--run-director",ready)
            render=studio.command(dict(sample,action="render"),{})
            self.assertIn("--render-changes",render)
            self.assertNotIn("--director-model",render)
            self.assertNotIn("--run-director",render)
