import bpy,numpy as np,math,sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/tmp/car.blend')
S=bpy.context.scene;cx=-0.108
def cr(pts,y):
  xs=[p[0] for p in pts];ys=[p[1] for p in pts]
  if y<=xs[0]:return ys[0]
  if y>=xs[-1]:return ys[-1]
  i=max(k for k in range(len(xs)) if xs[k]<=y);h=xs[i+1]-xs[i];t=(y-xs[i])/h
  def m(k):
    if k==0:return (ys[1]-ys[0])/(xs[1]-xs[0])
    if k==len(xs)-1:return (ys[-1]-ys[-2])/(xs[-1]-xs[-2])
    a=(ys[k]-ys[k-1])/(xs[k]-xs[k-1]);b=(ys[k+1]-ys[k])/(xs[k+1]-xs[k])
    return 0 if a*b<=0 else 2*a*b/(a+b)
  return (2*t**3-3*t*t+1)*ys[i]+(t**3-2*t*t+t)*h*m(i)+(-2*t**3+3*t*t)*ys[i+1]+(t**3-t*t)*h*m(i+1)
ZC=[(-.82,5.10),(0,5.29),(1.1,5.39),(2.1,5.33),(3.1,5.10),(4.1,4.68),(4.9,4.27),(5.45,4.05)]
ZR=[(-.82,4.80),(.3,4.93),(1.4,4.92),(2.1,4.77),(2.6,4.48),(3.05,3.98),(3.35,3.80),(4.4,3.88),(5.45,3.97)]
WR=[(-.82,2.44),(.5,2.46),(1.5,2.46),(2.2,2.5),(2.7,2.62),(3.2,2.78),(4.2,2.76),(5.0,2.6),(5.45,2.35)]
NN=[(-.82,2.5),(1.5,2.5),(3.2,2.5),(5.45,2.3)]
def pt(y,s,off=0):
  t=abs(s)*math.pi/2;n=cr(NN,y);zc=cr(ZC,y);zr=cr(ZR,y);w=cr(WR,y)
  x=w*math.sin(t)**(2/n);z=zr+(zc-zr)*max(0,math.cos(t))**(2/n)
  for b in(.55,1.75,2.95): z+=.012*math.exp(-((y-b)/.05)**2)*(1-abs(s)**4)
  return Vector((cx+math.copysign(x,s),y,z+off))
def mesh(n,V,F,mat,sol=0,bev=0):
  m=bpy.data.meshes.new(n);m.from_pydata(V,[],F);m.update();o=bpy.data.objects.new(n,m);S.collection.objects.link(o);m.materials.append(mat)
  for p in m.polygons:p.use_smooth=True
  if sol:
    d=o.modifiers.new('s','SOLIDIFY');d.thickness=sol;d.offset=1
  return o
def grid(f,a,b):
  V=[f(i/a,j/b) for i in range(a+1) for j in range(b+1)];F=[(i*(b+1)+j,(i+1)*(b+1)+j,(i+1)*(b+1)+j+1,i*(b+1)+j+1) for i in range(a) for j in range(b)];return V,F
def mat(n,col,ro,**k):
  m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=ro
  for q,v in k.items():b.inputs[q.replace('_',' ')].default_value=v
  return m,b
fab,b=mat('stoff',(.014,.014,.016),.9,Sheen_Weight=.04,Sheen_Roughness=.4)
nt=fab.node_tree;tc=nt.nodes.new('ShaderNodeTexCoord');no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=55;bu=nt.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.25;bu.inputs['Distance'].default_value=.02
nt.links.new(tc.outputs['Object'],no.inputs['Vector']);nt.links.new(no.outputs['Fac'],bu.inputs['Height']);nt.links.new(bu.outputs['Normal'],b.inputs['Normal'])
gl,_=mat('scheibe',(.012,.016,.018),.03,Alpha=.72,Specular_IOR_Level=.6);trim,_=mat('gummi',(.008,.008,.008),.45)
Y0,Y1=-.82,5.45
V,F=grid(lambda u,v:pt(Y0+(Y1-Y0)*u,-1+2*v),110,72);R=[mesh('Verdeck',V,F,fab,.05)]
def rw(u,v):
  y=3.62+1.12*u;s=(-1+2*v)*(.50+.05*u);return pt(y,s,.022)
V,F=grid(rw,16,30);R.append(mesh('Heckscheibe',V,F,gl,.02))
def tube(P,r,m,n='t'):
  c=bpy.data.curves.new(n,'CURVE');c.dimensions='3D';c.bevel_depth=r;s=c.splines.new('POLY');s.points.add(len(P)-1)
  for q,p in zip(s.points,P):q.co=(*p,1)
  o=bpy.data.objects.new(n,c);S.collection.objects.link(o);c.materials.append(m);R.append(o)
e=[rw(i/16,0) for i in range(17)]+[rw(1,j/30) for j in range(31)]+[rw(1-i/16,1) for i in range(17)]+[rw(0,1-j/30) for j in range(31)]
tube(e,.03,trim)
PI=[(-2.75,3.80,2.86),(-2.2,4.10,2.80),(-1.8,4.38,2.70),(-1.4,4.62,2.58),(-.82,4.80,2.46)]
def top(y):
  if y<-.82:return cr([(a,z) for a,z,w in PI],y),cr([(a,w) for a,z,w in PI],y)
  return cr(ZR,y),cr(WR,y)
for sg in(1,-1):
  def side(u,v):
    y=-2.75+5.95*u;zt,wt=top(y);zb=3.60+.1*max(0,y)/3;zb=min(zb,zt);wb=2.80
    k=v;x=wb+(wt-wb)*k+.05*math.sin(math.pi*k);return Vector((cx+sg*x,y,zb+(zt-zb)*k))
  V,F=grid(side,90,14);R.append(mesh('Seitenscheibe',V,F,gl))
  tube([side(i/90,1) for i in range(91)],.045,trim)
  yb=(1.75+2.75)/5.95;tube([side(yb,j/14) for j in range(15)],.05,trim)
# licht
for o in list(S.objects):
  if o.type=='CAMERA':bpy.data.objects.remove(o)
fl,_=mat('boden',(.03,.03,.034),.22);mesh('boden',[(-60,-60,.15),(60,-60,.15),(60,60,.15),(-60,60,.15)],[(0,1,2,3)],fl)
W=bpy.data.worlds.new('w2');S.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(.012,.02,.026,1)
def area(loc,tgt,sx,sy,p,col=(1,1,1)):
  l=bpy.data.lights.new('a','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=p;l.color=col;o=bpy.data.objects.new('a',l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
for x in(-6,-2,2,6):area((x,0,13),(x*.9,0,0),.5,20,1500)
area((-16,4,5),(0,0,3),1,14,1300,(.2,.9,1));area((14,-14,8),(0,0,3),8,4,2200)
S.render.engine='CYCLES';S.cycles.samples=40;S.cycles.use_denoising=True;S.view_settings.view_transform='AgX';S.render.resolution_x=960;S.render.resolution_y=540
def shoot(n,loc,tgt,lens):
  c=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,c);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();c.lens=lens;S.camera=o;S.render.filepath=f'/tmp/z_{n}.png';bpy.ops.render.render(write_still=True)
A=((21,-25,8.5),(0,-.2,2.5),52)
shoot('zu',*A);shoot('heck',(19,24,9.5),(0,.6,2.6),50);shoot('seite',(38,0,4.5),(0,0,2.7),62)
for o in R:o.hide_render=True
shoot('auf',*A)
bpy.ops.wm.save_as_mainfile(filepath='/tmp/roof.blend')
