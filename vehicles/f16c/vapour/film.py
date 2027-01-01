"""Draws the calculated vapour for pictures of a filmed scene of the game, with the same camera (Unreal's angle counts for a picture of 16:9, a wider one shows more at the sides), flight and wing bending; the jet is there, unseen, and hides what lies behind it. Run in Blender 5.3:
  blender --background --factory-startup --python vehicles/f16c/vapour/film.py -- <scene> <first> <last> [step] [light] [jet]   -> build/vapour/<scene>/00012.png, to be laid over the film (see join.py)
scene: folder in game/Saved/Test with scene.csv. light: how bright the sky is in the shot. jet: draw the jet as well, to see whether both lie exactly over each other. Clouds: calc.py first"""
import bpy, csv, math, os, sys, time, numpy as np, openvdb
from mathutils import Vector, Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(os.path.dirname(os.path.dirname(HERE)))+'/'; sys.path[:0]=[HERE,R+'vehicles/f16c']; sys.dont_write_bytecode=True
import wing_bend as WB
src=open(HERE+'/calc.py',encoding='utf-8').read(); ns={'np':np}; exec(src[src.index('def trail('):src.index('LOADS=')],ns); trail=ns['trail']          # the formula of the trails, without the C library
a=sys.argv[sys.argv.index('--')+1:]; scene=a[0]; first,last=int(a[1]),int(a[2]); step=int(a[3]) if len(a)>3 else 1; light=float(a[4]) if len(a)>4 else .5; show='jet' in a
d=np.load(R+'build/vapour/grid.npz'); GW,LO,tipG,X,Y,Z,RH=d['W'],d['g'],d['tip'],d['X'],d['Y'],d['Z'],float(d['RH']); h=X[1]-X[0]; CG=-2.05; V0,T,P0=247.,288.,93500.
rows=list(csv.DictReader(open(R+f'game/Saved/Test/{scene}/scene.csv'))); film=[i for i,q in enumerate(rows) if q['filmed']=='1']; A=lambda *k:np.array([[float(q[c]) for c in k] for q in rows])
t=A('t')[:,0]; C,F,UP=A('cx','cy','cz'),A('fx','fy','fz'),A('ux','uy','uz'); J,N,U=A('jx','jy','jz'),A('nx','ny','nz'),A('jux','juy','juz'); Rt=np.cross(N,U); gl=A('g')[:,0]; fov=A('fov')[:,0]
loc=lambda k,p: np.stack([(p-J[k])@Rt[k],(p-J[k])@N[k]+CG,(p-J[k])@U[k]],-1); vec=lambda k,v: np.array([v@Rt[k],v@N[k],v@U[k]])
Hx,Hy,Hz=.06,.08,.05; x=np.arange(-5.7,5.7,Hx); y=np.arange(-17.,3.9,Hy); z=np.arange(-.7,2.5,Hz); S=(len(x),len(y),len(z)); gx,gy,gz=(q.astype(np.float32) for q in np.meshgrid(x,y,z,indexing='ij')); LAT=np.random.default_rng(4).normal(0,1,(6,64,64,64)).astype(np.float32); RISE=WB.rise(gx,np.clip(gy,-4.3,1)).astype(np.float32)
def noise(n,cell,shift):          # a soft random field that stands still in the air while the jet flies through it
    o=LAT[n]
    for ax,(q,c,s) in enumerate(zip((x,y,z),cell,(0,shift,0))): u=(q+s)/c; i=np.floor(u).astype(int); f=(u-i).astype(np.float32); f=f*f*(3-2*f); sh=[1,1,1]; sh[ax]=-1; o=np.take(o,i%64,ax)*(1-f.reshape(sh))+np.take(o,(i+1)%64,ax)*f.reshape(sh)
    return o
def sample(G,px,py,pz):
    q=[np.clip((v-o)/h,0,s-1.01) for v,o,s in zip((px,py,pz),(X[0],Y[0],Z[0]),G.shape)]; i=[v.astype(np.int32) for v in q]; f=[(v-k).astype(np.float32) for v,k in zip(q,i)]; out=0
    for c in range(8):
        b=[(c>>k)&1 for k in range(3)]; w=1.
        for k in range(3): w=w*(f[k] if b[k] else 1-f[k])
        out=out+G[i[0]+b[0],i[1]+b[1],i[2]+b[2]]*w
    return out*((py>Y[0])&(pz>Z[0]-.05))
def cloud(k):
    g=gl[k]; j=int(np.clip(np.searchsorted(LO,g)-1,0,len(LO)-2)); f=np.clip((g-LO[j])/(LO[j+1]-LO[j]),0,1); G=(GW[j]*(1-f)+GW[j+1]*f).astype(np.float32); far=247*t[k]
    # torn by turbulence: the more, the longer the air has been over the wing. The cloud itself stands over the wing and only the air runs through it; swirls that raced along with the air (4 m a picture) made it flash (owner, 1 January 2027). So they creep: 22 m/s, and the small ones are weak, as a picture is open for 2.5 m of flight and blurs them
    creep=22.*t[k]; n=[noise(m,(.42,2.4,.36),creep)*.85+noise(m+3,(.20,1.2,.18),creep*1.4)*.22 for m in range(3)]; e=[noise(m,(.6,9.,.6),far*.35) for m in (1,4)]; rough=.13*np.clip((2.6-gy)/4.5,.10,1.35)
    W=sample(G,np.abs(gx+n[0]*rough),gy+n[1]*rough*2,gz-RISE*g/5+n[2]*rough*.8)*np.clip((gz-RISE*g/5+.03)/.07,0,1)
    past=[m for m in range(k,max(-1,k-14),-1) if abs(t[k]-t[m]-(k-m)/60)<.02]; away=np.array([247*(t[k]-t[m]) for m in past]); rad=ns_r=None
    for sg in (1,-1):
        tip=np.array([loc(k,J[m]+Rt[m]*sg*4.88+N[m]*(-4.30-CG)+U[m]*(.012+.316*gl[m]/5)) for m in past]); o=np.argsort(tip[:,1]); ty,tx,tz,ta=tip[o,1],tip[o,0],tip[o,2],away[o]; tg=np.interp(gl[past],LO,tipG,left=0)[o]; near=np.flatnonzero(y<-4.30)
        cx,cz,sa,st=(np.interp(y,ty,q) for q in (tx,tz,ta,tg)); w=.5*np.minimum(1,np.maximum(-4.3-y,0)/9); r=np.sqrt((gx-cx[None,:,None].astype(np.float32)+e[0]*.07*w[None,:,None].astype(np.float32))**2+(gz-cz[None,:,None].astype(np.float32)+e[1]*.07*w[None,:,None].astype(np.float32))**2)
        for m in near: rr,ww=trail(st[m],max(sa[m],.02),V0,T,P0,RH); W[:,m]=np.maximum(W[:,m],np.interp(r[:,m],rr,ww,right=0))
    W[W<.02]=0; return W.astype(np.float32)
bpy.ops.wm.open_mainfile(filepath=R+'vehicles/f16c/airframe/F-16C Block 52 airframe.blend'); sc=bpy.context.scene; bend=[]; flame=[]
for o in list(bpy.data.objects):
    if o.type in ('CAMERA','LIGHT') or any(w in o.name for w in ('Flame','flame','Burner','Shock','glow')):
        o.hide_render=True;
        if o.name == 'Burner flame': flame.append(o); o.is_holdout=True          # with the afterburner on, the cloud is behind the flame
    elif o.type=='MESH':
        o.is_holdout=not show
        if o.data.shape_keys and 'Wing bend' in o.data.shape_keys.key_blocks: b=o.data.shape_keys.key_blocks['Wing bend']; b.slider_max=3; bend.append(b)
mt=bpy.data.materials.new('Cloud'); mt.use_nodes=True; n=mt.node_tree; n.nodes.clear(); o=n.nodes.new('ShaderNodeOutputMaterial'); v=n.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value=(1,1,1,1); v.inputs['Density'].default_value=1.5; v.inputs['Anisotropy'].default_value=.5; n.links.new(v.outputs[0],o.inputs['Volume'])
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); dt=nt.nodes.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=-.25; mr.inputs[2].default_value=.9; mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(.13,.12,.115,1); mx.inputs[7].default_value=(1.12,1.0,1.0,1); nt.links.new(tc.outputs['Generated'],dt.inputs[0]); nt.links.new(dt.outputs['Value'],mr.inputs[0]); nt.links.new(mr.outputs[0],mx.inputs[0]); nt.links.new(mx.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=light*1.6
sc.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices(); [setattr(q,'use','RTX' in q.name) for q in pr.devices]; cy=sc.cycles; cy.device='GPU'; cy.samples=256; cy.use_adaptive_sampling=False; cy.use_denoising=True; cy.volume_bounces=5; rd=sc.render; rd.resolution_x,rd.resolution_y,rd.resolution_percentage=1920,804,100; rd.film_transparent=True; rd.image_settings.file_format='PNG'; rd.image_settings.color_mode='RGBA'; rd.image_settings.compression=30; sc.view_settings.view_transform='Standard'
cam=bpy.data.objects.new('C',bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_start=.05; cam.data.sensor_fit='HORIZONTAL'; out=R+f'build/vapour/{scene}'; os.makedirs(out,exist_ok=True); vo=None; T0=time.time()
for p in range(first,min(last,len(film)-1)+1,step):
    k=film[p]; W=cloud(k); f=out+f'/{os.getpid()}_{p}.vdb'; gr=openvdb.FloatGrid(); gr.copyFromArray(W); gr.transform=openvdb.createLinearTransform([[Hx,0,0,0],[0,Hy,0,0],[0,0,Hz,0],[float(x[0]),float(y[0]),float(z[0]),1]]); gr.name='density'; openvdb.write(f,grids=[gr])
    if vo: q=vo.data; bpy.data.objects.remove(vo); bpy.data.volumes.remove(q); os.remove(old)          # a name of its own for every picture: Blender keeps a file it has read, and drew the same two clouds in turn
    old=f
    bpy.ops.object.volume_import(filepath=f); vo=bpy.context.object; vo.location=(0,0,0); vo.rotation_euler=(0,0,0); vo.data.materials.clear(); vo.data.materials.append(mt)
    for b in bend: b.value=gl[k]/5
    for o in flame: o.hide_render=float(rows[k]['burner'])<.15
    e,fw,up=loc(k,C[k]),vec(k,F[k]),vec(k,UP[k]); rt=np.cross(fw,up); cam.matrix_world=Matrix([[rt[i],up[i],-fw[i],e[i]] for i in range(3)]+[[0,0,0,1]]); cam.data.angle=2*math.atan(math.tan(math.radians(fov[k]/2))*9/16*rd.resolution_x/rd.resolution_y); dt.inputs[1].default_value=(Rt[k][2],N[k][2],U[k][2]); rd.filepath=out+f'/{p:05d}'+('_jet' if show else '')+'.png'; bpy.ops.render.render(write_still=True)
print('VAPOUR',first,last,'%.1f s a picture'%((time.time()-T0)/max(1,len(range(first,last+1,step)))))
