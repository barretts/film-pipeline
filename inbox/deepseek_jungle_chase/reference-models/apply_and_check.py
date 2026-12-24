import bpy,runpy
from pathlib import Path
d=Path(bpy.data.filepath).parent/'reference-models'
dest=d/'Last-Gear-reference-models.blend'
assert not dest.exists()
s=bpy.context.scene
def capture():
 out=[]
 for f in range(1,193):
  s.frame_set(f)
  out.append((s.camera.name,s.camera.data.lens,tuple(tuple(v for row in bpy.data.objects[k].matrix_world for v in row) for k in keys)))
 s.frame_set(1)
 return out
keys=sorted(o.name for o in s.objects if o.type in ('CAMERA','EMPTY') or o.name.startswith('DINO_TAIL'))
names=set(bpy.data.objects.keys())
def sizes():return [len(bpy.data.objects[k].data.vertices) for k in ['DINO_HEAD','DINO_JAW']]
before=capture()
print('OLD',sizes())
runpy.run_path(str(d/'models.py'))
print('NEW',sizes(),sorted(set(bpy.data.objects.keys())-names))
assert capture()==before
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
bpy.ops.wm.open_mainfile(filepath=str(dest))
s=bpy.context.scene
assert capture()==before
print('VERIFIED',dest,len(keys),dest.stat().st_size)
