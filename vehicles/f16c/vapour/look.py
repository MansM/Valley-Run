"""Renders the cloud of calc.py on the jet, from behind first: blender --background --factory-startup --python vehicles/f16c/vapour/look.py -- <name> [how rough, .16]   (10 s, Blender 5.3) -> build/vapour/<name>_rear.png ..."""
import bpy, sys, math, os, numpy as np, openvdb
from mathutils import Vector, Matrix
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))+'/'; a=sys.argv[sys.argv.index('--')+1:]; tag=a[0]; rough=float(a[1]) if len(a)>1 else .16
d=np.load(R+'build/vapour/grid.npz'); W,X,Y,Z=d['W'],d['X'],d['Y'],d['Z']; h=X[1]-X[0]; H=.05
n=int(round((Y[0]+42)/h)); W=np.concatenate([np.repeat(W[:,:1],n,1),W],1); y0=Y[0]-n*h          # the trails go on behind the last calculated slice
rng=np.random.default_rng(4)
def noise(shape,cell):          # soft random field, trilinear
    s=[int(np.ceil(q*H/c))+3 for q,c in zip(shape,cell)]; g=rng.normal(0,1,s).astype(np.float32); out=g
    for ax,(q,c) in enumerate(zip(shape,cell)): t=np.arange(q)*H/c; i=t.astype(int); f=(t-i).astype(np.float32); f=f*f*(3-2*f); sh=[1,1,1]; sh[ax]=-1; out=np.take(out,i,ax)*(1-f.reshape(sh))+np.take(out,i+1,ax)*f.reshape(sh)
    return out
from functools import reduce
x=np.arange(-5.5,5.5,H); y=np.arange(y0+.2,4.0,H); z=np.arange(-.2,2.1,H); S=(len(x),len(y),len(z)); gx,gy,gz=(q.astype(np.float32) for q in np.meshgrid(x,y,z,indexing='ij'))
grow=np.clip((3.6-gy)/5,.15,1.3)*rough; D=[(noise(S,(.5,1.1,.5))*.7+noise(S,(.2,.45,.2))*.4)*grow for _ in range(3)]
q=(np.abs(gx+D[0])/h,(gy+2*D[1]-y0)/h,(gz+D[2]*.8-Z[0])/h); q=[np.clip(v,0,s-1.01) for v,s in zip(q,W.shape)]; i=[v.astype(int) for v in q]; f=[v-k for v,k in zip(q,i)]; out=0
for c in range(8): b=[(c>>k)&1 for k in range(3)]; out=out+W[i[0]+b[0],i[1]+b[1],i[2]+b[2]]*reduce(np.multiply,[f[k] if b[k] else 1-f[k] for k in range(3)])
out*=np.clip((gz+.02)/.06,0,1)*np.clip((gy+38)/22,0,1); out[out<.03]=0
g=openvdb.FloatGrid(); g.copyFromArray(out.astype(np.float32)); m=openvdb.createLinearTransform(H); m.postTranslate((float(x[0]),float(y[0]),float(z[0]))); g.transform=m; g.name='density'; openvdb.write(R+'build/vapour/cloud.vdb',grids=[g])
bpy.ops.wm.open_mainfile(filepath=R+'vehicles/f16c/airframe/F-16C Block 52 airframe.blend'); sc=bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ('CAMERA','LIGHT') or any(w in o.name for w in ('Flame','flame','Burner','Shock','glow')): o.hide_render=True
bpy.ops.object.volume_import(filepath=R+'build/vapour/cloud.vdb'); vo=bpy.context.object; vo.location=(0,0,0); vo.rotation_euler=(0,0,0); mt=bpy.data.materials.new('Cloud'); mt.use_nodes=True; N=mt.node_tree; N.nodes.clear(); o=N.nodes.new('ShaderNodeOutputMaterial'); v=N.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value=(1,1,1,1); v.inputs['Density'].default_value=1.5; v.inputs['Anisotropy'].default_value=.55; N.links.new(v.outputs[0],o.inputs['Volume']); vo.data.materials.clear(); vo.data.materials.append(mt)
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.20,.26,.36,1); w.node_tree.nodes['Background'].inputs[1].default_value=.9
s=bpy.data.objects.new('Sun',bpy.data.lights.new('Sun','SUN')); sc.collection.objects.link(s); s.data.energy=4.2; s.data.color=(1,.80,.58); s.data.angle=.01; s.rotation_euler=Vector((-.75,.35,-.55)).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=900,location=(0,0,-45)); p=bpy.context.object; gm=bpy.data.materials.new('G'); gm.use_nodes=True; b=gm.node_tree.nodes['Principled BSDF']; t=gm.node_tree.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=60; c=gm.node_tree.nodes.new('ShaderNodeValToRGB'); c.color_ramp.elements[0].color=(.006,.012,.005,1); c.color_ramp.elements[1].color=(.05,.065,.03,1); gm.node_tree.links.new(t.outputs[0],c.inputs[0]); gm.node_tree.links.new(c.outputs[0],b.inputs['Base Color']); p.data.materials.append(gm)
sc.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices(); [setattr(q,'use','RTX' in q.name) for q in pr.devices]; sc.cycles.device='GPU'; sc.cycles.samples=96; sc.cycles.use_denoising=True; sc.cycles.volume_bounces=6; sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=960,540,100; sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=.3
cam=bpy.data.objects.new('C',bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_end=3000
for k,(e,at,lens) in dict(rear=((3.5,-21,4.5),(0,-1,.6),38),rear_low=((-2.,-17,1.6),(0,0,.5),34),side=((-13,8,2.2),(0,-.8,.3),38),top=((-3,-1,21),(0,-1.2,0),45)).items():
    cam.location=e; cam.data.lens=lens; cam.rotation_euler=(Vector(at)-Vector(e)).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=R+f'build/vapour/{tag}_{k}.png'; bpy.ops.render.render(write_still=True)
