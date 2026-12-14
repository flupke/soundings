"""An editable, tilted plane of focus for 3D Grease Pencil drawings."""
import bpy
import math

class Graph:
    def __init__(self,name):
        self.g=bpy.data.node_groups.new(name,'GeometryNodeTree')
        self.ins=self.node('NodeGroupInput','',-900,200)
        self.out=self.node('NodeGroupOutput','',900,200)

    def port(self,label,typ='Float',output=False,default=None,bounds=None,desc=''):
        s=self.g.interface.new_socket(name=label,in_out='OUTPUT' if output else 'INPUT',socket_type='NodeSocket'+typ)
        if bounds is not None:s.min_value,s.max_value=bounds
        if default is not None:s.default_value=default
        s.description=desc
        if output:return self.out.inputs[label]
        return self.ins.outputs[label]

    def node(self,key,label,x,y,**attrs):
        n=self.g.nodes.new(key)
        for k,v in attrs.items():setattr(n,k,v)
        n.label=label
        n.location=(x,y)
        n.width=184
        return n

    def wire(self,n,*args):
        for i,v in enumerate(args):
            if v is not None:self.set(v,n.inputs[i])
        return n.outputs[0]

    def set(self,v,socket):
        if isinstance(v,bpy.types.NodeSocket):self.g.links.new(v,socket)
        else:socket.default_value=v

    def math(self,x,y,label,op,*args,clamp=False):
        return self.wire(self.node("ShaderNodeMath",label,x,y,operation=op,use_clamp=clamp),*args)

    def attr(self,x,y,name,typ='FLOAT'):
        return self.wire(self.node('GeometryNodeInputNamedAttribute',name,x,y,data_type=typ),name)

    def group(self,other,x,y,*args):
        n=self.node("GeometryNodeGroup","",x,y,node_tree=other.g)
        self.wire(n,*args)
        n.width=224
        return n.outputs

def focus_group():
    a=Graph('01   Plane of focus')
    track=a.port('Target','Object')
    tilt=a.port('Tilt')
    offset=a.port('Focus pull')
    out=a.port('Distance',output=True)
    obj=a.node("GeometryNodeObjectInfo","Follow the tip",-640,280)
    a.set(track,obj.inputs[0])
    inv=a.wire(a.node('FunctionNodeInvertMatrix','Local coordinates',-420,240),obj.outputs['Transform'])
    pos=a.node('GeometryNodeInputPosition','',-420,390)
    q=a.wire(a.node('FunctionNodeTransformPoint','Point in focal frame',-200,310),pos.outputs[0],inv)
    split=a.node('ShaderNodeSeparateXYZ','Lens axes',20,310)
    a.wire(split,q)
    inverse=a.math(12,14,'Slope in camera space','MULTIPLY',tilt,-1.)
    z=a.math(240,260,'Tilt across image height','MULTIPLY_ADD',split.outputs['Y'],inverse,split.outputs['Z'])
    shifted=a.math(455,260,'Adjust focus','SUBTRACT',z,offset)
    depth=a.math(672,260,'Either side','ABSOLUTE',shifted)
    a.out.location=(1395,210)
    pigment=a.node('GeometryNodeInputMaterialIndex','Pigment',196,-115)
    dark=a.math(436,-115,'Background ink','LESS_THAN',pigment.outputs[0],.5)
    protect=a.math(667,-48,'Protect vermilion','MULTIPLY_ADD',dark,.87,.13)
    mote=a.math(438,-342,'Suspended ink','GREATER_THAN',pigment.outputs[0],9.5)
    limit=a.math(902,-61,'Open the lens','MULTIPLY_ADD',mote,1.35,protect)
    a.set(a.math(1143,223,'Ink response','MULTIPLY',depth,limit),out)
    return a

def blur_group():
    a=Graph('02   Ink spread')
    d=a.port('Distance')
    ap=a.port('Aperture')
    weight=a.port('Weight')
    size=a.port('Radius',output=True)
    density=a.port('Opacity',output=True)
    feather=a.port('Softness',output=True)
    a.ins.location=(-1080,180)
    a.out.location=(1130,240)
    radius=a.node('GeometryNodeInputRadius','Brush',-835,460).outputs[0]
    width=a.math(-600,425,'Brush width','MULTIPLY',radius,weight)
    offset=a.math(-835,90,'Depth of field','SUBTRACT',d,.21)
    gap=a.math(-600,90,'In focus','MAXIMUM',offset,0)
    blur=a.math(-365,115,'Lens spread','MULTIPLY',gap,ap)
    sq=a.math(-365,425,'Width squared','MULTIPLY',width,width)
    q=a.math(-128,425,'Combine widths','MULTIPLY_ADD',blur,blur,sq)
    circle=a.math(106,425,'Circle of confusion','SQRT',q)
    ratio=a.math(340,300,'Conserve ink','DIVIDE',width,circle)
    atten=a.math(576,295,'Density rolloff','POWER',ratio,.63)
    soft=a.math(576,28,'Edge falloff','SUBTRACT',1.,ratio)
    a.set(circle,size)
    a.set(a.math(802,285,'Original opacity','MULTIPLY',atten,a.attr(554,-180,'opacity'),clamp=True),density)
    a.set(a.math(802,32,'Soft edges','MULTIPLY',soft,.60),feather)
    return a

def build(o,target,aperture=.014,tilt=.42):
    a=Graph('Soundings   |   Focus and ink')
    geo=a.port('Geometry','Geometry')
    track=a.port('Target','Object',default=target,desc='Animated camera-aligned plane through the explorer')
    aperture=a.port('Aperture',default=aperture,bounds=(0,.08),desc='Zero keeps every ink filament sharp')
    angle=a.port('Tilt',default=tilt,bounds=(-2.,2.),desc='Focal plane slope relative to the camera')
    pull=a.port('Focus pull',default=0.,bounds=(-6.,6.),desc='Focus closer with a positive value')
    weight=a.port('Brush width',default=1.,bounds=(.1,3.))
    levels=a.port('Generations','Int',default=4,bounds=(0,4))
    result=a.port('Geometry','Geometry',output=True)
    a.ins.location=(-1220,340)
    a.out.location=(1060,340)
    excess=a.math(-664,115,'Prune later branches','GREATER_THAN',a.attr(-935,110,'generation','INT'),levels)
    base=a.wire(a.node('GeometryNodeDeleteGeometry','Recursion limit',-401,340,domain='CURVE'),geo,excess)
    d=a.group(focus_group(),-695,-150,track,angle,pull)[0]
    b=a.group(blur_group(),-400,-120,d,aperture,weight)
    change=a.wire(a.node('GeometryNodeStoreNamedAttribute','Ink density',-60,340,data_type='FLOAT',domain='POINT'),base,None,'opacity',b['Opacity'])
    rim=a.wire(a.node('GeometryNodeSetGreasePencilSoftness','Edge diffusion',235,340),change,None,b['Softness'])
    stroke=a.wire(a.node('GeometryNodeSetCurveRadius','Lens footprint',544,340),rim,None,b['Radius'])
    a.set(stroke,result)
    for group in [a.g]+[n.node_tree for n in a.g.nodes if n.type=='GROUP']:
        for n in group.nodes:n.select=False
    m=o.modifiers.new('Lens','NODES')
    m.node_group=a.g
    return m
