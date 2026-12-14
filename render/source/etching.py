"""An orbitable ink print of the field. All playback is native Blender.

The log radius of a point in the animated volume carries its material
coordinates through magnification. Four wavefronts can overlap in 3D.
"""
import bpy
import numpy as np
from scale import START,FPS,LENGTH,zoom,clock,phase,Camera,ramp
import echo
import signals
from drift import course,head
from lens import Graph

class Paint(Graph):
    def __init__(self,name,tree=None):
        self.g=tree or bpy.data.node_groups.new(name,'ShaderNodeTree')
        if tree is None:
            self.ins=self.node('NodeGroupInput','',-900,200)
            self.out=self.node('NodeGroupOutput','',900,200)

    def vec(self,x,y,label,op,*args):
        n=self.node('ShaderNodeVectorMath',label,x,y,operation=op)
        self.wire(n,*args)
        return n.outputs[1 if op in ['LENGTH','DOT_PRODUCT','DISTANCE'] else 0]

    def mix(self,x,y,label,f,low,high):
        n=self.node('ShaderNodeMix',label,x,y,data_type='RGBA',clamp_factor=True)
        for v,i in [(f,0),(low,6),(high,7)]:
            if isinstance(v,tuple):v=(*v,1.)
            self.set(v,n.inputs[i])
        return n.outputs[2]

    def group(self,child,x,y,*args):
        n=self.node('ShaderNodeGroup','',x,y,node_tree=child.g)
        n.width=225
        self.wire(n,*args)
        return n

def engrave():
    a=Paint('Cut   |   Follow the material')
    a.ins.location=(-1500,385)
    p=a.port('Position','Vector')
    stop=a.port('Magnification')
    frequency=a.port('Lines per octave',default=7.,bounds=(1.,48.))
    dest=a.port('Lines',output=True)
    grain=a.port('Tone',output=True)
    radius=a.vec(-1230,461,'Radius from pole','LENGTH',p)
    radial=a.math(-995,444,'Log radius','LOGARITHM',radius,2.)
    coord=a.math(-760,425,'Undo the zoom','SUBTRACT',radial,stop)
    unit=a.vec(-1226,126,'Direction','NORMALIZE',p)
    scale=a.math(-986,-107,'Across scales','MULTIPLY',coord,.53)
    warp=a.node('ShaderNodeTexNoise','Carve with the current',-497,124,noise_dimensions='4D')
    for key,value in [('Vector',unit),('W',scale),('Scale',2.45),('Detail',3.2),('Roughness',.48),('Distortion',.43)]:
        a.set(value,warp.inputs[key])
    raised=a.math(-230,449,'Bend the cut','MULTIPLY_ADD',warp.outputs[0],1.36,coord)
    turn=a.math(8,456,'Distance between lines','MULTIPLY',raised,frequency)
    radians=a.math(248,447,'Phase','MULTIPLY',turn,6.2831853)
    wave=a.math(485,445,'Strata','COSINE',radians)
    shape=a.math(722,433,'Positive band','MULTIPLY_ADD',wave,.5,.5)
    line=a.math(962,440,'Fine edge','POWER',shape,17.)
    hair=a.math(720,190,'Fine cutting tool','MULTIPLY_ADD',radians,2.01,-1.34)
    ripple=a.math(962,180,'Fine undulation','COSINE',hair)
    band=a.math(1189,179,'Only the crest','MULTIPLY_ADD',ripple,2.3,-1.3,clamp=True)
    fibre=a.math(1431,443,'Ghost line','MULTIPLY_ADD',band,.31,line)
    irregular=a.math(690,-134,'Broken stroke','MULTIPLY_ADD',warp.outputs[0],1.61,-.41,clamp=True)
    dry=a.math(1673,444,'Dry brush','MULTIPLY',fibre,irregular)
    a.set(dry,dest)
    a.set(warp.outputs[0],grain)
    a.out.location=1937,421
    return a

def polish():
    a=Paint('Light   |   Carbon and silver')
    a.ins.location=(-1358,440)
    n=a.port('Normal','Vector')
    view=a.port('View direction','Vector')
    lines=a.port('Lines')
    wash=a.port('Tone')
    under=a.port('Immersion')
    out=a.port('Surface','Color',output=True)
    mask=a.port('Density',output=True)
    d=a.vec(-1072,680,'Key light','DOT_PRODUCT',n,(-.63,.69,.36))
    key=a.math(-807,689,'Soft sky','MULTIPLY_ADD',d,.55,.49,clamp=True)
    viewcos=a.vec(-1057,337,'Surface angle','DOT_PRODUCT',n,view)
    facing=a.math(-824,330,'Facing','ABSOLUTE',viewcos)
    rim=a.math(-590,333,'Rim','SUBTRACT',1.,facing)
    ink=a.math(-345,346,'Dry edge','POWER',rim,3.8)
    reflection=a.vec(-1057,-148,'Reflection','REFLECT',view,n)
    strip=a.vec(-816,-108,'Studio strip','DOT_PRODUCT',reflection,(.063,.91,.41))
    sheet=a.math(-585,-110,'On both sides','ABSOLUTE',strip)
    sheen=a.math(-355,-97,'Silk','POWER',sheet,14.)
    hue=a.math(-367,757,'Ink variation','MULTIPLY',key,wash)
    body=a.math(-108,716,'Body','MULTIPLY_ADD',hue,.46,.006)
    clear=a.math(-96,357,'Paler in the centre','MULTIPLY',body,facing)
    bright=a.math(168,503,'Reflections','MULTIPLY_ADD',sheen,.72,clear)
    cut=a.math(163,180,'Pinstripe','MULTIPLY_ADD',lines,.41,bright,clamp=True)
    edge=a.math(410,149,'Ink rim','MULTIPLY_ADD',ink,-1.6,cut,clamp=True)
    white=a.mix(677,771,'Ink on paper',edge,(.0012,.0014,.002),(.89,.79,.64))
    contour=a.math(453,-177,'Glow at depth','MULTIPLY_ADD',lines,.71,bright)
    peak=a.math(686,-189,'Coloured rim','MULTIPLY_ADD',ink,.35,contour)
    blue=a.mix(951,-38,'Ink in water',peak,(.0005,.0011,.005),(.078,.188,.251))
    surface=a.mix(1214,552,'Immerse the surface',under,white,blue)
    opaque=a.math(-105,-374,'Soft shadows','MULTIPLY_ADD',hue,-.44,.78)
    coverage=a.math(145,-394,'Lines on glass','MULTIPLY_ADD',lines,.12,opaque)
    opaque=a.math(407,-408,'Solid edges','MULTIPLY_ADD',rim,.73,coverage,clamp=True)
    a.set(a.math(1153,-251,'Dense at depth','MULTIPLY_ADD',under,.29,opaque,clamp=True),mask)
    a.set(surface,out)
    a.out.location=1485,534
    return a

def shell():
    a=Paint('Note   |   Spherical wave')
    a.ins.location=(-1160,500)
    p=a.port('Surface','Vector')
    origin=a.port('Origin','Vector')
    inv=a.port('Scale')
    radius=a.port('Radius')
    gain=a.port('Brightness')
    tint=a.port('Ink','Color')
    out=a.port('Light','Vector',output=True)
    d=a.vec(-896,558,'Distance to the note','DISTANCE',p,origin)
    q=a.math(-650,556,'Back to birth scale','MULTIPLY',d,inv)
    gap=a.math(-402,546,'Travelling front','SUBTRACT',q,radius)
    dist=a.math(-151,566,'Inside or outside','ABSOLUTE',gap)
    core=a.math(104,566,'Bright core','MULTIPLY_ADD',dist,-116.,1.,clamp=True)
    width=a.math(102,253,'Halo','MULTIPLY_ADD',dist,-16.,1.,clamp=True)
    soft=a.math(355,271,'Diffusion','POWER',width,3.8)
    value=a.math(607,581,'Core and halo','MULTIPLY_ADD',core,1.93,soft)
    energy=a.math(855,571,'Note strength','MULTIPLY',value,gain)
    a.set(a.vec(1093,573,'Pigment','SCALE',tint,None,None,energy),out)
    a.out.location=(1341,578)
    return a

def animate_waves(waves,fps):
    schedule=sorted([(*q,False) for q in echo.INVITATION]+[(*q,True) for q in echo.REPLY])
    previous=[-1.]*len(waves)
    for when,speed,gain,answer in schedule:
        i=previous.index(min(previous))
        previous[i]=when+2.12
        mode=(answer and when<35.) or (not answer and when>40.)
        ink=(1.,.092,.014,1.) if mode else (1.,.44,.073,1.)
        u=head(when) if answer else signals.source(when)
        birth=zoom(when)
        start=round(clock(when)*fps)+1
        end=round(clock(when+2.12)*fps)+1
        for k in sorted(set([start,end,*range(start+1,end,4)])):
            t=phase((k-1)/fps)
            age=t-when
            f=zoom(t)
            radius=(age+.28*age*age)*speed
            amp=gain*ramp(0.,.079,age)*ramp(2.12,.78,age)
            if k in (start,end):amp=0.
            for j,value in enumerate([10*course.at(u,f),.1*2**(birth-f),radius,amp,ink]):
                pin=waves[i].inputs[1+j]
                pin.default_value=value
                pin.keyframe_insert(data_path='default_value',frame=k)

def build(s,ob,fps):
    m=bpy.data.materials.new('Soundings   |   Moving etching')
    m.diffuse_color=(.17,.20,.25,1.)
    ob.data.materials.append(m)
    tree=m.node_tree
    tree.nodes.clear()
    a=Paint('',tree)
    info=a.node('ShaderNodeNewGeometry','The angular field',-1486,682)
    mag=a.node('ShaderNodeAttribute','Magnification',-1482,222,attribute_name='Stops')
    level=a.node('ShaderNodeValue','Immersion',-668,29).outputs[0]
    surface=info.outputs['Position']
    cut=a.group(engrave(),-1016,523,surface,mag.outputs['Fac'],8.68)
    colour=a.group(polish(),-571,658,info.outputs['Normal'],info.outputs['Incoming'],
                   cut.outputs['Lines'],cut.outputs['Tone'],level)
    note=shell()
    waves=[]
    for j in range(4):
        w=a.group(note,-974+290*j,-289,surface)
        w.label='Voice '+str(j+1)
        w.inputs['Brightness'].default_value=0.
        waves.append(w)
    animate_waves(waves,fps)
    pair=a.vec(220,-283,'Voices I and II','ADD',waves[0].outputs[0],waves[1].outputs[0])
    other=a.vec(220,-580,'Voices III and IV','ADD',waves[2].outputs[0],waves[3].outputs[0])
    total=a.vec(463,-305,'All the waves','ADD',pair,other)
    lit=a.vec(706,370,'Light in the ink','ADD',total,colour.outputs[0])
    emit=a.wire(a.node('ShaderNodeEmission','Paint the sea',959,371),lit)
    transparent=a.node('ShaderNodeBsdfTransparent','Paper showing through',967,133)
    visible=a.wire(a.node('ShaderNodeMixShader','Optical density',1234,394),
                   colour.outputs['Density'],transparent.outputs[0],emit)
    a.set(visible,a.node('ShaderNodeOutputMaterial','',1487,374).inputs['Surface'])
    m.surface_render_method='BLENDED'
    m.use_transparency_overlap=False
    for n in tree.nodes:n.select=False
    world=bpy.data.worlds.new('Soundings   |   Paper or ink')
    bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    s.world=world
    for t in (0.,*np.linspace(21.33,26.95,18),*np.linspace(55.55,59.63,18),64.):
        k=round(clock(t)*fps)+1
        depth=ramp(21.33,26.95,t)*ramp(59.63,55.55,t)
        level.default_value=depth
        level.keyframe_insert(data_path='default_value',frame=k)
        paper=np.array([.925,.84,.697])*(1.-depth)**2.4+np.array([.0015,.004,.012])*depth
        bg.inputs[0].default_value=(*paper,1.)
        bg.inputs[0].keyframe_insert(data_path='default_value',frame=k)

    # Store the magnification in the evaluated volume, where either animation
    # or the modifier's manual setting can change the spacing of the cuts.
    g=ob.modifiers[0].node_group
    incoming=next(n for n in g.nodes if n.type=='GROUP_INPUT')
    out=next(n for n in g.nodes if n.type=='GROUP_OUTPUT')
    src=out.inputs[0].links[0].from_socket
    write=g.nodes.new('GeometryNodeStoreNamedAttribute')
    write.data_type='FLOAT'
    write.domain='POINT'
    write.label='Bind lines to the surface'
    write.location=(452,232)
    write.width=209
    write.inputs['Name'].default_value='Stops'
    g.links.new(src,write.inputs['Geometry'])
    g.links.new(incoming.outputs['Magnification'],write.inputs['Value'])
    mat=g.nodes.new('GeometryNodeSetMaterial')
    mat.label='Engraving'
    mat.location=(717,229)
    mat.width=175
    mat.inputs['Material'].default_value=m
    g.links.new(write.outputs[0],mat.inputs[0])
    out.location=(945,233)
    g.links.new(mat.outputs[0],out.inputs[0])
    write.select=mat.select=False
    s.render.engine='BLENDER_EEVEE'
    s.eevee.taa_render_samples=8
    s.eevee.taa_samples=4
    s.render.compositor_device='GPU'
    return m
