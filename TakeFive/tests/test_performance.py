"""The speech layer never needs to invalidate the original selected footage."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"generation"))
import performance
from takefive.audio import save_wav
from takefive.casting import read_json
from takefive.production import ffmpeg
from takefive.script import dump


class PerformanceTests(unittest.TestCase):
    @unittest.skipUnless((ROOT/"runtime/sync/python.exe").exists(), "Requires local OpenCV review runtime")
    def test_signed_turn_matches_the_projected_eyeline_even_with_head_roll(self):
        code = """
import json,sys,numpy as np
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from review_sync import speaking_sides,screen_turn,compare_turn
rows=[]
for offset in (-.25,.01,.25):
    cheeks=np.array([30.,40.])
    xy={234:-cheeks/2,454:cheeks/2,1:cheeks*offset+np.array([-8,6])}
    row={}
    compare_turn(row,screen_turn(xy),"left")
    rows.append(row)
print(json.dumps([speaking_sides(Path(sys.argv[2])),rows]))
"""
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/"blocking").mkdir()
            def frame(x):
                return dict(people={"A":dict(face=[.4,.5,1.],look=[x,.5,1.2])})
            dump(root/"blocking.json",dict(shots=[dict(id=n,physical=dict(op="say",actor="A"),
                                                  camera=dict(framing="shoulder")) for n in ("a","b","c")]))
            dump(root/"blocking"/"timeline.json",dict(a=dict(projection=[frame(.2)]*3),
                b=dict(projection=[frame(.2),frame(.4),frame(.6)]),c=dict(projection=[frame(.6)]*3)))
            out=subprocess.check_output([ROOT/"runtime/sync/python.exe","-I","-B","-c",code,ROOT/"generation",root])
        sides,(correct,front,wrong)=json.loads(out)
        self.assertEqual(sides,{"a":"left","c":"right"})
        self.assertEqual(correct["signed_turn"],-.25)
        self.assertNotIn("direction_warning",correct)
        self.assertIn("lens",front["direction_warning"])
        self.assertIn("listener",wrong["direction_warning"])

    @unittest.skipUnless((ROOT/"runtime/sync/python.exe").exists(), "Requires local OpenCV review runtime")
    def test_midline_turn_compares_contiguous_frames_to_a_steady_opening(self):
        code="""
import sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from review_sync import check_turns,speaking_sides
rows=[]
for middle in ([.12]*34,[.10]*17,[.095]*12+[np.nan]+[.09]*12,[-.2]*20,[.19]*28,[.25]*32):
    row={}
    check_turns(row,[-.45]*31+[-v for v in middle]+[-.45]*24,"left")
    rows.append(row)
print(json.dumps([rows,speaking_sides(Path(sys.argv[2]),fixed=True)]))
"""
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/"blocking").mkdir()
            def shot(n):
                return dict(id=n,physical=dict(op="say",actor="A"),
                            camera=dict(framing="medium",move="track" if n=="moving" else "still"))
            def pose(yaw):
                return dict(people={"A":dict(face=[.4,.5,1.],look=[.2,.5,1.2],yaw_deg=yaw)})
            steady=dict(projection=[pose(22)]*3)
            dump(root/"blocking.json",dict(shots=list(map(shot,["held","turn","moving","front"]))))
            dump(root/"blocking"/"timeline.json",dict(held=steady,moving=steady,front=dict(projection=[pose(4)]*3),
                turn=dict(projection=[pose(41),pose(12),pose(41)])))
            out=subprocess.check_output([ROOT/"runtime/sync/python.exe","-I","-B","-c",code,ROOT/"generation",root])
        (held,brief,incomplete,opposite,partial,offset),sides=json.loads(out)
        self.assertEqual(sides,{"held":"left"})
        self.assertEqual((held["direction_start"],held["direction_frames"]),(31,34))
        self.assertIn("lens",held["direction_warning"])
        self.assertIn("listener",opposite["direction_warning"])
        self.assertEqual(partial["direction_frames"],28)
        for sample in brief,incomplete,offset:
            self.assertNotIn("direction_warning",sample)

    def test_two_failed_eyelines_prefer_the_shorter_unintended_turn(self):
        from inspect_take import rank
        def graded(frames,retry=True):
            return rank(dict(black=False,frozen=False,possible_cuts=[],
                             dialogue=dict(direction_frames=frames,direction_retry=retry)))
        self.assertLess(graded(22),graded(36))
        self.assertFalse(any(graded(36,False)))

    def test_gaze_retry_preserves_the_guide_and_reports_one_finding(self):
        import make_film
        from inspect_take import concerns,rank
        from takefive.review import selected_concerns
        face=dict(direction_warning="speaker turning toward the lens",direction_start=51,
                  direction_frames=34,guide_side="right",direction_retry=True)
        base=dict(black=False,frozen=False,possible_cuts=[])
        inspection=dict(base,dialogue=face)
        inspection["review"]=concerns(inspection)
        self.assertGreater(rank(inspection),rank(base))
        take=dict(guide={"frames":107},prompt="Speak the original line.",seed=41,head=3,tail=0)
        make_film.retry_shot(take,inspection,77,"shot002")
        self.assertIn("screen right",take["prompt"])
        self.assertIn("original line",take["prompt"])
        self.assertEqual((take["guide"],take["head"],take["tail"]),({"frames":107},3,0))
        rows=selected_concerns(dict(selected={"shot002":0},attempts={"shot002":[dict(inspection=inspection)]}))
        self.assertEqual([r["reason"] for r in rows],["screen direction"])
        self.assertIn("1.42 s",rows[0]["issue"])
        self.assertFalse(concerns(dict(base,dialogue=dict(face,direction_retry=False))))

    def test_eyeline_correction_preserves_chosen_photos_and_pins(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            keys=("speaker","imported","pinned")
            stills={"shots":{n:dict(prompt="Green coat.",seed=8,references=["blocking_"+n,"actor"]) for n in keys}}
            stills["shots"]["imported"]["import_sha256"]="original"
            first={n:dict(warning="wrong",direction_warning="wrong",guide_side="left") for n in keys}
            dump(root/"kept.json",{"takes":{"pinned":{}}})
            dump(root/"opening-takes.json",{"speaker":{"key":"first"}})
            with patch.object(performance,"check_openings",side_effect=[first,{"speaker":{"warning":""}}]), \
                    patch("opening_frames.render") as render:
                self.assertEqual(performance.restage(root,root,stills),[])
            render.assert_called_once()
            alternatives=render.call_args.kwargs["replacements"]
            self.assertEqual(list(alternatives),["speaker"])
            self.assertIn("LEFT",alternatives["speaker"]["prompt"])
            self.assertIn("Green coat.",alternatives["speaker"]["prompt"])
            self.assertEqual(alternatives["speaker"]["references"],stills["shots"]["speaker"]["references"])

    @unittest.skipUnless((ROOT/"runtime/sync/python.exe").exists(), "Requires local OpenCV review runtime")
    def test_native_review_identifies_fixed_lips_even_with_a_visible_face(self):
        code = """
import json,sys,numpy as np
sys.path.insert(0,sys.argv[1])
from review_sync import summary
speech = np.repeat([0.,.08,.22,0.],12)
static = np.linspace(.08,.1,len(speech))
moving = static + speech*1.2
print(json.dumps([summary(speech,static),summary(speech,moving),summary(speech,static*np.nan),
                  summary(speech*0,static),summary(speech[:15],static[:15])]))
"""
        out = subprocess.check_output([ROOT/"runtime/sync/python.exe","-I","-B","-c",code,ROOT/"generation"])
        flat,active,lost,listener,short = json.loads(out)
        self.assertIn("little mouth movement",flat["speech_warning"])
        self.assertEqual(flat["single_face"],48)
        self.assertEqual(active["first_voiced"],12)
        self.assertNotIn("first_voiced",listener)
        self.assertIn("untrackable",lost["speech_warning"])
        for report in (active,listener,short):
            self.assertNotIn("speech_warning",report)

    @unittest.skipUnless((ROOT/"runtime/sync/python.exe").exists(), "Requires local OpenCV review runtime")
    def test_native_review_checks_late_speech_outside_the_line_without_penalizing_a_release(self):
        code = """
import json,sys,numpy as np
sys.path.insert(0,sys.argv[1])
from review_sync import summary
speech = np.r_[np.zeros(8),np.tile([.08,.18,.15,.06],14),np.zeros(42)]
late = np.r_[np.zeros(8),np.linspace(.03,.17,56),np.tile([.21,.33],21)]
normal = .04 + speech*1.2
normal[-4:] += .32
print(json.dumps([summary(speech,late),summary(speech,normal),
                  summary(speech[:-34],late[:-34]),summary(speech,.1+speech)]))
"""
        out = subprocess.check_output([ROOT/"runtime/sync/python.exe","-I","-B","-c",code,ROOT/"generation"])
        late,active,short,aligned = json.loads(out)
        self.assertGreater(late["speech_span"],.07)
        self.assertIn("outside the spoken line",late["speech_warning"])
        for report in (active,short,aligned):
            self.assertNotIn("speech_warning",report)

    @unittest.skipUnless((ROOT/"runtime/sync/python.exe").exists(), "Requires local OpenCV review runtime")
    def test_native_review_distinguishes_a_bright_mouth_patch_from_teeth(self):
        code = """
import json,sys,numpy as np
sys.path.insert(0,sys.argv[1])
from review_sync import bright_mouth, summary
frame = np.full((60,100,3),255,np.uint8)
ring = np.array([[20,20],[52,20],[52,39],[20,39]],np.int32)
frame[20:40,20:53] = 30
frame[20:24,20:53] = 245
teeth = bright_mouth(frame,ring,40)
frame[23:37,21:48] = 245
glare = bright_mouth(frame,ring,40)
outside = bright_mouth(frame,ring-30,40)
small = bright_mouth(frame,ring,80)
speech = np.tile([0.,.08,.22,.15],12)
lips = speech*1.5+.09
def check(indices,signal=speech):
    return summary(signal,lips,[i in indices for i in range(len(lips))])
print(json.dumps([teeth,glare,outside,small,check([11,12,13]),check([11,12,14]),
                  check([11,12,13],speech*0)]))
"""
        out = subprocess.check_output([ROOT/"runtime/sync/python.exe","-I","-B","-c",code,ROOT/"generation"])
        teeth,glare,outside,small,flash,gap,silent = json.loads(out)
        self.assertEqual([teeth,glare,outside,small],[False,True,False,False])
        self.assertEqual(flash["mouth_flash_frame"],11)
        self.assertIn("bright",flash["speech_warning"])
        for report in (gap,silent):
            self.assertNotIn("speech_warning",report)

    def test_photo_retry_is_limited_to_automatic_static_speaking_singles(self):
        import episodes
        from copy import deepcopy
        start = dict(id="shot001",use_guide=True,props={},camera=dict(view="close",move="still"),
                     actors={"Ann":{"action":"talk","from":"desk","to":"desk"}})
        def eligible(**changed):
            return episodes.photo_candidates({"shots":[dict(start,**changed)]},set())
        self.assertEqual(eligible(),{"shot001"})
        self.assertFalse(episodes.photo_candidates({"shots":[start]},{"shot001"}))
        self.assertFalse(eligible(camera=dict(view="medium",move="push")))
        self.assertFalse(eligible(use_guide=False))
        self.assertFalse(eligible(props={"letter":"Ann"}))
        self.assertFalse(eligible(actors={**start["actors"],"Bo":{}}))
        moving = deepcopy(start["actors"])
        moving["Ann"]["to"] = "door"
        self.assertFalse(eligible(actors=moving))

    def test_photo_retry_keeps_the_recording_clock_and_respects_explicit_guides(self):
        import make_film
        from copy import deepcopy
        original = dict(model="ref2va",prompt="Follow the guide",seed=84,head=3,tail=6,
                        photo_frames=[0],guide={"frames":73},speech_retry="Guided dialogue",
                        photo_retry=dict(model="fl2va",prompt="Use the photo",locked_camera=True))
        flash = dict(dialogue=dict(mouth_flash_frame=0,speech_warning="bright patch"))
        retry = deepcopy(original)
        make_film.retry_shot(retry,flash,200,"shot001")
        self.assertEqual(retry,dict(model="fl2va",seed=84,head=3,tail=6,photo_frames=[0],
                                    prompt="Use the photo",locked_camera=True))
        for change,check in (({"photo_retry":None},flash),({"refmod":"Ann"},flash),
                             ({"adapter":{"name":"trial"}},flash),({"end_frame":15},flash),
                             ({},dict(dialogue={"speech_warning":"no motion"}))):
            guided = dict(original,**change)
            make_film.retry_shot(guided,check,200,"shot001")
            self.assertEqual(guided["model"],"ref2va")
            self.assertEqual(guided["guide"],original["guide"])
            self.assertEqual(guided["prompt"],"Guided dialogue")
            self.assertNotEqual(guided["seed"],84)

    def test_keeping_a_recovered_take_preserves_its_camera_review(self):
        import make_film
        from takefive.finishing import checksum
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project/"kept").mkdir()
            clip = project/"kept"/"shot001.mp4"
            clip.write_bytes(b"approved photo-driven take")
            pinned = dict(sha256=checksum(clip),model="fl2va",locked_camera=True,seed=13,graph_key="saved")
            dump(project/"kept.json",dict(takes={"shot001":pinned}))
            direction = dict(shots={"shot001":dict(seed=13,model="ref2va",locked_camera=False)})
            plan = dict(direction=direction,shots={"shot001":dict(frames=48,key="draft")})
            with patch.object(make_film.h3,"prepare",return_value=(project,plan)), \
                    patch.object(make_film.h3,"render_takes") as render, \
                    patch.object(make_film,"inspect",return_value=dict(black=False,frozen=False,possible_cuts=[])), \
                    patch.object(performance,"check_dialogue_takes",return_value={}) as audit:
                takes = make_film.choose_takes(project,project,direction,22)
            render.assert_not_called()
            self.assertEqual(takes,{"shot001":clip})
            self.assertTrue(audit.call_args.args[2]["shots"]["shot001"]["locked_camera"])
            self.assertFalse(direction["shots"]["shot001"]["locked_camera"])
            record = read_json(project/"take-selection.json")["attempts"]["shot001"][0]
            self.assertEqual({k:record[k] for k in pinned},pinned)

    def test_native_retry_replaces_only_the_frozen_mouth_and_preserves_both_receipts(self):
        import make_film
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            direction = {"shots":{"speaker":{"model":"fl2va","seed":13,"prompt":"Turn","speech_retry":"Speak first"},
                                  "listener":{"seed":44}}}
            rendered = []
            def prepare(project,looks,recipe,*args):
                self.assertEqual(recipe["shots"]["speaker"]["prompt"],"Speak first" if rendered else "Turn")
                return project/str(len(rendered)),{"direction":recipe,
                    "shots":{k:{"key":str(v["seed"]),"frames":48} for k,v in recipe["shots"].items()}}
            def render(job,plan,models,nodes,keys,*,activity,correcting=False):
                self.assertEqual(correcting,bool(rendered))
                rendered.append(list(keys))
                job.mkdir()
                result = {}
                for key in keys:
                    activity[key] = {"source":"generated","seconds":1}
                    result[key] = job/(key+".mp4")
                    result[key].write_bytes(bytes([len(rendered)]))
                return result
            reviews = [{"speaker":{"speech_warning":"little mouth movement during speech"}},
                       {"speaker":{"speech_span":.28}}]
            with patch.object(make_film.h3,"prepare",side_effect=prepare), \
                    patch.object(make_film.h3,"render_takes",side_effect=render), \
                    patch.object(make_film,"inspect",side_effect=lambda *_:dict(black=False,frozen=False,possible_cuts=[])), \
                    patch.object(performance,"check_dialogue_takes",side_effect=reviews):
                takes = make_film.choose_takes(project,project,direction,22)
            self.assertEqual(rendered,[["speaker","listener"],["speaker"]])
            self.assertEqual(takes["listener"].parent.name,"0")
            self.assertEqual(takes["speaker"].parent.name,"1")
            report = read_json(project/"take-selection.json")
            self.assertEqual(report["flagged_after_selection"],[])
            self.assertEqual(report["selected"],{"speaker":1,"listener":0})
            a,b = report["attempts"]["speaker"]
            self.assertNotEqual(a["seed"],b["seed"])
            self.assertIn("speech_warning",a["inspection"]["dialogue"])
            self.assertEqual(b["inspection"]["dialogue"]["speech_span"],.28)

    @unittest.skipUnless((ROOT/"runtime/sync/python.exe").exists(), "Requires local OpenCV review runtime")
    def test_background_movement_can_be_flagged_even_without_reliable_zoom_tracks(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            shots = project/"edit"/"shots"
            shots.mkdir(parents=True)
            dump(project/"run.json", {"edit":"edit"})
            dump(project/"motion.json", {"shots":{"actor":{"photo_frames":[0,12]},
                "doors":{"photo_frames":[0,12]}, "moving":{"photo_frames":[0]},
                "native":{"photo_frames":[0],"locked_camera":True}}})
            for name, x in (("actor",44), ("doors",0)):
                ffmpeg("-f","lavfi","-i","color=c=black:s=108x192:r=24","-frames:v","24",
                       "-vf",f"drawbox=x={x}:y=0:w=20:h=52:c=white:t=fill:enable='gte(n,8)'",
                       "-c:v","libx264","-threads","1",shots/(name+".mp4"))
            shutil.copyfile(shots/"doors.mp4",shots/"moving.mp4")
            shutil.copyfile(shots/"doors.mp4",shots/"native.mp4")
            raw = subprocess.check_output([ROOT/"runtime/sync/python.exe","-I","-B",
                                           ROOT/"generation/review_camera.py",project],text=True)
            rows = {name:json.loads(record) for name,record in
                    (line.split(" ",1) for line in raw.splitlines())}
            self.assertNotIn("inspect",rows["actor"])
            self.assertNotIn("inspect",rows["moving"])
            self.assertIn("inspect",rows["doors"])
            self.assertIn("inspect",rows["native"])
            self.assertGreaterEqual(rows["doors"]["peak_frame"],8)

    def test_inverted_early_speech_needs_a_strong_timing_signal(self):
        from inspect_take import concerns
        speech=dict(voiced=22,mouth_lag_frames=-6,peak=.497,zero_lag=-.357,
                    quiet_median=.365,speech_median=.299,first_voiced=9)
        self.assertEqual(concerns(dict(dialogue=speech)),["speech timing"])
        for change in (dict(mouth_lag_frames=6),dict(mouth_lag_frames=-3),
                       dict(peak=.25),dict(zero_lag=-.22),dict(quiet_median=.26),dict(voiced=12)):
            with self.subTest(change=change):
                self.assertEqual(concerns(dict(dialogue=dict(speech,**change))),[])

    def test_early_retake_uses_the_silent_lead_before_a_locked_line(self):
        import make_film
        speech=dict(frames=37,first_voiced=10,voiced=27,mouth_lag_frames=-5,peak=.34,zero_lag=-.35,
                    quiet_median=.49,speech_median=.28)
        base=dict(prompt="Speak and look across the table.",speech_retry="Focus on the line.",
                  seed=137,guide=dict(source="same"),locked_camera=True,model="ref2va",
                  head=3,tail=8,photo_frames=[0,47])
        take=base.copy()
        make_film.retry_shot(take,dict(dialogue=speech),72,"shot005")
        self.assertEqual(take,dict(base,photo_frames=[0,8,47]))
        for issue in (dict(black=True),dict(frozen=True),dict(possible_cuts=[8]),
                      dict(camera=dict(inspect=True,max=1.5,corner_delta_p90=23))):
            with self.subTest(issue=issue):
                take=base.copy()
                make_film.retry_shot(take,dict(dialogue=speech,**issue),72,"shot005")
                self.assertEqual(take["photo_frames"],[0,47])
        for change in (dict(locked_camera=False),dict(guide=None),dict(photo_frames=[0]),
                       dict(photo_frames=[0,8,47]),dict(end_frame=36),dict(photo_frames=[0,33]),
                       dict(model="fl2va"),dict(hold_opening=True),dict(adapter={"name":"directed"})):
            with self.subTest(change=change):
                take=dict(base,**change)
                make_film.retry_shot(take,dict(dialogue=speech),72,"shot005")
                self.assertEqual(take["photo_frames"],change.get("photo_frames",[0,47]))
        for change in (dict(first_voiced=2),dict(mouth_lag_frames=6),dict(speech_warning="check lips"),
                       dict(first_voiced=7),dict(peak=.2,zero_lag=.15),dict(voiced=9)):
            with self.subTest(change=change):
                take=base.copy()
                make_film.retry_shot(take,dict(dialogue=dict(speech,**change)),72,"shot005")
                self.assertEqual(take["photo_frames"],[0,47])

    def test_midline_premature_opening_needs_more_than_a_noisy_lag_to_retry(self):
        from inspect_take import concerns
        sample=dict(voiced=22,mouth_lag_frames=-8,peak=.103,zero_lag=-.56,quiet_median=.456,speech_median=.256)
        self.assertEqual(concerns(dict(dialogue=sample)),["speech timing"])
        for change in (dict(voiced=12),dict(mouth_lag_frames=-1),dict(quiet_median=.24),
                       dict(zero_lag=.204,peak=.243),dict(peak=.602,zero_lag=.541)):
            self.assertEqual(concerns(dict(dialogue={**sample,**change})),[])

    @unittest.skipUnless((ROOT/"runtime/sync/python.exe").exists(), "Requires local OpenCV review runtime")
    def test_held_insert_checks_the_subject_with_stationary_corners_and_excludes_padding(self):
        from inspect_take import concerns,rank
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            Image.new("RGB",(180,320),"black").save(folder/"ref.png")
            ffmpeg("-f","lavfi","-i","color=black:s=180x320:r=24","-frames:v","48",
                   "-vf","drawbox=x=36:y=100:w=108:h=120:c=white:t=fill:enable='gte(n,24)'",
                   "-c:v","libx264",folder/"moving.mp4")
            code = """
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from review_camera import measure
path=Path(sys.argv[2])
movie=path/'moving.mp4'
print(json.dumps([measure(movie,True,still=path/'ref.png',limit=n) for n in (24,48)]+[measure(movie,True)]))
"""
            out = subprocess.check_output([ROOT/"runtime/sync/python.exe","-I","-B","-c",code,ROOT/"generation",folder])
            still,changed,ordinary = json.loads(out)
        self.assertEqual(still["changed_area_p90"],0.)
        self.assertGreater(changed["changed_area_p90"],.15)
        self.assertNotIn("changed_area_p90",ordinary)
        self.assertNotIn("inspect",changed)
        base = dict(black=False,frozen=False,possible_cuts=[])
        self.assertEqual(concerns(dict(base,camera=changed)),["change in stationary insert"])
        self.assertFalse(any(rank(dict(base,camera=still))))
        self.assertGreater(rank(dict(base,camera=changed)),rank(dict(base,camera=still)))

    def test_opening_retry_is_bounded_to_the_untrackable_speaker(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stills = {"shots":{n:{"prompt":"looks up","seed":i,"references":["actor","hotel"]}
                               for i,n in enumerate(("speaker","listener","distant"))}}
            review = {"speaker":{"warning":""},"distant":{"warning":"no trackable face"}}
            dump(root/"opening-takes.json",{"distant":{"key":"first"}})
            with patch.object(performance,"check_openings",return_value=review) as checks,\
                    patch("opening_frames.render") as render:
                self.assertEqual(performance.restage(root,root,stills),["distant"])
            self.assertEqual(checks.call_count,2)
            render.assert_called_once()
            attempts = render.call_args.kwargs["replacements"]
            self.assertEqual(list(attempts),["distant"])
            self.assertEqual(attempts["distant"]["references"],["actor","hotel"])
            self.assertIn("tilted and off to the same side",attempts["distant"]["prompt"])
            self.assertNotIn("front-on",attempts["distant"]["prompt"])
            self.assertNotEqual(attempts["distant"]["seed"],2)
            self.assertEqual(read_json(root/"restaging.json")["replaced"]["distant"]["key"],"first")

    def test_restage_keeps_better_original_photo_receipt_and_cast_verdict(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            photos=root/"looks"
            photos.mkdir()
            dump(root/"production.json",{})
            dump(root/"kept.json",{"images":{"pinned":{}}})
            shots={"first":.75,"second":.81,"pinned":.66,"import":.62}
            stills={"shots":{n:dict(prompt="look left",seed=9) for n in shots}}
            stills["shots"]["second"].update(upper_chest_crop=True,prompt="Crop at upper chest.")
            stills["shots"]["import"]["import_sha256"]="chosen"
            def write_photos(names,variant):
                manifest=root/"opening-takes.json"
                records=read_json(manifest) if manifest.exists() else {}
                for n in names:
                    photo=photos/(n+".png")
                    photo.write_bytes((variant+n).encode())
                    records[n]=dict(key=variant,sha256=performance.checksum(photo))
                dump(manifest,records)
            def render(project,runtime,replacements):
                self.assertEqual(set(replacements),{"first","second"})
                self.assertIn("Hands below",replacements["first"]["prompt"])
                self.assertNotIn("Hands",replacements["second"]["prompt"])
                self.assertIn("Crop at upper chest",replacements["second"]["prompt"])
                write_photos(replacements,"retry")
            def cast(project,stills,faces,phase):
                path=root/"cast-review.json"
                values=read_json(path) if path.exists() else {}
                values[phase]={n:{"source":phase} for n in faces}
                dump(path,values)
            write_photos(shots,"original")
            before={n:dict(warning="extreme profile",turn=t) for n,t in shots.items()}
            after=dict(before,first=dict(warning="extreme profile",turn=.93),second=dict(warning="",turn=.43))
            with patch.object(performance,"check_openings",side_effect=[before,after]), \
                    patch("opening_frames.render",side_effect=render),patch("visual_review.check_cast",side_effect=cast):
                self.assertEqual(performance.restage(root,root,stills),["first"])
            selected=read_json(root/"opening-takes.json")
            for n in shots:
                self.assertEqual(selected[n]["key"],"retry" if n=="second" else "original")
                self.assertEqual(selected[n]["sha256"],performance.checksum(photos/(n+".png")))
            self.assertEqual(read_json(root/"visible-faces.json")["first"],before["first"])
            reports=read_json(root/"cast-review.json")
            self.assertEqual(reports["selected"]["first"],reports["opening"]["first"])
            self.assertEqual(reports["selected"]["second"]["source"],"selected")
            review=read_json(root/"restaging.json")
            self.assertEqual(review["retained_first"]["first"]["key"],"retry")
            self.assertEqual(review["retry"]["first"],after["first"])

    def test_improving_lip_visibility_must_not_reverse_the_eyeline_or_change_the_actor(self):
        risk=performance.opening_risk
        profile=dict(warning="extreme profile",turn=.64,mouth_pixels=21.)
        self.assertLess(risk(dict(profile,turn=.62)),risk(profile))
        self.assertLess(risk(profile),risk(dict(profile,turn=.60,direction_warning="lens")))
        self.assertLess(risk(profile),risk(dict(profile,turn=.60,cast_warning="wardrobe")))
        self.assertLess(risk(profile),risk(dict(warning="no trackable face")))
        self.assertLess(risk(dict(warning="",turn=.4,mouth_pixels=18.)),risk(profile))

    def test_auto_and_explicit_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertIsNone(performance.resolve(root,"auto"))
            with self.assertRaisesRegex(ValueError,"setup_sync"):
                performance.resolve(root,"musetalk")
            (root/"sync").mkdir()
            (root/"sync"/"python.exe").touch()
            dump(root/"sync"/"installed.json",{"model":"missing"})
            self.assertIsNone(performance.resolve(root,"native"))
            self.assertIsNone(performance.resolve(root,"auto"))
            with self.assertRaisesRegex(FileNotFoundError,"Missing performance"):
                performance.resolve(root,"musetalk")

    def test_cache_keys_ignore_unrelated_lines_and_never_animate_listener(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/"sync").mkdir()
            dump(root/"sync"/"installed.json",{})
            clip = root/"footage.mp4"
            ffmpeg("-f","lavfi","-i","testsrc2=size=90x160:rate=24","-frames:v","24",
                   "-c:v","libx264","-threads","1",clip)
            takes = dict.fromkeys(["first","listener","reply"],clip)
            for name in takes:
                signal = np.sin(np.arange(48000)*.04)*.1 if name!="listener" else np.zeros(48000)
                save_wav(root/(name+"-camera.wav"),signal)
            save_wav(root/"reply-camera.wav",np.sin(np.arange(48000)*.03)*.1)
            launched = []
            actual_run = subprocess.run

            def fake_worker(command,**kwargs):
                if performance.WORKER not in command:
                    return actual_run(command,**kwargs)
                shots = json.loads(command[-1].read_text(encoding="utf-8"))["shots"]
                launched.append([s["name"] for s in shots])
                for s in shots:
                    if s["name"]=="reply" and len(launched)==1:
                        raise subprocess.CalledProcessError(1,"simulated interruption")
                    shutil.copyfile(s["video"],s["out"])
                    dump(Path(s["report"]),{"frames":24})

            def run():
                return performance.perform(root,takes,root,"engine",root/"cache")

            with patch("subprocess.run",side_effect=fake_worker):
                with self.assertRaises(subprocess.CalledProcessError):
                    run()
                result = run()
                self.assertEqual(result["listener"],clip)
                self.assertEqual(result,run())
                self.assertEqual(read_json(root/"performances.json")["first"]["action"],"reused")
                save_wav(root/"reply-camera.wav",np.sin(np.arange(48000)*.02)*.1)
                newer = run()
                self.assertEqual(newer["first"],result["first"])
                self.assertNotEqual(newer["reply"],result["reply"])
                newer["first"].write_bytes(b"changed")
                run()
            self.assertEqual(launched,[["first","reply"],["reply"],["reply"],["first"]])
