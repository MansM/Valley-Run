import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import sys, time; sys.path.insert(0,ROOT_+'/assets/airframe')
import bpy, airframe as A, addon_utils, math
from mathutils import Vector
VIEWS=dict(three=((9.2,14.5,3.7),(0,-.35,.62),45),front=((0,13.5,-.05),(0,2,-.05),62),hero=((-3.3,6.6,-1.15),(-.1,2.0,-.42),38),side=((-42,-.1,.7),(0,-.1,.7),0),below=((-6,7,-10),(0,-.3,0),42),rear=((-4.6,-11.2,1.5),(0,-6.0,.25),48),noz=((-1.6,-9.6,.85),(0,-6.6,.05),42),top=((0,-.2,40),(0,-.2,0),0),nose=((2.9,8.2,1.5),(0,3.5,.25),45),pit=((-2.2,5.2,2.1),(0,2.5,.7),50),close=((-1.9,5.2,-1.15),(0,2.0,-.62),40),wingcam=((-4.2,-3.6,1.0),(-.8,2.2,.2),24),tail=((5.5,-9.5,2.4),(0,-5.3,1.2),45),belly=((0,1,-14),(0,-1,0),50),fq=((4.2,8.2,.4),(0,2.6,-.05),55),spine=((2.5,-3.5,3.2),(0,-.3,.6),35),gun=((-3.2,3.0,1.0),(-.6,1.7,.1),50),burn=((-9.5,-13.5,1.6),(0,-8.2,.1),45),burnb=((-2.2,-13.2,.7),(0,-7.0,.05),50),blades=((1.0,6.2,1.25),(0,4.2,.45),50))
def studio(scheme=1., burner=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc=bpy.context.scene; r,C=A.build(scheme); light(sc)
    if not burner:
        for o in C['F16_Burner'].objects: o.hide_render=True
    return sc,r,C
def light(sc):
    w=bpy.data.worlds.new('Studio'); sc.world=w; n=A.Nd(w); z=n('ShaderNodeSeparateXYZ',{0:n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]
    rp=n('ShaderNodeValToRGB',{0:n.math('ADD',n.math('MULTIPLY',z,.5),.5)}); e=rp.color_ramp.elements; e[0].color=(.30,.29,.27,1); e[0].position=.40; e[1].color=(.42,.55,.78,1); e[1].position=1.; q=e.new(.52); q.color=(.80,.84,.88,1)
    n('ShaderNodeOutputWorld',{0:n('ShaderNodeBackground',{0:rp.outputs[0],1:.8}).outputs[0]})
    c=bpy.data.collections.new('Studio'); sc.collection.children.link(c)
    L=bpy.data.lights.new('Key','SUN'); L.energy=4.6; L.angle=.02; L.color=(1,.94,.86); o=bpy.data.objects.new('Key',L); c.objects.link(o); o.rotation_euler=Vector((.22,.66,.72)).to_track_quat('Z','Y').to_euler()
    sc.render.engine='CYCLES'; k=sc.cycles; k.device='CPU'; k.use_denoising=True; k.denoiser='OPENIMAGEDENOISE'; k.max_bounces=6; k.transparent_max_bounces=32; k.sample_clamp_indirect=4; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
def cam(sc,k):
    p,t,l=VIEWS[k]; cd=bpy.data.cameras.new(k); cd.clip_start=.01; o=bpy.data.objects.new('View '+k,cd); bpy.data.collections['Studio'].objects.link(o); o.location=p; q=(Vector(t)-Vector(p)).to_track_quat('-Z','Y'); o.rotation_euler=q.to_euler()
    if k=='top': o.rotation_euler=(0,0,-math.pi/2)
    if l: cd.lens=l
    else: cd.type='ORTHO'; cd.ortho_scale=15.9
    return o
def shoot(sc,k,W,spp,path):
    sc.camera=cam(sc,k); sc.render.resolution_x=W; sc.render.resolution_y=int(W*{'side':.36,'top':.68}.get(k,.62)); sc.cycles.samples=spp; sc.render.filepath=path; t=time.time(); bpy.ops.render.render(write_still=True); print(k,round(time.time()-t,1),flush=True)
if __name__=='__main__':
    t=time.time(); W,spp=int(sys.argv[1]),int(sys.argv[2]); sch=float(sys.argv[4]) if len(sys.argv)>4 else 1.; bn=len(sys.argv)>5
    sc,r,C=studio(sch,bn); print('built',round(time.time()-t,1),A.NTRI,sum(A.NTRI.values()),flush=True)
    if len(sys.argv)>6:
        for o in bpy.data.objects:
            q={'Flap':20,'Lead':-22,'Stab':-14,'Rudd':18,'Spee':0}.get(o.name[:4])
            if q is not None: o.rotation_mode='QUATERNION'; o.rotation_quaternion=o.rotation_quaternion@__import__('mathutils').Quaternion((1,0,0),math.radians(q if 'Speed' not in o.name else (-30 if 'upper' in o.name else 30)))
    for k in sys.argv[3].split(','): shoot(sc,k,W,spp,f'{ROOT_}/assets/airframe/r/{k}.png')
