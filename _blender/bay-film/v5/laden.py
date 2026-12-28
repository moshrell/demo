import bpy,os
H=os.path.dirname(os.path.abspath(__file__))
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(H,'..','v4','assets','m6.glb'))
S=bpy.context.scene
bpy.context.view_layer.update()
lo=Vector((1e9,)*3);hi=-lo
for o in S.objects:
  if o.type=='MESH':
    P=[o.matrix_world@Vector(c) for c in o.bound_box]
    a=Vector([min(p[i] for p in P) for i in range(3)]);b=Vector([max(p[i] for p in P) for i in range(3)])
    lo=Vector(map(min,lo,a));hi=Vector(map(max,hi,b))
    if b.z>1.0 or any(k in o.name.lower() for k in('glass','wind','door')): print(o.name[:70],'|',[m.name[:25] for m in o.data.materials],[round(x,2) for x in a],[round(x,2) for x in b],len(o.data.vertices))
print('BB',lo,hi)
bpy.ops.wm.save_as_mainfile(filepath='/tmp/car.blend')
