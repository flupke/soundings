"""Organise the editable diagrams after the animation has been baked."""
from collections import defaultdict

WATER=(.067,.169,.219)
BLUE=(.066,.13,.245)
INK=(.11,.135,.153)
AMBER=(.248,.144,.063)
SCARLET=(.244,.079,.053)

class Board:
    """Place local copies of modifier sockets beside the operations they drive."""
    def __init__(self,g):
        self.g=g
        self.nodes={}
        self.source=next((n for n in g.nodes if n.type=='GROUP_INPUT'),None)
        self.plugs=defaultdict(list)
        for node in g.nodes:
            if node.type=='GROUP':
                key=node.node_tree.name.split('|')[-1].strip()
            elif node.label:
                key=node.label
            else:
                key=node.bl_idname
            self.nodes[key]=node
        for link in g.links:
            if link.from_node==self.source:
                self.plugs[link.from_socket.name].append((link.to_node,link.to_socket))

    def put(self,**kwargs):
        for key,(x,y) in kwargs.items():
            self.nodes[key].location=(x,y)

    def inputs(self,name,x,y,ports,targets=None):
        local=self.g.nodes.new('NodeGroupInput')
        local.width=177
        local.location=x,y
        local.label=name
        self.nodes[name]=local
        for port in ports:
            destinations=[(n,p) for n,p in self.plugs[port] if targets is None or
                          any(n==self.nodes[t] for t in targets)]
            assert destinations,(self.g.name,name,port)
            for _,pin in destinations:self.g.links.new(local.outputs[port],pin)
        return local

    def frame(self,caption,color,*members,shift=0):
        frame=self.g.nodes.new('NodeFrame')
        frame.use_custom_color=True
        frame.color=color
        frame.label_size=34
        frame.label=caption
        frame.shrink=True
        frame.location=(0,0)
        for key in members:
            node=self.nodes[key] if isinstance(key,str) else key
            assert node.parent is None
            node.parent=frame
        frame.location.x+=shift
        return frame

    def via(self,source,x,y,*destinations,socket=0):
        origin=self.nodes[source].outputs[socket]
        dest=[l.to_socket for l in origin.links if any(l.to_node==self.nodes[d] for d in destinations)]
        assert len(dest)==len(destinations)
        turn=self.g.nodes.new('NodeReroute')
        turn.location=(x,y)
        self.g.links.new(origin,turn.inputs[0])
        for pin in dest:self.g.links.new(turn.outputs[0],pin)
        return turn

    def trim(self):
        for n in list(self.g.nodes):
            if n.type!='GROUP_INPUT':continue
            if not any(p.is_linked for p in n.outputs):
                self.g.nodes.remove(n)
                continue
            for p in n.outputs:
                if not p.is_linked:p.hide=True

def focus(a):
    a.put(**{'NodeGroupInput':(-1420,503),'generation':(-1420,284),
             'Prune later branches':(-1156,264),'Recursion limit':(-887,507),
             '01   Plane of focus':(-505,73),'02   Ink spread':(-185,75),
             'Ink density':(199,501),'Edge diffusion':(476,499),
             'Lens footprint':(747,499),'NodeGroupOutput':(1030,503)})
    a.inputs('Depth',-1420,42,['Generations'])
    a.inputs('Follow the tip',-793,78,['Target','Tilt','Focus pull'])
    a.inputs('Lens controls',-502,-173,['Aperture','Brush width'])
    a.frame('01    Keep the chosen generations',INK,'NodeGroupInput','generation',
            'Prune later branches','Recursion limit','Depth',shift=-305)
    a.frame('02    Tilt the plane of focus',WATER,'01   Plane of focus',
            '02   Ink spread','Follow the tip','Lens controls')
    a.frame('03    Spread the ink',AMBER,'Ink density','Edge diffusion','Lens footprint')

def plane(a):
    a.put(**{'NodeGroupInput':(-1304,520),'Follow the tip':(-1033,539),
             'Local coordinates':(-772,440),'GeometryNodeInputPosition':(-775,586),
             'Point in focal frame':(-507,559),'Lens axes':(-251,534),
             'Slope in camera space':(-251,251),'Tilt across image height':(59,531),
             'Adjust focus':(343,531),'Either side':(613,531),
             'Pigment':(-272,-168),'Background ink':(10,-153),'Suspended ink':(10,-391),
             'Protect vermilion':(292,-153),'Open the lens':(608,-166),
             'Ink response':(960,512),'NodeGroupOutput':(1228,508)})
    a.inputs('Slope',-507,208,['Tilt'])
    a.inputs('Pull',62,202,['Focus pull'])
    a.frame('01    Measure from the moving nib',BLUE,'NodeGroupInput','Follow the tip',
            'Local coordinates','GeometryNodeInputPosition','Point in focal frame',shift=-412)
    a.frame('02    Tilt and shift',WATER,'Lens axes','Slope in camera space','Slope',
            'Tilt across image height','Adjust focus','Pull','Either side')
    a.frame('03    Keep the leading red sharp',SCARLET,'Pigment','Background ink',
            'Suspended ink','Protect vermilion','Open the lens')

def glass(a):
    a.put(**{'NodeGroupInput':(-2060,442),'Camera reference':(-1775,475),
             'Skip linear folds':(-1775,180),'Shift the window':(-1510,181),
             'First iteration':(-1247,180),'Recursive field':(-514,467),
             'Build the volume':(-143,451),'Isosurface':(146,446),
             'Smooth the surface':(427,443),'Bind lines to the surface':(1055,437),
             'Engraving':(1363,438),'NodeGroupOutput':(1635,436)})
    a.inputs('Window',-1775,-57,['Fold offset'])
    a.inputs('Pole sequence',-818,696,['Geometry'])
    a.inputs('Fold controls',-820,121,['Iterations','Curl weight','Stroke width'])
    a.inputs('Grid',-412,-73,['Resolution'])
    section='Trace the sections' in a.nodes
    shift=1002 if section else 0
    a.inputs('Line spacing',797+shift,154,['Magnification'],['Bind lines to the surface'])
    a.frame('01    Find the first visible fold',INK,'NodeGroupInput','Camera reference',
            'Skip linear folds','Shift the window','First iteration','Window',shift=-358)
    a.frame('02    Iterate the field',WATER,'Pole sequence','Fold controls','Recursive field',shift=-358)
    a.frame('03    Extract a surface',BLUE,'Grid','Build the volume','Isosurface','Smooth the surface')
    if section:
        a.frame('04    Cut into the folds',WATER,'Slices','Use slices','Trace the sections','Skin or contours')
        for label in ('Bind lines to the surface','Engraving','NodeGroupOutput'):
            a.nodes[label].location.x+=shift
    a.frame(('05' if section else '04')+'    Etch the material',AMBER,
            'Line spacing','Bind lines to the surface','Engraving')

def folds(a):
    a.put(**{'NodeGroupInput':(-1720,604),'Sample the volume':(-1139,831),'Expansion':(-1715,332),
             'Previous expansion':(-1463,616),'Relative scale':(-1144,616),
             'Power of two':(-865,617),'Scale to the field':(-589,642),
             'GeometryNodeRepeatInput':(-217,655),'Next level':(83,302),
             'Fold parameters':(388,300),'Square about a moving axis':(736,658),
             'Turbulence':(719,216),'Roll the filaments':(1006,657),
             'Radius squared':(721,-323),'Outside the set':(1006,-328),
             'Keep escaped samples':(1394,657),'Distance estimate':(1390,154),
             'Accumulate':(1706,134),'GeometryNodeRepeatOutput':(2018,655),
             'Fine ink':(2362,656),'NodeGroupOutput':(2712,650)})
    a.inputs('Scale',-1452,240,['Magnification'])
    a.inputs('Depth',-514,1019,['Iterations'])
    a.inputs('First fold',-189,134,['Start level'],['Next level'])
    a.inputs('Read the axis',76,59,['Sequence'],['Fold parameters'])
    a.inputs('Twist',407,-56,['Curl weight'])
    a.inputs('Contour',2092,386,['Stroke width'])
    a.frame('01    Scale a point into the field',INK,'NodeGroupInput','Sample the volume',
            'Expansion','Scale','Previous expansion','Relative scale','Power of two','Scale to the field')
    a.frame('02    Square and twist',WATER,'Square about a moving axis','Roll the filaments')
    a.frame('03    Has it escaped?',SCARLET,'Radius squared','Outside the set')
    a.frame('04    Track the derivative',BLUE,'Distance estimate','Accumulate')
    a.frame('05    Draw the boundary',AMBER,'Fine ink','Contour')

def instrument(a):
    a.put(**{'NodeGroupInput':(-2660,-22),'Timeline':(-2396,292),
             'Cycles per second':(-2396,19),'Time':(-2121,297),'Radians':(-1858,294),
             'The two spirals':(-1451,1003),'A ring of strokes':(-1115,1000),
             'GeometryNodeRepeatInput':(-469,1196),'Faster as it shrinks':(-128,592),
             'Finer as it shrinks':(-128,288),'Brush pressure':(151,290),
             'Next depth':(-123,1116),'Child length':(156,1045),
             'Branch at the wavefront':(737,1256),'Call and response':(732,534),
             'Keep the parent':(1047,547),'GeometryNodeRepeatOutput':(1394,1200),
             'Split the bristles':(2120,1045),'Grease Pencil':(2440,1043),
             'Depth order':(2717,1040),'Pigment':(2999,1038),
             'Ink in suspension':(2988,591),'Paint each filament':(3315,1042),
             'NodeGroupOutput':(4060,1040)})
    a.inputs('Shape',-1725,855,['Bend','Curl'],['The two spirals'])
    a.inputs('Order',-1425,661,['Arms'])
    a.inputs('Recursion',-769,1445,['Generations'])
    a.inputs('Proportion',-131,927,['Child scale'])
    a.inputs('Angle',435,1008,['Bend'],['Branch at the wavefront'])
    a.inputs('Pressure',-125,28,['Brush width'])
    a.inputs('Fibres',1827,776,['Bristles','Spread'])
    a.inputs('Dyes',2720,576,['Root ink','Branches','Glint'])
    # Keep the long link to the accumulating drawing above the caption.
    a.via('GeometryNodeRepeatInput',700,740,'Call and response',socket='Current')
    # Carry the common angle under the repeat zone to the brush.
    turn=a.via('Radians',-1518,-304,'Split the bristles','Branch at the wavefront')
    a.nodes['Clock']=turn
    a.via('Clock',1796,-304,'Split the bristles')
    a.via('Clock',459,-304,'Branch at the wavefront')
    lift=a.via('Time',-1715,-426,'Call and response')
    a.nodes['Phase']=lift
    a.via('Phase',590,-427,'Call and response')
    a.frame('01    Set the pulse',INK,'NodeGroupInput','Timeline','Cycles per second','Time','Radians')
    a.frame('02    Start with one curl',WATER,'Shape','Order','The two spirals','A ring of strokes')
    a.frame('03    Grow three children',BLUE,'Proportion','Next depth','Child length',
            'Angle','Branch at the wavefront')
    a.frame('04    Answer',SCARLET,'Faster as it shrinks','Finer as it shrinks',
            'Brush pressure','Pressure','Call and response','Keep the parent')
    a.frame('05    Split the bristles',WATER,'Fibres','Split the bristles','Grease Pencil','Depth order')
    a.frame('06    Pass on the colour',AMBER,'Dyes','Ink in suspension','Pigment','Paint each filament',shift=433)

def bloom(a):
    a.put(**{'Grease Pencil':(-1618,721),'Ink light':(-1136,364),'Lens diffusion':(-542,347),
             'Iris':(-1122,-124),'Specular ghosts':(-845,-23),'In the ink':(-553,903),
             'Inside the line':(-138,720),'Paper coordinates':(-137,-160),
             'Fibre':(158,-112),'Tooth':(440,-115),'Paper grain':(845,717),
             'NodeGroupOutput':(1140,719)})
    a.via('Grease Pencil',-1329,-369,'Paper coordinates')
    a.frame('01    Catch the highlights',BLUE,'Ink light','Iris','Specular ghosts','Lens diffusion')
    a.frame('02    Give the paper a grain',AMBER,'Paper coordinates','Fibre','Tooth')

def voices(a):
    rows=list(a.g.nodes)
    a.put(**{'NodeGroupInput':(-990,377),'One stream':(874,538),'NodeGroupOutput':(1150,551)})
    for n,start in enumerate([3,8]):
        pulse=rows[start+3]
        title='First voice' if n==0 else 'Half a cycle later'
        a.nodes[title]=pulse
        if n==1:
            for node in rows[start:start+5]:node.location.y-=202
        controls=a.inputs('Stroke' if n==0 else 'Echo',-195,pulse.location.y-224,
                          ['Current','Pulse duration','Brush width','Depth'],[title])
        a.frame(('01    ' if n==0 else '02    ')+title,AMBER if n==0 else WATER,
                *rows[start:start+5],controls)

def limbs(a):
    a.inputs('Spacing',-317,-285,['Bend'])
    a.inputs('Clock',-547,-543,['Phase'])
    a.inputs('Each child',674,-502,['Scale'])
    a.inputs('Shape',894,486,['Nib'])
    a.put(**{'Left or right':(-302,-69),'Spread':(-46,-93),
             'Inherit the tangent':(-256,136),'Turn the brush':(227,124),
             'Next generation':(1219,618),'Independent branches':(1500,611),
             'NodeGroupOutput':(1792,605),'Phase':(-291,-479),'Flex':(-34,-476),
             'Slope':(222,-470),'Narrow near the end':(658,-263),'Scale down':(918,-280)})
    a.frame('01    Inherit the arrival time',BLUE,'Along the parent','Time at the junction',
            next(n for n in a.g.nodes if n.label=='Arrival' and n.bl_idname=='GeometryNodeInputNamedAttribute'))
    a.frame('02    Flex out of plane',WATER,'Clock','Phase','Flex','Slope')
    a.frame('03    Shorten the tips',AMBER,'Narrow near the end','Each child','Scale down')

def pulse(a):
    a.inputs('Clock',-6,-109,['Time'],['Phase'])
    a.inputs('Pressure',988,-301,['Brush width'])
    a.inputs('Depth',1964,358,['Depth'])
    a.put(**{'spark':(991,-81),'Hot nib':(1259,-96),'Generation':(2259,648),
             'NodeGroupOutput':(2533,651),'Time since birth':(-995,306),
             'Arrival':(-1271,279),'Live branches':(36,681)})
    a.frame('01    Wait for the junction',BLUE,'Arrival','Time since birth',
            'Leave the root','Front','Rear','Live fraction','Invisible')
    a.frame('02    Expose the moving section',WATER,'Live branches','The moving junction','Draw forward')
    a.frame('03    Send light to the tip',AMBER,'spark','Hot nib','Pressure','Width','Ink','Travelling pulse')

def arrange(g):
    if any(n.type=='FRAME' for n in g.nodes):return
    methods={'Soundings   |   Focus and ink':focus,'01   Plane of focus':plane,
             'Soundings   |   3D microscope':glass,'Soundings   |   Recursive field':folds,
             'Soundings   |   Living ink':instrument,'Soundings   |   Paper and light':bloom,
             'Soundings   |   Starlight':bloom,'Flow   |   Call and response':voices,
             'Birth   |   Branch at the wavefront':limbs,'Pulse   |   From root to tip':pulse}
    if g.name=='Light   |   Carbon and silver':
        Board(g).put(**{'Dense at depth':(1212,-353)})
    if g.name in methods:
        board=Board(g)
        methods[g.name](board)
        board.trim()
