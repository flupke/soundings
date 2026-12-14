"""Light diffusion, a seven-blade aperture, and paper grain."""
import bpy

def build(s,size):
    g=bpy.data.node_groups.new('Soundings   |   Paper and light','CompositorNodeTree')
    s.compositing_node_group=g
    g.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    def node(t,name,x,y,**attrs):
        a=g.nodes.new(t)
        for k,v in attrs.items():setattr(a,k,v)
        a.location=(x,y)
        a.width=193
        a.label=name
        a.select=False
        return a
    def join(v,pin):
        if isinstance(v,bpy.types.NodeSocket):g.links.new(v,pin)
        else:pin.default_value=v
    def mix(x,y,name,mode,a,b,fac):
        n=node('ShaderNodeMix',name,x,y,data_type='RGBA',blend_type=mode)
        join(a,n.inputs[6])
        join(b,n.inputs[7])
        join(fac,n.inputs[0])
        return n.outputs[2]
    rl=node('CompositorNodeRLayers','Grease Pencil',-1120,285)
    rl.scene=s
    photon=rl.outputs['Image']
    g1=node('CompositorNodeGlare','Ink light',-824,380)
    join(photon,g1.inputs[0])
    for key,value in [('Type','Bloom'),('Size',.60),('Strength',.86),('Threshold',.34),('Smoothness',.19)]:
        join(value,g1.inputs[key])
    aperture=node('CompositorNodeBokehImage','Iris',-806,-225)
    for k,v in [('Flaps',7),('Roundness',.32),('Color Shift',.021),('Catadioptric Size',.15)]:
        join(v,aperture.inputs[k])
    blur=node('CompositorNodeBokehBlur','Specular ghosts',-527,3)
    join(g1.outputs['Highlights'],blur.inputs['Image'])
    join(aperture.outputs[0],blur.inputs['Bokeh'])
    join(max(2,round(size*.21)),blur.inputs['Size'])
    lights=mix(-225,355,'Lens diffusion','ADD',g1.outputs['Glare'],blur.outputs[0],.65)
    amount=node('ShaderNodeValue','In the ink',-205,552)
    amount.outputs[0].default_value=0.
    comp=mix(121,403,'Inside the line','ADD',photon,lights,amount.outputs[0])
    coord=node('CompositorNodeImageCoordinates','Paper coordinates',-456,-351)
    join(photon,coord.inputs[0])
    grain=node('ShaderNodeTexNoise','Fibre',-182,-290,noise_dimensions='2D')
    join(coord.outputs['Uniform'],grain.inputs['Vector'])
    join(1240.,grain.inputs['Scale'])
    join(1.7,grain.inputs['Detail'])
    noise=node('ShaderNodeMath','Tooth',124,-249,operation='MULTIPLY_ADD')
    join(grain.outputs[0],noise.inputs[0])
    join(.19,noise.inputs[1]);join(.905,noise.inputs[2])
    paper=mix(478,363,'Paper grain','MULTIPLY',comp,noise.outputs[0],.93)
    out=node('NodeGroupOutput','',767,360)
    join(paper,out.inputs[0])
    return amount.outputs[0]
