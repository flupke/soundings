"""The same 3D recurrence as the CUDA renderer, as an editable volume in Blender."""
import sys
import time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
from scale import AXIS, STOPS, Camera, zoom, phase, FPS, LENGTH, START, PRE, LAP, LAST
from lens import Graph

class Nodes(Graph):
    def vec(self,x,y,label,op,*args):
        n=self.node('ShaderNodeVectorMath',label,x,y,operation=op)
        self.wire(n,*args)
        return n.outputs[1 if op in ['DOT_PRODUCT','LENGTH','DISTANCE'] else 0]
    def pick(self,x,y,label,cond,lo,hi,kind='VECTOR'):
        n=self.node('GeometryNodeSwitch',label,x,y,input_type=kind)
        return self.wire(n,cond,lo,hi)
    def sample(self,x,y,label,geo,field,index,kind):
        n=self.node('GeometryNodeSampleIndex',label,x,y,data_type=kind,domain='POINT',clamp=True)
        return self.wire(n,geo,field,index)

def stage():
    a=Nodes('01   |   Fold parameters')
    geo=a.port('Sequence','Geometry')
    idx=a.port('Level','Int')
    a.ins.location=(-705,184)
    for j,(label,kind) in enumerate([('Axis','FLOAT_VECTOR'),('Scale','FLOAT'),('Curl','FLOAT'),('Core','FLOAT')]):
        dest=a.port(label,'Vector' if j==0 else 'Float',output=True)
        y=491-j*302
        value=a.node('GeometryNodeInputPosition','Axes',-386,y).outputs[0] if j==0 else a.attr(-385,y,label,kind)
        a.set(a.sample(-74,y,label,geo,value,idx,kind),dest)
    a.out.location=(267,189)
    return a

def mapping():
    a=Nodes('02   |   Square about a moving axis')
    p=a.port('Point','Vector')
    axis=a.port('Axis','Vector')
    step=a.port('Scale')
    out=a.port('Fold','Vector',output=True)
    t=a.vec(-608,275,'Axial part','DOT_PRODUCT',p,axis)
    r=a.vec(-608,-70,'Radius squared','DOT_PRODUCT',p,p)
    k=a.math(-364,275,'Linear and quadratic terms','MULTIPLY_ADD',t,2.,step)
    x=a.vec(-109,275,'Stretch','SCALE',p,None,None,k)
    y=a.vec(-111,-59,'Return','SCALE',axis,None,None,r)
    q=a.vec(158,281,'Translated square','SUBTRACT',x,y)
    a.set(q,out)
    a.out.location=(410,250)
    return a

def twist():
    a=Nodes('03   |   Roll the filaments')
    p=a.port('Point','Vector')
    axis=a.port('Axis','Vector')
    angle=a.port('Curl')
    core=a.port('Core')
    out=a.port('Point','Vector',output=True)
    r=a.vec(-660,199,'Radius squared','DOT_PRODUCT',p,p)
    x=a.math(-419,140,'Core falloff','ADD',r,core)
    f=a.math(-201,198,'Soft centre','DIVIDE',r,x)
    theta=a.math(30,197,'Turn in radians','MULTIPLY',angle,f)
    rot=a.wire(a.node('FunctionNodeAxisAngleToRotation','Twist',266,206),axis,theta)
    q=a.wire(a.node('FunctionNodeRotateVector','Rotate about the pole',496,274),p,rot)
    a.set(q,out)
    a.set(theta,a.port('Angle',output=True))
    a.set(f,a.port('Response',output=True))
    a.out.location=(750,277)
    return a

def derivative():
    a=Nodes('04   |   Distance estimate')
    p=a.port('Sample','Vector')
    axis=a.port('Axis','Vector')
    ratio=a.port('Scale')
    angle=a.port('Angle')
    turn=a.port('Response')
    d=a.port('Derivative')
    out=a.port('Next','Float',output=True)
    half=a.math(-654,431,'Offset','MULTIPLY',ratio,.5)
    delta=a.vec(-428,433,'Pole','SCALE',axis,None,None,half)
    q=a.vec(-196,432,'Relative point','ADD',p,delta)
    r=a.vec(42,423,'Length','LENGTH',q)
    pair=a.math(287,421,'Expansion','MULTIPLY',r,2.)
    alt=a.math(-617,-79,'Outer edge','SUBTRACT',1.,turn)
    mag=a.math(-364,-74,'Roll','ABSOLUTE',angle)
    m=a.math(-117,-45,'Slope','MULTIPLY',mag,alt)
    m=a.math(109,-49,'Twist correction','MULTIPLY',m,.16)
    sq=a.math(341,-50,'One plus square','MULTIPLY_ADD',m,m,1.)
    root=a.math(582,-52,'Magnitude','SQRT',sq)
    root=a.math(805,-26,'Shear','ADD',m,root)
    scale=a.math(627,421,'Propagate','MULTIPLY',d,pair)
    a.set(a.math(1059,392,'Bound','MULTIPLY',scale,root),out)
    a.out.location=(1304,392)
    return a

def volume_density():
    a=Nodes('05   |   Fine ink')
    p=a.port('Sample','Vector')
    d=a.port('Derivative')
    radius=a.port('Radius')
    out=a.port('Density',output=True)
    r=a.vec(-637,416,'Length','LENGTH',p)
    escaped=a.math(-390,454,'Escaped','GREATER_THAN',r,6.)
    log=a.math(-389,142,'Log radius','LOGARITHM',r,2.718281828)
    q=a.math(-115,144,'Distance term','MULTIPLY',log,r)
    q=a.math(118,147,'Local expansion','DIVIDE',q,d)
    q=a.math(360,153,'Escape boundary','MULTIPLY',q,escaped)
    q=a.math(598,156,'Finite stroke','DIVIDE',q,radius)
    q=a.math(834,154,'Soft threshold','MULTIPLY_ADD',q,-.275,1.,clamp=True)
    a.set(q,out)
    a.out.location=(1102,145)
    return a

def fold():
    a=Nodes('Soundings   |   Recursive field')
    a.ins.location=(-1440,390)
    geo=a.port('Sequence','Geometry')
    stop=a.port('Magnification',default=4.,bounds=(0.,46.),desc='In stops. Increasing by one doubles the current magnification')
    start=a.port('Start level','Int',default=0,bounds=(0,115))
    count=a.port('Iterations','Int',default=54,bounds=(3,150))
    roll=a.port('Curl weight',default=1.,bounds=(0.,2.))
    radius=a.port('Stroke width',default=.0043)
    out=a.port('Density',output=True)
    pos=a.node('GeometryNodeInputPosition','Sample the volume',-1120,-45).outputs[0]
    origin=a.sample(-1070,471,'Previous expansion',geo,a.attr(-1368,-162,'Expansion'),start,'FLOAT')
    rel=a.math(-829,472,'Relative scale','SUBTRACT',origin,stop)
    mul=a.math(-590,472,'Power of two','POWER',2.,rel)
    p=a.vec(-343,470,'Scale to the field','SCALE',pos,None,None,mul)
    begin=a.node('GeometryNodeRepeatInput','',-95,483)
    end=a.node('GeometryNodeRepeatOutput','',1820,486)
    begin.pair_with_output(end)
    end.repeat_items.clear()
    end.repeat_items.new('VECTOR','Sample')
    end.repeat_items.new('FLOAT','Derivative')
    a.set(mul,begin.inputs['Derivative'])
    a.set(count,begin.inputs[0])
    a.set(p,begin.inputs['Sample'])
    sample=begin.outputs['Sample']
    idx=a.math(148,179,'Next level','ADD',start,begin.outputs[0])
    params=a.group(stage(),389,152,geo,idx)
    f=a.group(mapping(),666,465,sample,params['Axis'],params['Scale'])
    angle=a.math(668,91,'Turbulence','MULTIPLY',params['Curl'],roll)
    q=a.group(twist(),956,458,f[0],params['Axis'],angle,params['Core'])
    r=a.vec(676,-195,'Radius squared','DOT_PRODUCT',sample,sample)
    escape=a.math(956,-168,'Outside the set','GREATER_THAN',r,36.)
    p=a.pick(1249,466,'Keep escaped samples',escape,q[0],sample)
    a.set(p,end.inputs['Sample'])
    response=a.group(derivative(),1236,-72,sample,params['Axis'],params['Scale'],q['Angle'],q['Response'],begin.outputs['Derivative'])[0]
    accum=a.pick(1510,21,'Accumulate',escape,response,begin.outputs['Derivative'],'FLOAT')
    a.set(accum,end.inputs['Derivative'])
    a.set(a.group(volume_density(),2101,479,end.outputs['Sample'],end.outputs['Derivative'],radius)[0],out)
    a.out.location=(2410,472)
    return a

def make(s,resolution=72,level=5.8):
    data=bpy.data.meshes.new('Pole directions and turns')
    data.from_pydata(AXIS[:,:3].tolist(),[],[])
    for label,q in [('Scale',AXIS[:,3]),('Curl',AXIS[:,4]),('Core',AXIS[:,5]),('Expansion',STOPS[:-1])]:
        data.attributes.new(label,'FLOAT','POINT').data.foreach_set('value',np.ascontiguousarray(q,'f'))
    ob=bpy.data.objects.new('Fractal   |   Live volume',data)
    ob.scale=(10.,10.,10.)
    s.collection.objects.link(ob)
    a=Nodes('Soundings   |   3D microscope')
    geo=a.port('Geometry','Geometry')
    stop=a.port('Magnification',default=level,bounds=(0.,LAP),desc='Stops since the opening frame. Increase by one to double the magnification')
    offset=a.port('Fold offset','Int',default=0,bounds=(-12,27),desc='Drop more of the outer folds by raising this offset')
    count=a.port('Iterations','Int',default=54,bounds=(3,76))
    roll=a.port('Curl weight',default=1.,bounds=(0.,2.))
    vox=a.port('Resolution','Int',default=resolution,bounds=(24,224))
    spread=a.port('Stroke width',default=.0036,bounds=(.0001,.05))
    out=a.port('Geometry','Geometry',output=True)
    a.ins.location=(-1810,131)
    absolute=a.math(-1543,333,'Camera reference','ADD',stop,START)
    prior=a.math(-1540,-16,'Skip linear folds','MULTIPLY_ADD',stop,1.79,1.79*(START+PRE-12.5))
    outer=a.math(-1293,-21,'Shift the window','ADD',prior,offset)
    start=a.math(-1037,-22,'First iteration','FLOOR',outer)
    value=a.group(fold(),-633,249,geo,absolute,start,count,roll,spread)[0]
    volume=a.wire(a.node('GeometryNodeVolumeCube','Build the volume',-351,246),value,0.,(-1.13,-1.13,-1.13),(1.13,1.13,1.13),vox,vox,vox)
    meshnode=a.node('GeometryNodeVolumeToMesh','Isosurface',-85,250)
    a.set(.5,meshnode.inputs['Threshold'])
    mesh=a.wire(meshnode,volume)
    surface=a.wire(a.node('GeometryNodeSetShadeSmooth','Smooth the surface',196,234),mesh)
    a.set(surface,out)
    a.out.location=(456,207)
    m=ob.modifiers.new('Recursive sea','NODES')
    m.node_group=a.g
    for g in bpy.data.node_groups:
        if g.bl_idname=='GeometryNodeTree':
            for n in g.nodes:n.select=False
    return ob

def configure(s,ob,frame,t,count=54):
    mod=ob.modifiers[0]
    level=zoom(t)-START
    for pin,value in [('Magnification',float(level)),('Iterations',count)]:
        key=mod.node_group.interface.items_tree[pin].identifier
        socket=getattr(mod.properties.inputs,key)
        if not hasattr(socket,'value'):
            print(dir(socket),mod.properties.inputs[key].to_dict())
        socket.value=value
        if frame!=0 and pin=='Magnification':
            ob.keyframe_insert(data_path=f'modifiers["{mod.name}"].properties.inputs.{key}.value',frame=frame)
    ob.update_tag()

def studio(s,camera=None):
    s.render.engine='BLENDER_WORKBENCH'
    s.view_settings.view_transform='Standard'
    s.display.render_aa='8'
    sh=s.display.shading
    sh.light='STUDIO'
    sh.studio_light='paint.sl'
    sh.color_type='MATERIAL'
    sh.show_cavity=True
    sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.6
    sh.curvature_valley_factor=1.6
    s.world=bpy.data.worlds.new('Studio')
    s.world.color=(.75,.71,.64)
    if camera is not None:
        s.collection.objects.link(camera)
        s.camera=camera
        return camera
    data=bpy.data.cameras.new('Survey')
    cam=bpy.data.objects.new('Observer',data)
    s.collection.objects.link(cam)
    s.camera=cam
    a=Camera(0.)
    data.lens=36./a.fov
    cam.location=a.eye*10.
    cam.rotation_mode='QUATERNION'
    cam.rotation_quaternion=Matrix(a.rot.T).to_quaternion()
    return cam

def animate(s,fps=FPS,resolution=88,film=None):
    ob=make(s,resolution)
    m=ob.modifiers[0]
    m.properties.inputs.Socket_5.value=resolution
    cam=studio(s,film.camera if film else None)
    if film:
        for x in film.objects:
            if x.type=='GREASEPENCIL' or x.name=='Focus':
                s.collection.objects.link(x)
        for mk in film.timeline_markers:s.timeline_markers.new(mk.name,frame=mk.frame)
    s.name='Soundings | 02   Inside the fold'
    s.render.fps=fps
    s.frame_start=1
    s.frame_end=fps*LENGTH
    s.render.resolution_x=1920
    s.render.resolution_y=1080
    s.render.resolution_percentage=100
    s.sync_mode='FRAME_DROP'
    for k in range(s.frame_end):
        t=phase(k/fps)
        configure(s,ob,k+1,t,54)
        if film is None:
            a=Camera(t)
            cam.location=a.eye*10.
            cam.rotation_quaternion=Matrix(a.rot.T).to_quaternion()
            cam.keyframe_insert(data_path='location',frame=k+1)
            cam.keyframe_insert(data_path='rotation_quaternion',frame=k+1)
    import etching
    etching.build(s,ob,fps)
    s.frame_set(1+round(6.42*fps))
    layer=s.view_layers[0]
    layer.update()
    for other in s.objects:other.select_set(False,view_layer=layer)
    ob.select_set(True,view_layer=layer)
    s.view_layers[0].objects.active=ob
    return ob

def export():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    o=animate(s)
    dest=Path(__file__).resolve().parent.parent/'.work'/'lab05'
    dest.mkdir(exist_ok=True,parents=True)
    for k in [1,151,344,751,926,1152,1312,1692,2042,2160]:
        s.frame_set(k)
        mesh=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        print(k,o.modifiers[0].properties.inputs.Socket_1.value,len(mesh.data.vertices))
    s.frame_set(155)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'watch.blend'),compress=True)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    o=make(s,108)
    studio(s)
    s.name='Soundings | 3D study'
    s.render.resolution_x=720
    s.render.resolution_y=405
    s.render.resolution_percentage=100
    dest=Path(__file__).resolve().parent.parent/'.work'/'pocket'
    dest.mkdir(exist_ok=True,parents=True)
    for j,sec in enumerate([.6,6.,14.,20.,28.,32.,38.,44.,47.]):
        configure(s,o,0,sec)
        t=time.monotonic()
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        print('Evaluated',sec,len(e.data.vertices),'vertices',len(e.data.polygons),'faces in',time.monotonic()-t,flush=True)
        s.render.filepath=str(dest/f'{j:04d}.png')
        bpy.ops.render.render(write_still=True)
    print('Errors',o.modifiers[0].node_warnings[:])
if __name__=='__main__':
    if '--export' in sys.argv:export()
    else:main()
