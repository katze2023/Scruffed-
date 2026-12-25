"""Renders the dumped scene in Blender, roughly the way URP would light it.

Run run.sh first. With STUDIO=1 only the two characters appear, in front of a plain backdrop. ORIGIN='3,0,-2.5' moves that point to the middle of the studio. The pose 'rest' puts the cat
at the origin and the owner at x = -1, and FACE='Open=1;Smile=.5' gives them an expression. Each shot is (name, pose, eye, look at, field of view, width, height, samples, exposure):
A tenth value is a point to follow, for film.py.
python tools/test/preview.py "[('room', 'idle', (0, 1, -3.4), (0, .4, -1.2), 58, 960, 540, 10, -.4)]"
"""
import os,sys,math,numpy as np,bpy
from mathutils import Matrix,Vector
from pathlib import Path
R=Path(__file__).resolve().parents[2]; OUT=Path(__file__).resolve().parent/'out'; shots=eval(sys.argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
import addon_utils; addon_utils.enable('cycles',default_set=True)
C=Matrix(((-1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
L=[l.rstrip('\n').split('|') for l in open(OUT/'scene.txt')]
def mat4(s):
    a=[float(x) for x in s.split()]; return Matrix(((a[3],a[6],a[9],a[0]),(a[4],a[7],a[10],a[1]),(a[5],a[8],a[11],a[2]),(0,0,0,1)))
amb=[[float(x) for x in l[1].split()] for l in L if l[0]=='ambient']
lin=lambda c:[(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c]
amb=[lin(a) for a in amb]
defs={}
for l in L:
    if l[0]=='mat': defs[l[1]]=(lin([float(x) for x in l[2].split()][:3]),float(l[2].split()[3]),l[3],dict(k.split('=') for k in l[4].split(';') if k))
used=set()
def image(p,data=False):
    im=bpy.data.images.load(str(R/p),check_existing=True); im.colorspace_settings.name='Non-Color' if data else 'sRGB'; im.alpha_mode='CHANNEL_PACKED'; return im
def build(m):
    n=m.name.split('.')[0]; used.add(n)
    if n not in defs: print('NO MATERIAL',n); return
    col,al,tex,p=defs[n]; m.use_nodes=True; m.use_transparent_shadow=True; T=m.node_tree; T.nodes.clear(); N=T.nodes.new; K=T.links.new
    out=N('ShaderNodeOutputMaterial'); b=N('ShaderNodeBsdfPrincipled'); b.inputs['Metallic'].default_value=float(p.get('_Metallic',0)); b.inputs['Specular IOR Level'].default_value=.5*float(p.get('_SpecularHighlights',1))
    sm=float(p.get('_Smoothness',.5)); b.inputs['Roughness'].default_value=1-sm; csock=None
    rgb=N('ShaderNodeRGB'); rgb.outputs[0].default_value=(*col,1); csock=rgb.outputs[0]
    if tex:
        t=N('ShaderNodeTexImage'); t.image=image(tex); t.interpolation='Linear'
        x=N('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; K(t.outputs[0],x.inputs[6]); K(csock,x.inputs[7]); csock=x.outputs[2]
        if p.get('_SmoothnessTextureChannel')=='1':
            q=N('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; K(t.outputs[1],q.inputs[0]); q.inputs[1].default_value=-sm; q.inputs[2].default_value=1; K(q.outputs[0],b.inputs['Roughness'])
    K(csock,b.inputs['Base Color'])
    if '_BumpMap' in p:
        t2=N('ShaderNodeTexImage'); t2.image=image(p['_BumpMap'],True); nm=N('ShaderNodeNormalMap'); nm.inputs[0].default_value=float(p['_BumpScale']); K(t2.outputs[0],nm.inputs[1]); K(nm.outputs[0],b.inputs['Normal'])
    # URP-style ambient: trilight times AO, added as emission
    g=N('ShaderNodeNewGeometry'); sx=N('ShaderNodeSeparateXYZ'); K(g.outputs['Normal'],sx.inputs[0]); mr=N('ShaderNodeMapRange'); mr.inputs[1].default_value=-1; K(sx.outputs[2],mr.inputs[0]); cr=N('ShaderNodeValToRGB'); K(mr.outputs[0],cr.inputs[0])
    e=cr.color_ramp.elements; e[0].color=(*amb[2],1); e[1].color=(*amb[0],1); z=e.new(.5); z.color=(*amb[1],1)
    ao=N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.35; ao.samples=2
    mu=N('ShaderNodeMix'); mu.data_type='RGBA'; mu.blend_type='MULTIPLY'; mu.inputs[0].default_value=1; K(cr.outputs[0],mu.inputs[6]); K(csock,mu.inputs[7])
    mu2=N('ShaderNodeMix'); mu2.data_type='RGBA'; mu2.blend_type='MULTIPLY'; mu2.inputs[0].default_value=1; K(mu.outputs[2],mu2.inputs[6]); K(ao.outputs[0],mu2.inputs[7])
    em=N('ShaderNodeEmission'); K(mu2.outputs[2],em.inputs[0]); em.inputs[1].default_value=1-float(p.get('_Metallic',0))
    if '_EmissionColor' in p: em.inputs[0].default_value=(*[float(x) for x in p['_EmissionColor'].split()],1); [T.links.remove(k) for k in list(em.inputs[0].links)]
    if '_EmissionMap' in p: K(t.outputs[0],em.inputs[0]); em.inputs[1].default_value=float(p['_EmissionColor'].split()[0])
    ad=N('ShaderNodeAddShader'); K(b.outputs[0],ad.inputs[0]); K(em.outputs[0],ad.inputs[1]); last=ad.outputs[0]
    if al<1:
        tr=N('ShaderNodeBsdfTransparent'); gl=N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.03
        m1=N('ShaderNodeMixShader'); m1.inputs[0].default_value=al; K(tr.outputs[0],m1.inputs[1]); K(last,m1.inputs[2]); fr=N("ShaderNodeFresnel"); fr.inputs[0].default_value=1.4; m2=N("ShaderNodeMixShader"); bf=N("ShaderNodeMath"); bf.operation="MULTIPLY_ADD"; g2=N("ShaderNodeNewGeometry"); K(g2.outputs["Backfacing"],bf.inputs[0]); bf.inputs[1].default_value=-1; K(fr.outputs[0],bf.inputs[2]); bf.use_clamp=True; K(bf.outputs[0],m2.inputs[0]); K(m1.outputs[0],m2.inputs[1]); K(gl.outputs[0],m2.inputs[2]); last=m2.outputs[0]
    if '_Cutoff' in p and p.get('_AlphaClip')=='1':
        gt=N('ShaderNodeMath'); gt.operation='GREATER_THAN'; K(t.outputs[1],gt.inputs[0]); gt.inputs[1].default_value=float(p['_Cutoff']); tr=N('ShaderNodeBsdfTransparent'); mx=N('ShaderNodeMixShader'); K(gt.outputs[0],mx.inputs[0]); K(tr.outputs[0],mx.inputs[1]); K(last,mx.inputs[2]); last=mx.outputs[0]
    if n=='Ceiling' and os.environ.get('NO_CEILING'): last=N('ShaderNodeBsdfTransparent').outputs[0]   # for floor plans
    K(last,out.inputs[0])
STUDIO=os.environ.get('STUDIO'); MOVE=np.array([float(x) for x in os.environ.get('ORIGIN','0,0,0').split(',')]); face=lambda t:{k.split('=')[0]:float(k.split('=')[1]) for k in t.split(';') if k}
faces={l.split('|')[0]:face(l.rstrip('\n').split('|')[1]) for l in open(OUT/'faces.txt')} if (OUT/'faces.txt').exists() else {}
for l in open(OUT/'motion_faces.txt') if (OUT/'motion_faces.txt').exists() else []: faces.setdefault(l.split('|')[0],face(l.rstrip('\n').split('|')[1]))
faces['rest']=face(os.environ.get('FACE',''))
REST={'Cat':(0,0,0),'Owner':(-1,0,0)}
cache={}; poses={l.split('|')[0]:l.rstrip('\n').split('|')[1:] for l in open(OUT/'poses.txt')}
for l in open(OUT/'motion.txt') if (OUT/'motion.txt').exists() else []: poses.setdefault(l.split('|',1)[0],l.rstrip('\n').split('|')[1:])   # frames recorded by Clips.cs
SK={'Cat':[l.split('|') for l in open(OUT/'skeleton.txt')],'Owner':[l.split('|') for l in open(OUT/'skeleton_owner.txt')]}; bottle=[]
cat=[]; catM=None
for l in L:
    if l[0]!='model': continue
    f=l[1]; M=C@mat4(l[2])@C.inverted()
    if STUDIO and not f.endswith(('Cat.fbx','Owner.fbx','PillBottle.fbx')): continue
    if f not in cache:
        before=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=str(R/f)); new=[o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update(); me=[]
        for o in new:
            if o.type=='MESH': o.data.transform(o.matrix_world,shape_keys=True); me.append(o)
        if f.endswith(('Cat.fbx','Owner.fbx')):
            who=Path(f).stem; sk=SK[who]
            for o in me:
                o.modifiers.clear(); V=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',V); V=V.reshape(-1,3); unity=lambda V:np.stack([-V[:,0],V[:,2],-V[:,1]],1); U=unity(V); keys={}
                if o.data.shape_keys:
                    for k in list(o.data.shape_keys.key_blocks)[1:]: X=np.empty(V.size); k.data.foreach_get('co',X); keys[k.name]=unity(X.reshape(-1,3)-V)
                    o.shape_key_clear()
                W=np.zeros((len(V),len(sk))); gi={g.index:[s[0] for s in sk].index(g.name) for g in o.vertex_groups}
                for v in o.data.vertices:
                    for g in v.groups: W[v.index,gi[g.group]]=g.weight
                o.parent=None; o.matrix_world=Matrix(); o.visible_shadow=not o.name.startswith(('CatFur','CatHair','CatWh','CatCor','OwnerCor')); cat.append((o,U,W/np.maximum(W.sum(1,keepdims=True),1e-9),who,keys)); print(o.name,len(V),'bounds',U.min(0).round(3),U.max(0).round(3))
            for o in new:
                if o.type!='MESH': bpy.data.objects.remove(o)
            cache[f]=[]; continue
        cache[f]=[o.data for o in me]
        for o in new: bpy.data.objects.remove(o)
    for d in cache[f]:
        o=bpy.data.objects.new('x',d); o.matrix_world=M; (bottle.append(o) if 'PillBottle' in f else None); o.visible_shadow=not any(n in f for n in ('Panes','City','Court')); S.collection.objects.link(o)
for m in bpy.data.materials: build(m)
print('unused materials:',sorted(set(defs)-used-{'Sky'}))
GRID=None
if STUDIO:
    me=bpy.data.meshes.new('b'); bw=[(x,y,z) for z in (0,6) for x,y in ((-6,-6),(6,-6),(6,5),(-6,5))]; me.from_pydata(bw,[],[(0,1,2,3),(3,2,6,7),(1,5,6,2),(0,3,7,4),(0,4,5,1)]); wall=bpy.data.materials.new('Wall of the studio'); wall.use_nodes=True; wall.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.30,.31,.33,1); mt=bpy.data.materials.new('Backdrop'); mt.use_nodes=True; mt.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.42,.43,.45,1); mt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8; me.materials.append(mt); me.materials.append(wall); [setattr(f,'material_index',1) for f in list(me.polygons)[1:]]; o=bpy.data.objects.new('b',me); S.collection.objects.link(o)
    if os.environ.get('TILES'):   # a floor of 25 cm tiles, to see whether feet slide
        T=mt.node_tree; k=T.nodes.new('ShaderNodeTexChecker'); g=T.nodes.new('ShaderNodeNewGeometry'); GRID=T.nodes.new('ShaderNodeMapping'); k.inputs['Scale'].default_value=4; k.inputs['Color1'].default_value=(.40,.41,.43,1); k.inputs['Color2'].default_value=(.31,.32,.34,1); T.links.new(g.outputs['Position'],GRID.inputs['Vector']); T.links.new(GRID.outputs[0],k.inputs['Vector']); T.links.new(k.outputs[0],T.nodes['Principled BSDF'].inputs[0])
    for at,size,watt,col in (((-2.2,-2.6,2.9),1.6,150,(1,.94,.86)),((2.6,-1.6,1.8),1.8,60,(.82,.9,1)),((.6,2.6,2.8),1.2,130,(1,.97,.93))):   # key, fill and rim light
        d=bpy.data.lights.new('l','AREA'); d.size=size; d.energy=watt; d.color=col; o=bpy.data.objects.new('l',d); o.location=at; o.rotation_euler=(Vector(at)-Vector((0,0,.8))).to_track_quat('Z','Y').to_euler(); S.collection.objects.link(o)
for l in L:
    if l[0]!='light' or STUDIO:continue
    M=mat4(l[2]); d=bpy.data.lights.new('l','SUN' if l[1]=='Directional' else 'POINT'); d.color=lin([float(x) for x in l[3].split()]); I=float(l[4]); o=bpy.data.objects.new('l',d); S.collection.objects.link(o)
    if l[1]=='Directional': d.energy=I*math.pi; d.angle=.01; dr=(C@M).to_3x3()@Vector((0,0,1)); o.rotation_euler=(-dr).to_track_quat('Z','Y').to_euler()
    else: d.energy=I*4*math.pi*math.pi; d.shadow_soft_size=.02; d.specular_factor=.0; o.location=(C@M).translation; d.use_shadow=l[5]!='None'
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.72,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.6
S.render.engine='CYCLES'; S.render.use_persistent_data=True; c=S.cycles; c.max_bounces=12; c.diffuse_bounces=0; c.glossy_bounces=2; c.transmission_bounces=2; c.transparent_max_bounces=40; c.use_denoising=True; c.use_adaptive_sampling=True; c.sample_clamp_indirect=3
w.cycles_visibility.diffuse=False
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=92
cd=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cd); S.collection.objects.link(co); S.camera=co; cd.clip_start=.02
CUT=2.2
def U2B(p): return Vector((-p[0],-p[2],p[1]))
for name,pose,eye,at,fov,W_,H_,spp,ex,*more in shots:
    if more:   # a point to follow, and optionally the only character to draw
        MOVE=np.array(more[0],float); [setattr(o,'hide_render',len(more)>1 and who!=more[1]) for o,U,W,who,keys in cat]
        if GRID: GRID.inputs['Location'].default_value=(-MOVE[0],-MOVE[2],0)
    P=[[float(x) for x in s.split()] for s in poses['idle' if pose=='rest' else pose]]
    off={'Cat':0,'Owner':len(SK['Cat'])}
    for o,U,W,who,keys in cat:
        for n,k in faces.get(pose,{}).items():
            if n in keys: U=U+keys[n]*k
        A=np.zeros_like(U); sk=SK[who]
        if pose=='rest': A=U+np.array(REST[who],float); sk=[]
        for i,s in enumerate(sk):
            if W[:,i].max()<=0: continue
            h=np.array([float(x) for x in s[2].split()]); a=np.array(P[off[who]+i]); Rm=np.stack([a[3:6],a[6:9],a[9:12]],1); A+=W[:,i:i+1]*((U-h)@Rm.T+a[:3]-MOVE)
        o.data.vertices.foreach_set('co',np.stack([-A[:,0],-A[:,2],A[:,1]],1).reshape(-1)); o.data.update()
    bt=bottle[-1]; bt.matrix_world=C@mat4(poses['idle' if pose=='rest' else pose][-1])@C.inverted(); bt.hide_render='bottle' not in name
    e,t=U2B(eye),U2B(at); co.location=e; co.rotation_euler=(e-t).to_track_quat('Z','Y').to_euler(); cd.sensor_fit='VERTICAL'; plan=name.startswith('plan'); cd.type='ORTHO' if plan else 'PERSP'
    if plan: cd.ortho_scale=fov; cd.clip_start=eye[1]-CUT   # a floor plan: cut through the walls and look straight down
    else: cd.angle=math.radians(fov); cd.clip_start=.02
    S.render.resolution_x,S.render.resolution_y=W_,H_; c.samples=spp; S.view_settings.exposure=ex; S.render.filepath=str(OUT/f'{name}.jpg'); bpy.ops.render.render(write_still=True)
