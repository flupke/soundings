"""Intersect a 3D fold with parallel sheets.

Each triangle is copied once for every plane it crosses. A copy yields
two points, even when the slice spacing is finer than the volume grid.
Welding shared endpoints produces closed, orbitable contour lines.
"""
import bpy
from pocket import Nodes
from legend import Board,WATER,INK,BLUE,AMBER

def labels(a):
    for n in a.g.nodes:n.select=False
    return Board(a.g)

def corners():
    a=Nodes('05   |   Find the crossing planes')
    normal=a.port('Frequency','Vector')
    first=a.port('First','Int',output=True)
    total=a.port('Crossings','Int',output=True)
    a.ins.location=(-1340,652)
    cursor=a.node('GeometryNodeInputPosition','Position',-1350,487).outputs[0]
    level=a.vec(-1070,663,'Plane number','DOT_PRODUCT',cursor,normal)
    height=a.math(-830,664,'Lower surface','FLOOR',level)
    values=[]
    for j in range(3):
        y=296-310*j
        corner=a.wire(a.node('GeometryNodeCornersOfFace','Corner '+str(j+1),-1083,y),None,None,j)
        vertex=a.wire(a.node('GeometryNodeVertexOfCorner','Vertex '+str(j+1),-849,y),corner)
        sample=a.node('GeometryNodeFieldAtIndex','Height '+str(j+1),-554,y,domain='POINT',data_type='FLOAT')
        a.set(vertex,sample.inputs['Index'])
        a.set(height,sample.inputs['Value'])
        values.append(sample.outputs[0])
    x,y,z=values
    lo=a.math(-302,278,'Lower pair','MINIMUM',x,y)
    hi=a.math(-302,-57,'Upper pair','MAXIMUM',x,y)
    lower=a.math(-55,286,'Lowest corner','MINIMUM',lo,z)
    upper=a.math(-55,-57,'Highest corner','MAXIMUM',hi,z)
    a.set(a.math(197,275,'First plane','ADD',lower,1.),first)
    a.set(a.math(197,-50,'Number of cuts','SUBTRACT',upper,lower),total)
    a.out.location=(516,194)
    b=labels(a)
    b.frame('01    Number the intervals',BLUE,'NodeGroupInput','Position','Plane number','Lower surface').location.y+=77
    b.frame('02    Read all three vertices',WATER,*[title+' '+str(j+1) for title in ['Corner','Vertex','Height'] for j in range(3)])
    b.frame('03    Measure the span',AMBER,'Lower pair','Upper pair','Lowest corner','Highest corner','First plane','Number of cuts',shift=137)
    a.out.location.x+=137
    return a

def cross():
    a=Nodes('06   |   Mark each intersection')
    n=a.port('Frequency','Vector')
    height=a.port('Plane','Int')
    select=a.port('Crosses','Bool',output=True)
    location=a.port('Position','Vector',output=True)
    a.ins.location=(-1210,425)
    uv=a.node('GeometryNodeInputMeshEdgeVertices','The edge',-1210,13)
    p,q=uv.outputs['Position 1'],uv.outputs['Position 2']
    lo=a.vec(-953,384,'Start height','DOT_PRODUCT',p,n)
    hi=a.vec(-951,-36,'End height','DOT_PRODUCT',q,n)
    below=a.math(-664,441,'Start below','LESS_THAN',lo,height)
    above=a.math(-664,132,'End below','LESS_THAN',hi,height)
    hit=a.wire(a.node('FunctionNodeBooleanMath','Opposite sides',-375,452,operation='XOR'),below,above)
    a.set(hit,select)
    distance=a.math(-641,-210,'To plane','SUBTRACT',height,lo)
    width=a.math(-641,-523,'Edge height','SUBTRACT',hi,lo)
    t=a.math(-376,-203,'Fraction','DIVIDE',distance,width)
    mix=a.node('ShaderNodeMix','Point on edge',-65,-175,data_type='VECTOR',clamp_factor=True)
    a.set(t,mix.inputs[0])
    a.set(p,mix.inputs[4])
    a.set(q,mix.inputs[5])
    a.set(mix.outputs[1],location)
    a.out.location=(264,404)
    b=labels(a)
    b.frame('01    Project the endpoints',INK,'NodeGroupInput','The edge','Start height','End height',shift=-110)
    b.frame('02    Does the plane cross here?',WATER,'Start below','End below','Opposite sides')
    b.frame('03    Locate the crossing',AMBER,'To plane','Edge height','Fraction','Point on edge').location.y-=58
    return a

def reveal():
    a=Nodes('09   |   Open the shell')
    shell=a.port('Surface','Geometry')
    lines=a.port('Contours','Geometry')
    freq=a.port('Frequency','Vector')
    t=a.port('Reveal')
    result=a.port('Geometry','Geometry',output=True)
    a.ins.location=(-1358,420)
    p=a.node('GeometryNodeInputPosition','Point',-1333,-148).outputs[0]
    h=a.vec(-1079,104,'Relative height','DOT_PRODUCT',p,freq)
    stats=a.node('GeometryNodeAttributeStatistic','Depth of this fold',-830,325,data_type='FLOAT',domain='POINT')
    a.wire(stats,shell,None,h)
    stop=a.math(-526,227,'Cutting plane','MULTIPLY_ADD',t,stats.outputs['Range'],stats.outputs['Min'])
    below=a.math(-225,547,'Below the cut','LESS_THAN',h,stop)
    under=a.wire(a.node('GeometryNodeFieldOnDomain','Test every corner',29,562,domain='POINT',data_type='BOOLEAN'),below)
    keep=a.wire(a.node('GeometryNodeDeleteGeometry','Remaining shell',315,587,domain='FACE'),shell,under)
    rise=a.math(-235,220,'Lift trim','SUBTRACT',stop,h)
    sq=a.vec(-237,-58,'Normal squared','DOT_PRODUCT',freq,freq)
    ratio=a.math(19,160,'Signed gap','DIVIDE',rise,sq)
    movement=a.vec(275,137,'Move to rim','SCALE',freq,None,None,ratio)
    trimmed=a.wire(a.node('GeometryNodeSetPosition','Trim to the plane',599,546),keep,below,None,movement)
    ordinal=a.attr(-178,-455,'Slice','INT')
    inside=a.math(92,-416,'Hidden contours','GREATER_THAN',ordinal,stop)
    ink=a.wire(a.node('GeometryNodeDeleteGeometry','Revealed ink',360,-277,domain='POINT'),lines,inside)
    join=a.node('GeometryNodeJoinGeometry','One volume',879,424)
    for pin in [trimmed,ink]:a.set(pin,join.inputs[0])
    all_lines=a.math(846,-87,'Fully open','GREATER_THAN',t,.999999)
    whole=a.pick(1119,423,'Use all contours',all_lines,join.outputs[0],lines,kind='GEOMETRY')
    a.set(whole,result)
    a.out.location=(1392,389)
    b=labels(a)
    b.inputs('Outer skin',-225,854,['Surface'],['Remaining shell'])
    b.inputs('Cut sections',50,-209,['Contours'],['Revealed ink'])
    b.inputs('Full view',837,-405,['Contours','Reveal'],['Fully open','Use all contours'])
    b.frame('01    Fit to the fold',BLUE,'Point','NodeGroupInput','Relative height','Depth of this fold','Cutting plane',shift=-124)
    b.frame('02    Trim the surface',WATER,'Outer skin','Below the cut','Test every corner','Remaining shell','Lift trim','Normal squared','Signed gap','Move to rim','Trim to the plane')
    b.frame('03    Uncover the lines',AMBER,'Cut sections','Slice','Hidden contours','Revealed ink').location.y-=224
    b.frame('04    Assemble the drawing',INK,'One volume','Fully open','Use all contours','Full view',shift=185)
    a.out.location.x+=262
    b.trim()
    return a

def planes():
    a=Nodes('04   |   Space the planes')
    cuts=a.port('Slices','Int')
    angle=a.port('Turn')
    slant=a.port('Slant')
    out=a.port('Frequency','Vector',output=True)
    a.ins.location=(-2502,92)
    roll=a.math(-2203,73,'Turn counterclockwise','MULTIPLY',angle,-1.)
    axes=a.wire(a.node('ShaderNodeCombineXYZ','Inclination',-1945,73),slant,None,roll)
    rot=a.wire(a.node('FunctionNodeEulerToRotation','Alignment',-1705,76),axes)
    norm=a.wire(a.node('FunctionNodeRotateVector','Sheet normal',-1479,79),(0.,1.,0.),rot)
    pitch=a.math(-1641,-215,'Cuts per unit','MULTIPLY',cuts,1./2.26)
    freq=a.vec(-1220,106,'Plane normal','SCALE',norm,None,None,pitch)
    a.set(freq,out)
    a.out.location=(-951,85)
    labels(a)
    return a

def divide():
    a=Nodes('07   |   Cut the triangles')
    surface=a.port('Surface','Geometry')
    freq=a.port('Frequency','Vector')
    out=a.port('Segments','Geometry',output=True)
    a.ins.location=(-1543,594)
    tri=a.wire(a.node('GeometryNodeTriangulate','Triangles',-1235,596),surface)
    lo,qty=a.group(corners(),-985,6,freq)[:2]
    base=a.wire(a.node('GeometryNodeStoreNamedAttribute','First plane',-950,604,domain='FACE',data_type='INT'),
                tri,None,'First',lo)
    copy=a.node('GeometryNodeDuplicateElements','One per crossing',-701,595,domain='FACE')
    a.wire(copy,base,None,qty)
    first=a.attr(-696,-134,'First','INT')
    plane=a.math(-440,172,'Plane in this face','ADD',first,copy.outputs[1])
    numbered=a.wire(a.node('GeometryNodeStoreNamedAttribute','Slice number',-170,586,domain='FACE',data_type='INT'),
                    copy.outputs[0],None,'Slice',plane)
    separate=a.wire(a.node('GeometryNodeSplitEdges','Separate triangles',176,587),numbered)
    index=a.node('GeometryNodeInputIndex','Face index',182,193).outputs[0]
    panels=a.wire(a.node('GeometryNodeStoreNamedAttribute','Join only pairs',437,589,domain='FACE',data_type='INT'),
                  separate,None,'Pair',index)
    ordinal=a.attr(228,-73,'Slice','INT')
    crosses,point=a.group(cross(),510,104,freq,ordinal)[:2]
    pts=a.wire(a.node('GeometryNodeMeshToPoints','Two points per triangle',837,582,mode='EDGES'),
               panels,crosses,point,1.)
    pair=a.attr(837,150,'Pair','INT')
    segment=a.wire(a.node('GeometryNodePointsToCurves','Join the pair',1083,578),pts,pair)
    a.set(segment,out)
    a.out.location=(1817,579)
    b=labels(a)
    b.inputs('Cut direction',196,-297,['Frequency'],['Mark each intersection'])
    b.frame('01    Split faces across planes',WATER,'Find the crossing planes','First plane',
            'One per crossing','First','Plane in this face','Slice number',shift=109)
    b.frame('02    Mark crossings',INK,'Separate triangles','Face index','Join only pairs','Slice',
            'Cut direction','Mark each intersection',shift=204)
    b.frame('03    Connect pairs',BLUE,'Two points per triangle','Pair','Join the pair',shift=323)
    b.trim()
    return a

def draw():
    a=Nodes('08   |   Join the segments')
    segment=a.port('Segments','Geometry')
    nib=a.port('Width')
    out=a.port('Geometry','Geometry',output=True)
    a.ins.location=(513,583)
    wire=a.wire(a.node('GeometryNodeCurveToMesh','Line segments',1359,575),segment)
    paths=a.wire(a.node('GeometryNodeMergeByDistance','Weld endpoints',1623,574),wire,None,None,.000009)
    curve=a.wire(a.node('GeometryNodeMeshToCurve','Continuous contours',1876,574),paths)
    nibpos=a.attr(1798,80,'Slice','INT')
    nibpos.node.label='Ordinal'
    periodic=a.math(2039,51,'Every fifth','FLOORED_MODULO',nibpos,5.)
    dark=a.math(2290,51,'Heavy trace','LESS_THAN',periodic,.5)
    width=a.math(2542,58,'Pen size','MULTIPLY_ADD',dark,.321,.371)
    radius=a.math(2792,57,'Nib','MULTIPLY',width,nib)
    profile=a.wire(a.node('GeometryNodeCurvePrimitiveCircle','Profile',2697,331),4,None,None,None,1.)
    line=a.wire(a.node('GeometryNodeCurveToMesh','Hairline',3071,558),curve,profile,radius)
    power=a.math(3093,44,'Weight','ADD',dark,1.)
    relief=a.wire(a.node('GeometryNodeStoreNamedAttribute','Expose the ink',3373,543,domain='POINT',data_type='FLOAT'),
                  line,None,'Relief',power)
    a.set(relief,out)
    a.out.location=(3910,536)
    b=labels(a)
    b.inputs('Line weight',2537,-224,['Width'])
    b.frame('01    Draw continuous strokes',WATER,'Line segments','Weld endpoints',
            'Continuous contours',shift=-514)
    b.frame('02    Vary the line weight',AMBER,'Ordinal','Every fifth','Heavy trace',
            'Pen size','Line weight','Nib','Profile','Hairline','Weight','Expose the ink')
    b.trim()
    return a

def trace():
    a=Nodes('10   |   Trace the sections')
    surface=a.port('Surface','Geometry')
    cuts=a.port('Slices','Int')
    angle=a.port('Turn')
    slant=a.port('Slant')
    nib=a.port('Width')
    coverage=a.port('Reveal')
    out=a.port('Geometry','Geometry',output=True)
    a.ins.location=(-1131,326)
    freq=a.group(planes(),-824,65,cuts,angle,slant)[0]
    segment=a.group(divide(),-471,313,surface,freq)[0]
    relief=a.group(draw(),-127,305,segment,nib)[0]
    cut=a.group(reveal(),302,368,surface,relief,freq,coverage)
    a.set(cut[0],out)
    a.out.location=(630,352)
    b=labels(a)
    b.inputs('Weight',-447,-132,['Width'])
    b.inputs('Outer skin',-42,562,['Surface'],['Open the shell'])
    b.inputs('Opening',-48,-138,['Reveal'])
    b.via('Space the planes',-538,-266,'Open the shell')
    b.trim()
    return a

def build(o):
    g=o.modifiers[0].node_group
    a=Nodes.__new__(Nodes)
    a.g=g
    a.ins=g.nodes.new('NodeGroupInput')
    a.ins.label='Slices'
    a.ins.location=(830,185)
    coverage=a.port('Reveal',default=0.,bounds=(0.,1.),desc='Exchange the solid surface for a stack of contours')
    g.interface.items_tree['Reveal'].subtype='FACTOR'
    amount=a.port('Slices','Int',default=84,bounds=(0,160),desc='Number of cross sections per grid width. Zero keeps the surface')
    angle=a.port('Turn',default=.86,bounds=(-6.2832,6.2832),desc='Turn the cutting planes to follow an inner curl')
    slant=a.port('Slant',default=.422853926,bounds=(-1.57079633,1.57079633),desc='Angle from an upright section to a horizontal one')
    for key in ['Turn','Slant']:g.interface.items_tree[key].subtype='ANGLE'
    mark=next(n for n in g.nodes if n.label=='Bind lines to the surface')
    pin=mark.inputs['Geometry']
    src=pin.links[0].from_socket
    cond=a.math(1093,557,'Use slices','MULTIPLY',amount,coverage)
    ribs=a.group(trace(),1101,182,src,amount,angle,slant,a.ins.outputs['Stroke width'],coverage)[0]
    visible=a.pick(1401,464,'Skin or contours',cond,src,ribs,kind='GEOMETRY')
    a.set(visible,pin)
    for pin in a.ins.outputs:
        if not pin.is_linked:pin.hide=True
    for node in g.nodes:node.select=False
    pigment(o)
    # The modifier existed before these sockets were added. It kept the
    # zero values that Blender assigned at insertion.
    props=o.modifiers[0].properties.inputs
    for name in ['Reveal','Slices','Turn','Slant']:
        socket=g.interface.items_tree[name]
        getattr(props,socket.identifier).value=socket.default_value
    o.update_tag()
    return o

def pigment(o):
    from etching import Paint
    a=Paint('Light   |   Section inks')
    a.ins.location=(-1443,554)
    pos=a.port('Point','Vector')
    direction=a.port('To eye','Vector')
    dark=a.port('Immersion')
    normal=a.port('Ink','Color')
    out=a.port('Colour','Color',output=True)
    tag=a.node('ShaderNodeAttribute','Contour weight',-1406,-44,attribute_name='Relief')
    power=tag.outputs['Fac']
    axis=a.vec(-1132,534,'Outward','NORMALIZE',pos)
    facing=a.vec(-865,576,'Near side','DOT_PRODUCT',axis,direction)
    light=a.math(-614,589,'Falloff','MULTIPLY_ADD',facing,.45,.53,clamp=True)
    inner=a.math(-610,-132,'Through the ink','MULTIPLY_ADD',dark,4.6,-2.14,clamp=True)
    heavy=a.math(-1125,-64,'Every fifth','SUBTRACT',power,1.,clamp=True)
    tint=a.mix(-309,553,'Pencil',light,(.267,.236,.195),(.0013,.0021,.0035))
    wide=a.mix(-313,155,'Charcoal',light,(.112,.069,.036),(.001,.002,.003))
    page=a.mix(4,553,'On the page',heavy,tint,wide)
    cold=a.mix(-304,-275,'Water',light,(.006,.019,.042),(.053,.43,.69))
    warm=a.mix(-307,-705,'Brass',light,(.135,.035,.01),(1.19,.47,.12))
    sea=a.mix(9,-279,'In the water',heavy,cold,warm)
    line=a.mix(304,436,'Colour of the cut',inner,page,sea)
    a.set(a.mix(607,565,'Surface or cut',power,normal,line),out)
    a.out.location=(905,498)
    for n in a.g.nodes:n.select=False
    mat=o.active_material.node_tree
    b=Paint('',mat)
    node=lambda label:next(n for n in mat.nodes if n.label==label)
    info=node('The angular field')
    before=node('Light in the ink')
    inlet=before.inputs[1]
    src=inlet.links[0].from_socket
    edition=b.group(a,338,808,info.outputs['Position'],info.outputs['Incoming'],
                    node('Immersion').outputs[0],src)
    b.set(edition.outputs[0],inlet)
    edition.select=False

def asset(s,o):
    """Render the instrument alone in a square preview. Share no external data."""
    from scale import ROOT
    def reveal(value):
        m=o.modifiers[0]
        key=m.node_group.interface.items_tree['Reveal'].identifier
        getattr(m.properties.inputs,key).value=value
        o.update_tag()
    o.asset_mark()
    o.asset_data.description='A recursive 3D volume with moving ink, four voices and a stack of adjustable contour cuts. Drag Reveal to see inside.'
    for tag in ['Fractal','Geometry Nodes','Soundings']:o.asset_data.tags.new(tag)
    o['Drawing']='Move Reveal between zero and one. Change Turn and Slant to cut the same fold in a different direction.'
    original=bpy.context.window.scene
    r=s.render
    save=(r.filepath,r.resolution_x,r.resolution_y,r.use_overwrite,s.camera.data.lens)
    visibility=[(ob,ob.hide_render) for ob in s.objects if ob.type=='GREASEPENCIL']
    path=ROOT/'.work'/'fold-preview.png'
    try:
        bpy.context.window.scene=s
        for ob,hidden in visibility:ob.hide_render=True
        reveal(.586)
        s.frame_set(3511)
        s.camera.data.lens*=r.resolution_x/r.resolution_y
        r.resolution_x=r.resolution_y=480
        r.filepath=str(path)
        r.use_overwrite=True
        bpy.ops.render.render(write_still=True)
        with bpy.context.temp_override(id=o):
            bpy.ops.ed.lib_id_load_custom_preview(filepath=str(path))
        print('Fold preview',o.preview.image_size[:],flush=True)
    finally:
        r.filepath,r.resolution_x,r.resolution_y,r.use_overwrite,s.camera.data.lens=save
        for ob,hidden in visibility:ob.hide_render=hidden
        reveal(.45)
        s.frame_set(2620)
        bpy.context.window.scene=original
