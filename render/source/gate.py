"""Reconstruct linear light in Eevee for the editable scene."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

# Shared with the encoder. Reserve enough headroom for the bokeh highlights.
CURVE='Filmic Log'
GAIN=1.22

def fit(s,path,count):
    import bpy
    import ocean
    ob=next(o for o in s.objects if o.type=='MESH' and o.name.startswith('Ocean'))
    graph=ob.active_material.node_tree
    tex=next(n for n in graph.nodes if n.type=='TEX_IMAGE')
    old=tex.image
    ocean.add_movie(tex,path,count)
    tex.image_user.use_cyclic=True
    tex.image.colorspace_settings.name=CURVE
    tex.image.alpha_mode='NONE'
    tex.label='Optics   |   '+CURVE
    tex.location=(-418,236)
    if old and not old.users:bpy.data.images.remove(old)
    emit=next(n for n in graph.nodes if n.type=='EMISSION')
    emit.location=(-98,236)
    emit.label='Light for the lens'
    emit.inputs['Strength'].default_value=GAIN
    emit.width=182
    next(n for n in graph.nodes if n.type=='OUTPUT_MATERIAL').location=(172,236)
    for n in graph.nodes:n.select=False
    graph.nodes.active=tex
    return tex

def test(path):
    import bpy
    from film import PICTURE, TAKE, PILOT
    s=bpy.data.scenes[PICTURE]
    tex=fit(s,path,len(PILOT))
    print('Camera',tex.image.filepath,tex.image.size[:],tex.image.colorspace_settings.name)
    s.render.use_overwrite=True
    dest=TAKE/path.stem
    for i,k in enumerate(PILOT):
        tex.image_user.frame_start=k-i
        s.frame_set(k)
        s.render.filepath=str(dest/f'f{k:04d}.png')
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    import bpy
    assert bpy.app.background
    test(Path(sys.argv[-1]).resolve())
