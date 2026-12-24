"""Regressions for the local H3 edit grid and per-shot audio and picture controls."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
import wave
from array import array

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"generation"))
import h3


class H3Tests(unittest.TestCase):
    def test_guided_portrait_binds_steering_speaker_and_frame_grid_together(self):
        from directed_video import episode_guides
        from takefive.production import ffmpeg, probe
        from takefive.finishing import checksum
        from takefive.script import dump
        from takefive.audio import save_wav
        import numpy as np
        from PIL import Image
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"looks").mkdir()
            for name in ("manager","portrait"):
                Image.new("RGB",(90,160),"navy").save(root/"looks"/(name+".png"))
            src = root/"steering.mp4"
            ffmpeg("-f","lavfi","-i","color=green:size=90x160:rate=30","-frames:v","60","-c:v","libx264",src)
            save_wav(root/"portrait-camera.wav",np.sin(np.arange(96000)*.03)*.12)
            direction = {"camera_width":96,"camera_height":160,"cast_crops":{"manager":[0,0,1,1]},
                         "bridge_alpha":.15,"steps":4,"sparsity":.75,"shift_video":6.,"shift_audio":3.,
                         "shots":{"portrait":{"prompt":"<Picture 1> is the speaker.","seed":1,"cast":["manager"]}}}
            # Source has the normal 9:16 delivery aspect. Allow the padded preview grid.
            direction.update(camera_width=352,camera_height=640)
            timing = {"fps":24,"rate":48000,"lengths":[48]}
            dump(root/"scene.json",{"shots":[{"id":"portrait"}]})
            dump(root/"render.json",{"timing":timing})
            with self.assertRaisesRegex(ValueError,"needs 44"):
                episode_guides(root,direction,{"lengths":[44]},{"portrait":src},{"portrait":checksum(src)})
            episode_guides(root,direction,timing,{"portrait":src},{"portrait":checksum(src)})
            job,plan = h3.prepare(root,root/"looks",direction,root/"jobs",h3.read(ROOT/"generation"/"machine.json"))
            video = job/"input"/"steering-portrait.mp4"
            self.assertEqual(int(probe(video)["streams"][0]["nb_frames"]),56)
            shot = plan["shots"]["portrait"]
            self.assertEqual(shot["media"][video.name],checksum(video))
            graph = shot["graph"]
            ref = next(n["inputs"] for n in graph.values() if n["class_type"]=="MiniMaxH3ReferenceToVideo")
            self.assertEqual(graph[ref["ref_videos.ref_video_0"][0]]["class_type"],"GetVideoComponents")
            self.assertEqual(graph[ref["ref_images.ref_image_0"][0]]["inputs"]["image"],"cast-manager.png")
            self.assertIn("LCH3AudioSync",[n["class_type"] for n in graph.values()])
            with wave.open(str(job/"input"/"voice-portrait.wav"),"rb") as audio:
                self.assertTrue(any(audio.readframes(2000)))
            (root/"guides"/"portrait.mp4").write_bytes(b"edited")
            with self.assertRaisesRegex(ValueError,"changed"):
                h3.prepare(root,root/"looks",direction,root/"jobs",h3.read(ROOT/"generation"/"machine.json"))
            direction.update(camera_width=576,camera_height=1024)
            episode_guides(root,direction,timing,{"portrait":src},{"portrait":checksum(src)})
            job,plan = h3.prepare(root,root/"looks",direction,root/"jobs",h3.read(ROOT/"generation"/"machine.json"))
            guide = probe(job/"input"/"steering-portrait.mp4")["streams"][0]
            self.assertEqual((guide["width"],guide["height"],int(guide["nb_frames"])),(352,640,56))
            graph = plan["shots"]["portrait"]["graph"]
            full = next(n["inputs"] for n in graph.values() if n["class_type"]=="MiniMaxH3ReferenceToVideo")
            self.assertEqual((full["width"],full["height"],full["length"]),(576,1024,56))
            self.assertEqual(full["ref_images.ref_image_0"],ref["ref_images.ref_image_0"])

            direction["shots"]["portrait"].update(head=8,tail=5,edit_frames=48)
            episode_guides(root,direction,timing,{"portrait":src},{"portrait":checksum(src)})
            job,plan = h3.prepare(root,root/"looks",direction,root/"jobs",h3.read(ROOT/"generation"/"machine.json"))
            shot = plan["shots"]["portrait"]
            self.assertEqual(shot["guide_frames"],73)
            crop = next(n["inputs"] for n in shot["graph"].values() if n["class_type"]=="ImageFromBatch")
            self.assertEqual((crop["batch_index"],crop["length"]),(8,48))
            with wave.open(str(job/"input"/"voice-portrait.wav"),"rb") as audio:
                self.assertFalse(any(audio.readframes(16000)))
                self.assertTrue(any(audio.readframes(96000)))
                self.assertFalse(any(audio.readframes(34000)))

    def setUp(self):
        self.direction = h3.read(ROOT/"generation"/"h3-office.json")
        self.cast = {"employee": {"line": "My question."}, "manager": {"line": "My answer."}}

    def test_frame_grid_covers_both_edit_lengths(self):
        self.assertEqual([h3.model_frames(n) for n in (5, 120, 192, 240)], [5, 124, 192, 243])

    def test_equivalent_guide_rejects_changed_length_and_one_bad_frame(self):
        from takefive.reuse import same_guide
        from unittest.mock import patch
        still = bytes([120])*(108*192*3)
        noisy = bytearray(still)
        noisy[:250] = bytes([121])*250
        for second,count,expected in [(noisy,2,True),(still,3,False),(bytes(len(still)),2,False)]:
            with patch("subprocess.check_output",side_effect=[still*2,still+second]):
                self.assertEqual(same_guide("first","second",count),expected)

    def test_refmod_uses_an_ephemeral_portrait_before_native_audio(self):
        shot = dict(model="ref2va",cast=["manager"],seed=41,prompt="Welcome.",refmod="face_jo")
        self.direction["cast_crops"]["face_jo"] = [0,0,1,1]
        graph,_ = h3.graph_for(self.direction,"manager",shot,107,self.cast)
        inputs = {node["class_type"]:node["inputs"] for node in graph.values()}
        ref = inputs["MiniMaxH3RefModExtract"]
        self.assertFalse(ref["save"])
        self.assertEqual(ref["identity"],0)
        source = graph[ref["refs_image.ref_image_0"][0]]
        self.assertEqual(source["inputs"]["image"],"cast-face_jo.png")
        before = inputs["LCH3AudioSync"]["positive"]
        self.assertEqual(graph[before[0]]["class_type"],"MiniMaxH3RefModApply")
        self.assertFalse(inputs["MiniMaxH3RefModApply"]["override"])
        for invalid in [dict(shot,model="fl2va"),dict(shot,refmod="manager")]:
            with self.assertRaisesRegex(ValueError,"RefMod"):
                h3.graph_for(self.direction,"manager",invalid,107,self.cast)

    def test_detail_only_changes_guided_ref2va_sampling(self):
        shot = dict(model="ref2va",cast=["manager"],seed=2,prompt="Welcome.")
        self.direction["guided_quality"] = "detail"
        for guided in (False,True):
            graph,_ = h3.graph_for(self.direction,"manager",dict(shot,guide=guided),107,self.cast)
            inputs = {node["class_type"]:node["inputs"] for node in graph.values()}
            self.assertEqual(inputs["BasicScheduler"]["steps"],6 if guided else self.direction["steps"])
            self.assertEqual(inputs["Ref2VAVSAGatePatch"]["sparsity"],.45 if guided else self.direction["sparsity"])

    def test_optional_adapter_only_changes_the_model_chain(self):
        shot = {"model":"ref2va","cast":["manager"],"seed":41,"prompt":"Welcome."}
        graph,_ = h3.graph_for(self.direction,"manager",shot,107,self.cast)
        shot["adapter"] = dict(shot="manager",name="example.safetensors",strength=.6)
        other,_ = h3.graph_for(self.direction,"manager",shot,107,self.cast)
        def nodes(g,kind):
            return [x["inputs"] for x in g.values() if x["class_type"]==kind]
        self.assertEqual(nodes(graph,"RandomNoise"),nodes(other,"RandomNoise"))
        self.assertEqual(len(nodes(graph,"LoraLoaderModelOnly")),1)
        self.assertEqual(len(nodes(other,"LoraLoaderModelOnly")),2)
        with self.assertRaises(ValueError):
            h3.graph_for(self.direction,"employee",shot,107,self.cast)

    def test_bookends_hit_the_edit_before_padding_and_preserve_audio_guidance(self):
        for model,frame in [("fl2va",106),("fl2va",93),("ref2va",93)]:
            shot = {"model":model,"cast":["manager"],"seed":41,"prompt":"Welcome.","end_frame":frame}
            graph,_ = h3.graph_for(self.direction,"manager",shot,107,self.cast)
            sync = next(n["inputs"] for n in graph.values() if n["class_type"]=="LCH3AudioSync")
            node = graph[sync["positive"][0]]
            if frame==106:
                self.assertEqual(node["class_type"],"MiniMaxH3ImageToVideo")
                final = node["inputs"]["last_frame"]
            else:
                self.assertEqual(node["class_type"],"MiniMaxH3AddGuide")
                self.assertEqual(node["inputs"]["frame_idx"],frame)
                final = node["inputs"]["image"]
            self.assertEqual(graph[final[0]]["inputs"]["image"],"end-manager.png")

    def test_first_frame_runs_both_audio_outputs_into_the_dense_sampler(self):
        shot = {"model":"fl2va","cast":["manager"],"seed":41,"prompt":"<d>[English] My answer. </d>"}
        graph, _ = h3.graph_for(self.direction, "manager", shot, 107, self.cast)
        nodes = {node["class_type"]:(key,node["inputs"]) for key,node in graph.items()}
        self.assertNotIn("MiniMaxH3ReferenceToVideo", nodes)
        self.assertNotIn("LoraLoaderModelOnly", nodes)
        self.assertNotIn("Ref2VAVSAGatePatch", nodes)
        self.assertTrue(nodes["UNETLoader"][1]["unet_name"].endswith(Path(h3.FL2VA).name))
        source, image = nodes["MiniMaxH3ImageToVideo"]
        self.assertEqual(graph[image["first_frame"][0]]["inputs"]["image"], "layout-manager.png")
        self.assertNotIn("last_frame", image)
        self.assertEqual(image["length"],107)
        sync, audio = nodes["LCH3AudioSync"]
        self.assertEqual(audio["positive"], [source,0])
        self.assertEqual(audio["latent"], [source,1])
        self.assertEqual(graph[audio["audio"][0]]["inputs"]["audio"], "voice-manager.wav")
        self.assertEqual(nodes["BasicGuider"][1]["conditioning"], [sync,3])
        sampler, sample = nodes["SamplerCustomAdvanced"]
        self.assertEqual(sample["latent_image"], [sync,0])
        shift, settings = nodes["MiniMaxH3SigmaShift"]
        self.assertEqual((settings["shift_video"],settings["shift_audio"]),(12.,3.))
        self.assertEqual(nodes["BetaSamplingScheduler"][1],dict(model=[shift,0],alpha=.5,beta=.7,steps=8))
        self.assertEqual(nodes["VAEDecode"][1]["samples"], [sampler,1])
        self.assertNotIn("audio",nodes["CreateVideo"][1])
        for conflict in [{"guide":{"frames":107}},{"photo_frames":[0,50]}]:
            with self.assertRaisesRegex(ValueError,"Use REF2VA"):
                h3.graph_for(self.direction, "manager", dict(shot,**conflict), 107, self.cast)

    def test_first_frame_install_requires_verified_weights(self):
        from unittest.mock import patch
        import setup_h3
        import hashlib
        with tempfile.TemporaryDirectory() as temp, patch.object(setup_h3,"ROOT",Path(temp)):
            models = Path(temp)/"runtime"/"h3-models"
            source = Path(temp)/"source"
            source.write_bytes(b"checkpoint")
            self.assertFalse(h3.installed_fl2va(models))
            with self.assertRaisesRegex(ValueError,"Unexpected SHA-256"):
                setup_h3.install_fl2va(source)
            self.assertFalse((models/h3.FL2VA).exists())
            with patch.object(setup_h3,"FL2VA_SHA256",hashlib.sha256(source.read_bytes()).hexdigest()):
                setup_h3.install_fl2va(source)
                self.assertTrue(h3.installed_fl2va(models))
                (models/h3.FL2VA).write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError,"checkpoint changed"):
                    h3.installed_fl2va(models)
                self.assertEqual(source.read_bytes(),b"checkpoint")

    def test_seven_shot_edit_keeps_radio_speech_off_camera(self):
        bundle = ROOT/"films"/"signal-in-the-snow"
        direction = h3.read(ROOT/"generation"/"h3-snow.json")
        with tempfile.TemporaryDirectory() as temp:
            job, plan = h3.prepare(bundle,bundle/"looks",direction,Path(temp),h3.read(ROOT/"generation"/"machine.json"))
            self.assertEqual(list(plan["shots"]),h3.shot_ids(h3.read(bundle/"scene.json")))
            self.assertEqual(sum(s["frames"] for s in plan["shots"].values()),912)
            for name, audible in (("radioWarning",False),("emptyDoorway",False),("warningReturns",True)):
                with wave.open(str(job/"input"/f"voice-{name}.wav"),"rb") as recording:
                    self.assertEqual(recording.getnframes(),plan["shots"][name]["guide_frames"]*2000)
                    self.assertEqual(any(recording.readframes(recording.getnframes())),audible)
            graph = plan["shots"]["warningReturns"]["graph"]
            prompt = next(n["inputs"]["prompt"] for n in graph.values() if n["class_type"]=="MiniMaxH3ReferenceToVideo")
            self.assertIn("James. Don't open the door.",prompt)

    def test_stereo_guide_keeps_channels_and_adds_only_trailing_silence(self):
        with tempfile.TemporaryDirectory() as temp:
            source, out = (Path(temp)/n for n in ("source.wav","out.wav"))
            with wave.open(str(source),"wb") as f:
                f.setparams((2,2,48000,0,"NONE",""))
                f.writeframes(array("h",[1,-2,3,-4]).tobytes())
            h3.voice_stem(source,out,3)
            with wave.open(str(out),"rb") as f:
                self.assertEqual(array("h",f.readframes(3)).tolist(),[1,-2,3,-4,0,0])

    def test_manager_audio_and_photograph_both_reach_the_sampler(self):
        graph, output = h3.graph_for(self.direction, "manager", self.direction["shots"]["manager"], 192, self.cast)
        def node(kind):
            return next(n["inputs"] for n in graph.values() if n["class_type"] == kind)
        def inputs(edge):
            return graph[edge[0]]["inputs"]
        self.assertEqual(graph[output]["class_type"], "SaveVideo")
        ref = node("MiniMaxH3ReferenceToVideo")
        self.assertEqual(ref["length"], 192)
        self.assertIn("My answer.", ref["prompt"])
        self.assertEqual(inputs(ref["ref_images.ref_image_0"])["image"], "cast-manager.png")
        audio = node("LCH3AudioSync")
        self.assertEqual(inputs(audio["audio"])["audio"], "voice-manager.wav")
        self.assertEqual(inputs(inputs(audio["positive"])["image"])["image"], "layout-manager.png")
        sampler = node("SamplerCustomAdvanced")
        self.assertEqual(inputs(sampler["latent_image"]), audio)
        conditioning = inputs(sampler["guider"])["conditioning"]
        self.assertEqual((inputs(conditioning), conditioning[1]), (audio, 3))

    def test_retaking_an_entrance_reuses_the_other_four_performances(self):
        bundle, looks = ROOT/"films"/"office", ROOT/"films"/"dispatch-looks"
        machine = h3.read(ROOT/"generation"/"machine.json")
        with tempfile.TemporaryDirectory() as temp:
            jobs = Path(temp)
            original_job, first = h3.prepare(bundle, looks, self.direction, jobs, machine)
            new_direction = copy.deepcopy(self.direction)
            new_direction["shots"]["arrival"]["seed"] += 1
            changed_job, second = h3.prepare(bundle, looks, new_direction, jobs, machine)
            self.assertNotEqual(original_job, changed_job)
            changed = [name for name in h3.SHOTS if first["shots"][name]["key"] != second["shots"][name]["key"]]
            self.assertEqual(changed, ["arrival"])

    def test_listening_pose_is_chained_into_the_employee_audio_guide(self):
        graph, _ = h3.graph_for(self.direction, "employee", self.direction["shots"]["employee"], 124, self.cast)
        audio = next(n["inputs"] for n in graph.values() if n["class_type"] == "LCH3AudioSync")
        index = audio["positive"][0]
        anchors = []
        while graph[index]["class_type"] == "MiniMaxH3AddGuide":
            anchor = graph[index]["inputs"]
            anchors.append(anchor["frame_idx"])
            self.assertEqual(graph[anchor["image"][0]]["inputs"]["image"], "layout-employee.png")
            index = anchor["positive"][0]
        self.assertEqual(list(reversed(anchors)), self.direction["shots"]["employee"]["photo_frames"])


if __name__ == "__main__":
    unittest.main()
