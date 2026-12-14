"""Review a saved Blender file in an isolated background process. Nothing is re-saved."""
import sys
import os
from pathlib import Path
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scale import FPS,LENGTH,Camera,phase,zoom,head,START

def change(o,label,value):
    m=o.modifiers[0]
    item=m.node_group.interface.items_tree[label]
    socket=getattr(m.properties.inputs,item.identifier)
    socket.value=value
    o.update_tag()

def evaluated(s,o,k):
    s.frame_set(k)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    assert not [warn.message for m in o.modifiers if m.type=='NODES' for warn in m.node_warnings]
    return e

def rows(s,o,k,geometry=False):
    d=evaluated(s,o,k).data
    count=0
    points=[]
    for layer in d.layers:
        if not layer.current_frame():continue
        dr=layer.current_frame().drawing
        n=len(dr.strokes)
        count+=n
        if n==0:continue
        if geometry:
            values=dr.attributes['position'].data
            p=np.empty(3*len(values),np.float32)
            values.foreach_get('vector',p)
        else:
            values=dr.attributes['radius'].data
            p=np.empty(len(values),np.float32)
            values.foreach_get('value',p)
        points.append(p)
    p=np.concatenate(points)
    assert np.all(np.isfinite(p))
    return count,p

def check_picture(s,o,proof=False):
    assert s.frame_end==FPS*LENGTH and s.render.fps==FPS
    assert (s.render.resolution_x,s.render.resolution_y)==(3840,2160)
    assert s.render.engine=='BLENDER_EEVEE' and s.render.compositor_device=='GPU'
    assert s.sequence_editor.strips[0].duration==s.frame_end
    assert len(o.data.layers)==5 and o.type=='GREASEPENCIL'
    assert all(len(layer.frames)==(22 if proof else s.frame_end) for layer in o.data.layers)
    image=next(img for img in bpy.data.images if img.source=='MOVIE')
    assert tuple(image.size)==(3840,2160)
    assert image.frame_duration==(22 if proof else s.frame_end)
    from gate import CURVE,GAIN
    assert image.colorspace_settings.name==CURVE
    gate=next(ob for ob in s.objects if ob.name.startswith('Ocean'))
    light=next(n for n in gate.active_material.node_tree.nodes if n.type=='EMISSION')
    assert abs(light.inputs['Strength'].default_value-GAIN)<1.e-6
    if not proof:
        assert image.filepath=='//Optics.mp4'
        assert s.sequence_editor.strips[0].sound.filepath=='//Score.wav'
    for k in [1,402,1175,2144,2261,3338,4320]:
        n,r=rows(s,o,k)
        eye=Camera(phase((k-1)/FPS)).eye
        assert np.linalg.norm(np.array(s.camera.location)-10.*eye)<.0001
        print(k,n,'strokes',len(r),'points',flush=True)
    total,normal=rows(s,o,2261)
    change(o,'Aperture',0.)
    sharp,unblurred=rows(s,o,2261)
    change(o,'Aperture',.028)
    change(o,'Tilt',-.9)
    _,spread=rows(s,o,2261)
    delta=float(np.mean(abs(spread-normal)))
    assert sharp==total and delta>0. and np.any(normal!=unblurred)
    change(o,'Generations',1)
    reduced,_=rows(s,o,2261)
    print('Lens radius difference',round(delta,6),'strokes after pruning',reduced,'of',total)
    assert 0<reduced<total
    for name,val in [('Aperture',.012),('Tilt',.38),('Generations',4)]:change(o,name,val)

def check_volume(s,o):
    assert o.asset_data and o.preview and o.preview.image_size[0]>0
    def size(k):return len(evaluated(s,o,k).data.vertices)
    def value(label):
        m=o.modifiers[0]
        key=m.node_group.interface.items_tree[label].identifier
        return getattr(m.properties.inputs,key).value
    if 'Study' in s:
        assert s.frame_current==3511
        assert abs(value('Reveal')-.587)<1.e-5 and value('Slices')==85
        assert size(3511)>3000
        for label,target in [('Reveal',.45),('Slices',84),('Turn',.86),('Slant',.422853926)]:
            change(o,label,target)
    else:
        assert s.frame_current==2620
        assert abs(value('Reveal')-.45)<1.e-5 and value('Slices')==84
    cut=size(2620)
    change(o,'Reveal',0.)
    full=size(2620)
    assert full!=cut
    v=[size(k) for k in [1,1175,2261,3728,4320]]
    assert min(v)>200
    change(o,'Resolution',62)
    a=size(1175)
    change(o,'Curl weight',.35)
    b=size(1175)
    print('Mesh vertices',v,'smaller grid',a,'new curl',b,flush=True)
    assert 0<a<v[1] and b>0 and b!=a
    for name,val in [('Resolution',88),('Curl weight',1.),('Reveal',1.)]:
        change(o,name,val)
    data=evaluated(s,o,2620).data
    points=np.empty(3*len(data.vertices),np.float32)
    data.vertices.foreach_get('co',points)
    ring=points.reshape((-1,4,3)).mean(axis=1)
    ids=np.empty(len(data.vertices),np.int32)
    data.attributes['Slice'].data.foreach_get('value',ids)
    turn,tilt=value('Turn'),value('Slant')
    normal=np.array([np.sin(turn)*np.cos(tilt),np.cos(turn)*np.cos(tilt),np.sin(tilt)])
    error=abs((ring@normal)*value('Slices')/2.26-ids[::4])
    assert np.unique(ids).size>=40 and np.max(error)<.002
    print('Skin, cut, line vertices',full,cut,len(data.vertices),'planes',np.unique(ids).size,'error',float(np.max(error)))
    change(o,'Turn',-.45)
    assert size(2620)!=len(points)//3
    change(o,'Slices',0)
    assert size(2620)==full

def check_brush(s,o):
    assert o.asset_data and o.preview and o.preview.image_size[0]>0
    a,p=rows(s,o,1,True)
    b,q=rows(s,o,241,True)
    diff=float(abs(p-q).max()) if len(p)==len(q) else -1.
    print('Loop',a,b,diff,flush=True)
    assert a==b and 0.<=diff<.0005
    change(o,'Bristles',1)
    counts=[]
    for level in range(1,6):
        change(o,'Generations',level)
        counts.append(rows(s,o,67)[0])
    assert counts==sorted(set(counts))
    change(o,'Arms',11)
    expanded=rows(s,o,67)[0]
    print('Branch counts',counts,'after changing arms',expanded,flush=True)
    assert expanded>counts[-1]

def main(proof):
    assert bpy.app.background
    print('File',bpy.data.filepath)
    paths=set(bpy.utils.blend_paths())
    print('Dependencies',sorted(paths))
    assert all(p.startswith('//') and Path(bpy.path.abspath(p)).is_file() for p in paths)
    times=phase(np.arange(FPS*LENGTH+1)/FPS)
    for z in [zoom(times),head(times)]:
        assert np.min(np.diff(z))>0.
        assert np.isclose(2.**(z[-1]-z[0]),1.e12,rtol=1.e-10)
    for s in bpy.data.scenes:
        bpy.context.window.scene=s
        o=s.view_layers[0].objects.active
        print(s.name,s.frame_current,'active',o.name,flush=True)
        assert s.render.filepath.startswith('//renders/')
        if s.compositing_node_group:
            assert all(n.scene==s for n in s.compositing_node_group.nodes if n.type=='R_LAYERS')
        if '01 ' in s.name:check_picture(s,o,proof)
        elif '02 ' in s.name:check_volume(s,o)
        elif '03 ' in s.name:check_brush(s,o)
        else:raise ValueError(s.name)
    print('Verified',len(bpy.data.scenes),'scenes')

if __name__=='__main__':main('--proof' in sys.argv)
