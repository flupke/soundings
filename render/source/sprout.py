"""An all-native Grease Pencil instrument for the eight-arm encounter."""
import sys
import math
import time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pocket import Nodes
from scale import TAU, ROOT

class Builder(Nodes):
    def gn(self,key,label,x,y,*args,**props):
        return self.wire(self.node('GeometryNode'+key,label,x,y,**props),*args)
    def fn(self,key,label,x,y,*args,**props):
        return self.wire(self.node('FunctionNode'+key,label,x,y,**props),*args)
    def xy(self,x,y,label,i,j,k=0.):
        return self.wire(self.node('ShaderNodeCombineXYZ',label,x,y),i,j,k)
    def store(self,x,y,geo,key,value):
        return self.gn('StoreNamedAttribute',key,x,y,geo,None,key,value,data_type='FLOAT',domain='POINT')
    def wave(self,x,y,label,q,k,shift):
        arg=self.math(x,y,'Phase','MULTIPLY_ADD',q,k,shift)
        return self.math(x+231,y,label,'SINE',arg)
    def rotate(self,x,y,label,r,axis,angle):
        d=self.fn('AxisAngleToRotation',label,x,y,axis,angle)
        return self.fn('RotateRotation','Turn',x+230,y+74,r,d,rotation_space='LOCAL')
    def ring(self,x,y,u):
        co=self.math(x,y,'Cosine','COSINE',u)
        si=self.math(x,y-203,'Sine','SINE',u)
        return self.xy(x+238,y,'Circle',co,si)
    def scale(self,x,y,label,vec,m):
        return self.vec(x,y,label,'SCALE',vec,None,None,m)
    def shade(self,x,y,curve,mat):
        return self.gn('SetMaterial','Pigment',x,y,curve,None,mat)

def stroke():
    a=Builder('Petal   |   The two spirals')
    a.ins.location=(-1810,452)
    time=a.port('Phase')
    twist=a.port('Bend')
    turns=a.port('Curl')
    out=a.port('Nib','Geometry',output=True)
    seed=a.gn('CurvePrimitiveLine','Start with one line',-1486,896,(0.,0.,0.),(1.,0.,0.))
    line=a.gn('ResampleCurve','Sample the stroke',-1226,894,seed,None,None,176)
    u=a.gn('SplineParameter','Along the line',-1461,384)
    t=a.math(-1208,407,'Outward motion','MULTIPLY',u,2.4,clamp=True)
    r=a.math(-972,304,'Bend the stem','SUBTRACT',t,1.)
    angle=a.math(-740,301,'Arm angle','MULTIPLY',r,twist)
    root=a.ring(-482,337,angle)
    stem=a.scale(19,480,'Draw out',root,t)
    p=a.math(-1209,-225,'Terminal curl','SUBTRACT',u,.41666667,clamp=True)
    theta=a.math(-955,-251,'Rotation','MULTIPLY',p,turns)
    q=a.math(-701,-156,'Log radius','MULTIPLY',theta,-.246)
    fade=a.math(-479,-163,'Keep shrinking','EXPONENT',q)
    c=a.ring(-476,-438,theta)
    curve=a.scale(14,-245,'Inward spiral',c,fade)
    tail=a.vec(242,-241,'At the tip','SUBTRACT',curve,(1.,0.,0.))
    end=a.scale(491,-221,'Relative size',tail,.234)
    direction=a.fn('AxisAngleToRotation','Meet the tangent',263,94,(0.,0.,1.),-.757)
    rotated=a.fn('RotateVector','Join',744,-10,end,direction)
    flat=a.vec(987,470,'Continuous line','ADD',stem,rotated)
    h=a.wave(741,-298,'Depth',u,6.11,time)
    lift=a.math(1232,-237,'Keep the root fixed','MULTIPLY',h,t)
    off=a.scale(1480,-19,'Out of plane',(0.,0.,.132),lift)
    pos=a.vec(1722,542,'Three dimensions','ADD',flat,off)
    result=a.gn('SetPosition','Press the nib',1969,847,line,None,pos)
    a.set(result,out)
    a.out.location=(2200,843)
    return a

def rosette():
    a=Builder('Crown   |   A ring of strokes')
    a.ins.location=(-1188,325)
    branch=a.port('Nib','Geometry')
    count=a.port('Arms','Int')
    time=a.port('Phase')
    out=a.port('Stems','Geometry',output=True)
    mesh=a.gn('MeshLine','One seed per arm',-888,606,count,None,(0.,0.,0.),(0.,0.,0.))
    i=a.gn('InputIndex','Number',-874,205)
    step=a.math(-882,-45,'Angle per arm','DIVIDE',TAU,count)
    phi=a.math(-645,123,'Radial pattern','MULTIPLY',step,i)
    bend=a.wave(-403,157,'Pitch',phi,3.,time)
    beta=a.math(101,143,'Incline','MULTIPLY',bend,.31)
    z=a.math(-397,-136,'Slow turn','ADD',phi,time)
    angles=a.xy(344,286,'Opening',.12,beta,z)
    rot=a.fn('EulerToRotation','Placement',559,302,angles)
    placed=a.gn('InstanceOnPoints','Lay the arms out',794,603,mesh,None,branch,None,None,rot)
    curve=a.gn('RealizeInstances','Stems',1037,601,placed)
    a.set(curve,out)
    a.out.location=(1288,600)
    return a

def children():
    a=Builder('Birth   |   Branch at the wavefront')
    a.ins.location=(-1754,492)
    live=a.port('Current','Geometry')
    arm=a.port('Nib','Geometry')
    span=a.port('Pulse duration')
    size=a.port('Scale')
    bend=a.port('Bend')
    time=a.port('Phase')
    out=a.port('Children','Geometry',output=True)
    u=a.gn('SplineParameter','Along the parent',-1503,279)
    t0=a.attr(-1504,-38,'Arrival')
    stamp=a.math(-1257,223,'Time at the junction','MULTIPLY_ADD',u,span,t0)
    curve=a.store(-1028,618,live,'Arrival',stamp)
    points=a.node('GeometryNodeCurveToPoints','Three junctions',-794,581,mode='COUNT')
    cloud=a.wire(points,curve,5)
    heading=a.fn('AxesToRotation','Inherit the tangent',-212,108,
                 points.outputs['Tangent'],points.outputs['Normal'],primary_axis='X',secondary_axis='Z')
    i=a.gn('InputIndex','Junction',-806,181)
    index=a.math(-553,219,'Position on parent','MODULO',i,5.)
    loc=a.math(-301,325,'Edges','SUBTRACT',index,2.)
    ok=a.math(-44,337,'Exclude endpoints','COMPARE',loc,0.,1.4)
    turn=a.math(-554,-33,'Alternation','MODULO',index,2.)
    direction=a.math(-307,-115,'Left or right','MULTIPLY_ADD',turn,2.,-1.)
    delta=a.math(-59,-157,'Spread','MULTIPLY_ADD',direction,.54,bend)
    rot=a.rotate(214,49,'Turn the brush',heading,(0.,0.,1.),delta)
    skew=a.wave(-299,-417,'Flex',index,4.71,time)
    pitch=a.math(169,-408,'Slope','MULTIPLY',skew,.43)
    rotation=a.rotate(676,116,'Depth',rot,(0.,1.,0.),pitch)
    length=a.math(649,-273,'Narrow near the end','MULTIPLY_ADD',index,-.096,1.05)
    extent=a.math(912,-235,'Scale down','MULTIPLY',size,length)
    inst=a.gn('InstanceOnPoints','Next generation',1182,611,cloud,ok,arm,None,None,rotation,extent)
    q=a.gn('RealizeInstances','Independent branches',1416,608,inst)
    a.set(q,out)
    a.out.location=(1662,614)
    return a

def beacon():
    a=Builder('Spark   |   The moving junction')
    a.ins.location=(-1080,366)
    lines=a.port('Paths','Geometry')
    duration=a.port('Duration')
    age=a.port('Time since birth')
    out=a.port('Paths','Geometry',output=True)
    along=a.gn('SplineParameter','Along the full stem',-826,104)
    delay=a.math(-573,110,'Arrival here','MULTIPLY',along,duration)
    gap=a.math(-334,122,'Time since signal','SUBTRACT',age,delay)
    fill=a.math(-101,121,'Signal width','MULTIPLY',gap,4.2)
    square=a.math(160,134,'Pulse','MULTIPLY',fill,fill)
    pulse=a.math(398,142,'Point of light','SUBTRACT',1.,square,clamp=True)
    q=a.store(672,494,lines,'spark',pulse)
    a.set(q,out)
    a.out.location=(901,463)
    return a

def transit():
    """When the front reaches a junction it launches the child. The rear
    travels in that same direction, so a fading line never draws backwards.
    """
    a=Builder('Pulse   |   From root to tip')
    a.ins.location=(-1508,526)
    live=a.port('Current','Geometry')
    span=a.port('Pulse duration')
    age=a.port('Time')
    weight=a.port('Brush width')
    level=a.port('Depth')
    out=a.port('Branches','Geometry',output=True)
    arrived=a.attr(-1242,217,'Arrival')
    rel=a.math(-982,273,'Time since birth','SUBTRACT',age,arrived)
    head=a.math(-712,198,'Front','DIVIDE',rel,span,clamp=True)
    released=a.math(-963,-26,'Leave the root','SUBTRACT',rel,2.38)
    end=a.math(-706,-22,'Rear','DIVIDE',released,span,clamp=True)
    amount=a.math(-455,125,'Live fraction','SUBTRACT',head,end)
    done=a.math(-201,164,'Invisible','LESS_THAN',amount,.002)
    current=a.gn('DeleteGeometry','Live branches',49,650,live,done,domain='CURVE')
    lit=a.group(beacon(),327,664,current,span,rel)[0]
    trimmed=a.gn('TrimCurve','Draw forward',626,651,lit,None,end,head)
    factor=a.gn('SplineParameter','Path',62,274)
    wave=a.wave(293,267,'Ink variation',factor,16.,age)
    tap=a.math(294,23,'Pointed end','SUBTRACT',1.,factor)
    rounded=a.math(520,25,'Dry edge','POWER',tap,.64)
    body=a.math(770,267,'Brush','MULTIPLY_ADD',wave,.38,1.)
    pressure=a.math(1004,270,'Taper','MULTIPLY',rounded,body)
    width=a.math(1239,273,'Width','MULTIPLY',weight,pressure)
    growing=a.math(748,-38,'Ease the ends','POWER',amount,.33)
    fine=a.math(1470,275,'Ink','MULTIPLY',width,growing)
    spark=a.attr(1008,-86,'spark')
    filled=a.math(1248,-106,'Hot nib','MULTIPLY_ADD',spark,.86,1.)
    r=a.math(1718,246,'Travelling pulse','MULTIPLY',filled,fine)
    taper=a.gn('SetCurveRadius','Taper the ink',1977,649,trimmed,None,r)
    recorded=a.gn('StoreNamedAttribute','Generation',2222,648,taper,None,'generation',level,
                  data_type='INT',domain='CURVE')
    a.set(recorded,out)
    a.out.location=(2493,650)
    return a

def paint():
    a=Builder('Flow   |   Call and response')
    a.ins.location=(-970,546)
    live=a.port('Current','Geometry')
    span=a.port('Pulse duration')
    phase=a.port('Time')
    weight=a.port('Brush width')
    level=a.port('Depth')
    out=a.port('Branches','Geometry',output=True)
    shot=transit()
    join=a.node('GeometryNodeJoinGeometry','One stream',806,614)
    for i,side in enumerate(['Question','Answer']):
        y=701-i*532
        shift=a.math(-692,y,'Phase','ADD',phase,.5*i)
        wave=a.math(-446,y,'Loop','FRACT',shift)
        clock=a.math(-190,y,'Traverse the tree','MULTIPLY',wave,4.48)
        line=a.group(shot,82,y,live,span,clock,weight,level)[0]
        id=a.gn('StoreNamedAttribute',side,386,y,line,None,'reply',i,data_type='INT',domain='CURVE')
        a.set(id,join.inputs[0])
    a.set(join.outputs[0],out)
    a.out.location=(1056,622)
    return a

def fibres():
    a=Builder('Brush   |   Split the bristles')
    a.ins.location=(-1698,583)
    paths=a.port('Paths','Geometry')
    count=a.port('Bristles','Int')
    phase=a.port('Time')
    spread=a.port('Spread')
    out=a.port('Drawing','Geometry',output=True)
    dup=a.node('GeometryNodeDuplicateElements','Bristles',-1416,775,domain='SPLINE')
    expanded=a.wire(dup,paths,None,count)
    k=dup.outputs['Duplicate Index']
    main=a.math(-1131,524,'Central stroke','LESS_THAN',k,.5)
    tip=a.gn('SplineParameter','Along the line',-1404,240)
    theta=a.math(-1148,252,'Position in brush','MULTIPLY',k,2.4)
    t=a.math(-907,241,'Turn','MULTIPLY_ADD',phase,-3.,theta)
    angle=a.math(-656,257,'Twist','MULTIPLY_ADD',tip,9.21,t)
    w=a.math(-441,255,'Sine','SINE',angle)
    z=a.math(-441,41,'Cosine','COSINE',angle)
    normal=a.gn('InputNormal','Side',-693,-283)
    tangent=a.gn('InputTangent','Direction',-684,-492)
    axis=a.vec(-445,-268,'Depth','CROSS_PRODUCT',normal,tangent)
    first=a.scale(-190,246,'Outward',normal,w)
    second=a.scale(-188,-24,'Through',axis,z)
    q=a.vec(43,274,'Swirl','ADD',first,second)
    radius=a.gn('InputRadius','Brush width',-865,-698)
    r=a.math(-417,-556,'Bristle reach','MULTIPLY',radius,spread)
    life=a.math(-647,-719,'Travel','MULTIPLY',tip,3.14159265)
    factor=a.math(-413,-793,'Separate from root','SINE',life)
    depth=a.math(-151,-554,'Away from spine','MULTIPLY',r,factor)
    cover=a.math(71,-522,'Variation','MULTIPLY_ADD',w,.45,.87)
    offset=a.math(315,-404,'Lateral displacement','MULTIPLY',cover,depth)
    control=a.pick(565,-381,'Keep one in the centre',main,offset,0.,'FLOAT')
    displacement=a.scale(828,232,'Filaments',q,control)
    brush=a.gn('SetPosition','Lift from the tip',1092,776,expanded,None,None,displacement)
    weight=a.pick(593,-6,'Width',main,.147,.74,'FLOAT')
    width=a.math(847,5,'Width per hair','MULTIPLY',weight,radius)
    tapered=a.gn('SetCurveRadius','Write with each hair',1330,771,brush,None,width)
    taper=a.math(1094,207,'Warmth','MULTIPLY_ADD',tip,.65,.16)
    light=a.math(1329,149,'Moving highlights','MULTIPLY_ADD',z,.235,taper)
    line=a.store(1581,774,tapered,'glint',light)
    alpha=a.pick(1325,-115,'Density',main,.58,1.,'FLOAT')
    ink=a.store(1836,774,line,'opacity',alpha)
    a.set(ink,out)
    a.out.location=(2096,781)
    return a

def stain():
    a=Builder('Light   |   Ink in suspension')
    a.ins.location=(-1271,359)
    gold=a.port('Root ink','Color')
    branch=a.port('Branches','Color')
    highlight=a.port('Light','Color')
    out=a.port('Colour','Color',output=True)
    generation=a.attr(-998,595,'generation','INT')
    reply=a.attr(-989,297,'reply','INT')
    level=a.math(-723,553,'Swap on the reply','ADD',generation,reply)
    odd=a.math(-490,533,'Alternate on each split','MODULO',level,2.)
    pigment=a.pick(-247,537,'Ink colour',odd,gold,branch,'RGBA')
    energy=a.attr(-241,223,'glint')
    intensity=a.math(29,198,'Spark','POWER',energy,3.5,clamp=True)
    spark=a.attr(-214,-61,'spark')
    travelling=a.math(314,108,'Light on the current','MULTIPLY_ADD',spark,.94,intensity,clamp=True)
    mixing=a.node('ShaderNodeMix','Light moves up each line',574,541,data_type='RGBA',clamp_factor=True)
    for v,i in [(travelling,0),(pigment,6),(highlight,7)]:a.set(v,mixing.inputs[i])
    a.set(mixing.outputs[2],out)
    a.out.location=(821,561)
    return a

def build(o,palette):
    a=Builder('Soundings   |   Living ink')
    a.ins.location=(-1710,632)
    a.port('Geometry','Geometry')
    count=a.port('Arms','Int',default=8,bounds=(2,21))
    depth=a.port('Generations','Int',default=4,bounds=(1,5),desc='Three side currents grow from each complete arm')
    ratio=a.port('Child scale',default=.404,bounds=(.13,.66))
    bend=a.port('Bend',default=1.74,bounds=(-2.8,3.8))
    turns=a.port('Curl',default=17.4,bounds=(3.,35.))
    brush=a.port('Brush width',default=.0145,bounds=(.002,.058))
    bristles=a.port('Bristles','Int',default=4,bounds=(1,7))
    spread=a.port('Spread',default=4.8,bounds=(0.,12.))
    speed=a.port('Cycles','Int',default=1,bounds=(0,8))
    offset=a.port('Phase',default=.017,bounds=(0.,1.))
    gold=a.port('Root ink','Color',default=(.97,.145,.012,1.))
    red=a.port('Branches','Color',default=(.024,.362,.565,1.))
    highlight=a.port('Glint','Color',default=(1.,.848,.594,1.))
    out=a.port('Geometry','Geometry',output=True)
    t=a.gn('InputSceneTime','Timeline',-1685,-107)
    cycles=a.math(-1458,-91,'Cycles per second','DIVIDE',speed,8.)
    ph=a.math(-1223,-31,'Time','MULTIPLY_ADD',t,cycles,offset)
    time=a.math(-975,-14,'Radians','MULTIPLY',ph,TAU)
    age=ph
    nib=a.group(stroke(),-912,592,time,bend,turns)[0]
    stems=a.group(rosette(),-649,638,nib,count,time)[0]
    first=a.node('GeometryNodeRepeatInput','',-255,690)
    last=a.node('GeometryNodeRepeatOutput','',1164,702)
    first.pair_with_output(last)
    last.repeat_items.clear()
    last.repeat_items.new('GEOMETRY','Current')
    last.repeat_items.new('GEOMETRY','Drawing')
    a.set(depth,first.inputs[0])
    a.set(stems,first.inputs['Current'])
    n=first.outputs[0]
    span=a.math(-23,409,'Faster as it shrinks','POWER',.64,n)
    width=a.math(-18,139,'Finer as it shrinks','POWER',.54,n)
    thick=a.math(211,167,'Brush pressure','MULTIPLY',width,brush)
    it=a.math(-20,-152,'Next depth','ADD',n,1.)
    scale=a.math(222,-128,'Child length','POWER',ratio,it)
    next_live=a.group(children(),558,796,first.outputs['Current'],nib,span,scale,bend,time)[0]
    visible=a.group(paint(),551,381,first.outputs['Current'],span,age,thick,n)[0]
    mix=a.node('GeometryNodeJoinGeometry','Keep the parent',842,494)
    for path in [first.outputs['Drawing'],visible]:a.set(path,mix.inputs[0])
    a.set(next_live,last.inputs['Current'])
    a.set(mix.outputs[0],last.inputs['Drawing'])
    lines=a.group(fibres(),1445,690,last.outputs['Drawing'],bristles,time,spread)[0]
    gp=a.gn('CurvesToGreasePencil','Grease Pencil',1719,672,lines,None,False)
    gp=a.gn('SetGreasePencilDepth','Depth order',1968,672,gp,depth_order='3D')
    gp=a.shade(2216,671,gp,palette[0])
    pigment=a.group(stain(),2079,248,gold,red,highlight)[0]
    ink=a.gn('SetGreasePencilColor','Paint each filament',2473,668,gp,None,pigment,1.,mode='STROKE')
    a.set(ink,out)
    a.out.location=(2722,660)
    m=o.modifiers.new('Branching instrument','NODES')
    m.node_group=a.g
    return m

def instrument(s):
    s.name='Soundings | 03   Branching instrument'
    s.render.engine='BLENDER_EEVEE'
    s.render.fps=30
    s.frame_start=1
    s.frame_end=240
    s.render.resolution_x=1920
    s.render.resolution_y=1080
    s.render.resolution_percentage=100
    s.eevee.taa_render_samples=9
    s.view_settings.view_transform='Standard'
    gp=bpy.data.grease_pencils.new('Live ink')
    o=bpy.data.objects.new('Seed   |   Live branches',gp)
    s.collection.objects.link(o)
    colors=[('Ink wash',(.98,.98,.98))]
    for label,col in colors:
        m=bpy.data.materials.new(label)
        bpy.data.materials.create_gpencil_data(m)
        m.grease_pencil.color=(*col,1.)
        gp.materials.append(m)
    mod=build(o,gp.materials)
    s.world=bpy.data.worlds.new('Deep water')
    bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.0018,.0038,.010,1.)
    sh=s.display.shading
    sh.light='STUDIO'
    sh.background_type='WORLD'
    data=bpy.data.cameras.new('Glass')
    cam=bpy.data.objects.new('Study',data)
    s.collection.objects.link(cam)
    cam.location=(.22,-.58,4.2)
    cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
    data.lens=29.4
    s.camera=cam
    s.view_layers[0].objects.active=o
    o.select_set(True,view_layer=s.view_layers[0])
    import light
    s.render.compositor_device='GPU'
    glow=light.build(s,24)
    s.compositing_node_group.name='Soundings   |   Starlight'
    glow.default_value=.93
    s.frame_set(81)
    return o

def test():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    o=instrument(s)
    dest=ROOT/'.work'/(sys.argv[-1] if '--' in sys.argv else 'instrument')
    dest.mkdir(exist_ok=True,parents=True)
    s.render.resolution_percentage=50
    for j,k in enumerate([1,26,52,81,120,190]):
        s.frame_set(k)
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        print('Frame',k,len(e.data.layers),len(e.data.materials))
        print('Warnings',[item.message for item in o.modifiers[0].node_warnings])
        for layer in e.data.layers:
            frame=layer.current_frame()
            if frame:
                print('Live curves',len(frame.drawing.strokes))
        s.render.filepath=str(dest/f'{j:04d}.png')
        bpy.ops.render.render(write_still=True)
    s.frame_set(81)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'watch.blend'),compress=True)

if __name__=='__main__':test()
