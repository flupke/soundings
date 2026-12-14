"""Build the film inside Blender. Run with blender -b --factory-startup -P source/ocean.py."""
import sys
import os
from pathlib import Path
import math
import time
import argparse
import bpy
import numpy as np
from mathutils import Vector, Matrix

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import drift as c
import sea
import lens
import light

def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='Soundings | Ocean'
    s.render.compositor_device='GPU'
    s.view_settings.view_transform='Standard'
    s.frame_start=1
    s.frame_end=c.LENGTH*c.FPS
    s.render.fps=c.FPS
    s.render.resolution_x=3840
    s.render.resolution_y=2160
    s.render.resolution_percentage=100
    s.render.image_settings.compression=15
    s.eevee.taa_render_samples=8
    s.world=bpy.data.worlds.new('Washi')
    bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.94,.881,.761,1)
    data=bpy.data.cameras.new('Dive')
    cam=bpy.data.objects.new('Microscope',data)
    cam.location=(0,0,20)
    data.type='PERSP'
    data.sensor_width=36.
    s.collection.objects.link(cam)
    s.camera=cam
    data.clip_start=.01
    data.clip_end=1000
    gp=bpy.data.grease_pencils.new('River')
    o=bpy.data.objects.new('Signals',gp)
    s.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o
    o.select_set(True)
    palette=[('Soot',(.004,.003,.002)),('Cinnabar',(.82,.024,.004)),('Lacquer',(.34,.003,.001)),('Flame',(1.,.112,.01)),('Paper',(.94,.881,.761)),('Gold',(1.,.42,.065)),('Silver',(.7,.78,.85)),('Midnight',(.002,.003,.006)),('Ash',(.09,.085,.098)),('Amber',(1.,.215,.034)),('Blue ash',(.045,.067,.088)),('Pearl',(.51,.68,.78)),('Brass',(.88,.29,.085)),('Celadon',(.067,.546,.578)),('Ice',(.672,.95,1.))]
    for label,col in palette:
        m=bpy.data.materials.new(label)
        bpy.data.materials.create_gpencil_data(m)
        m.grease_pencil.color=(*col,1)
        gp.materials.append(m)
    layer=gp.layers.new('Ink',set_active=True)
    layer.use_lights=False
    target=bpy.data.objects.new('Focus',None)
    s.collection.objects.link(target)
    target.rotation_mode='QUATERNION'
    target.empty_display_size=.28
    return s,o

def background(s):
    # The field is sampled on the GPU. Its film gate is behind all GP strokes.
    ob=bpy.data.objects.new('Ocean   |   Ray-marched image',bpy.data.meshes.new('Gate'))
    s.collection.objects.link(ob)
    ob.parent=s.camera
    w=100.*c.Camera(0.).fov*.5
    h=w*9./16.
    ob.data.from_pydata([(-w,-h,-100.),(w,-h,-100.),(w,h,-100.),(-w,h,-100.)],[],[(0,1,2,3)])
    uv=ob.data.uv_layers.new()
    for a,b in zip(uv.data,[(0.,0.),(1.,0.),(1.,1.),(0.,1.)]):a.uv=b
    m=bpy.data.materials.new('Soundings   |   Implicit ocean')
    ob.data.materials.append(m)
    m.node_tree.nodes.clear()
    g=m.node_tree
    tex=g.nodes.new('ShaderNodeTexImage')
    tex.extension='EXTEND'
    tex.interpolation='Linear'
    tex.location=(-400,200)
    tex.width=244
    tex.label='RTX 5090   |   Depth and ink'
    emit=g.nodes.new('ShaderNodeEmission')
    emit.location=(-84,200)
    out=g.nodes.new('ShaderNodeOutputMaterial')
    out.location=(164,200)
    g.links.new(tex.outputs['Color'],emit.inputs['Color'])
    g.links.new(emit.outputs[0],out.inputs[0])
    return tex

def expose(f,tex,size,samples,style=7):
    n=size*3840//100
    pixels=sea.frame(f.cam,n,samples,style,300,f.hero,f.light)
    img=bpy.data.images.new('Pressure',n,n*9//16,alpha=True,float_buffer=True)
    pixels[:,:,:3]=np.maximum(0,(pixels[:,:,:3]+.055)/1.055)**2.4
    pixels[:,:,3]=1.
    img.pixels.foreach_set(np.ascontiguousarray(pixels[::-1]).ravel())
    img.update()
    old=tex.image
    tex.image=img
    if old:bpy.data.images.remove(old)

def visible(f):
    """Prune transparent ends and complete strokes outside the camera margin."""
    path,w,a,color,g,order=zip(*sorted(f.paths,key=lambda rec:rec[5]))
    size=np.array(list(map(len,path)),dtype=np.int32)
    stop=np.cumsum(size)
    start=stop-size
    points=np.vstack(path)
    uv,depth=f.cam.project(points)
    x,y=uv.T
    opacity=np.concatenate(a)
    radius=np.concatenate(w)
    edge=radius+.08
    keep=(opacity>.0008)&(radius>.0000008)&(depth>.01)&(abs(x)<.52+edge)&(abs(y)<.30+edge)
    # Keep one sample outside each edge and never split an occluded stroke.
    ix=np.arange(len(points))
    first=np.minimum.reduceat(np.where(keep,ix,len(points)),start)
    last=np.maximum.reduceat(np.where(keep,ix,-1),start)
    live=first<=last
    lo=np.maximum(start,first-2)[live]
    hi=np.minimum(stop,last+3)[live]
    delta=np.zeros(len(points)+1,'i')
    delta[lo]+=1
    delta[hi]-=1
    mask=np.cumsum(delta[:-1])>0
    xyz=points[mask]
    dist,blocked=sea.sight(xyz,f.level,f.cam.eye,280)
    vis=c.ramp(-.004,.003,blocked)*c.ramp(.118,.414,depth[mask])
    a=opacity[mask]*vis
    r=radius[mask]
    return ((hi-lo).tolist(),10*xyz,10*r,a,np.array(color,'i')[live],
            np.array(g,'i')[live],np.array(order)[live])

def write_layer(d,sizes,xyz,radius,opacity,color,g):
    if not sizes:return
    d.add_strokes(sizes)
    d.attributes['position'].data.foreach_set('vector',xyz.astype('f').ravel())
    d.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',radius.astype('f'))
    d.attributes.new('opacity','FLOAT','POINT').data.foreach_set('value',np.clip(opacity,0,1).astype('f'))
    d.attributes.new('material_index','INT','CURVE').data.foreach_set('value',color)
    d.attributes.new('generation','INT','CURVE').data.foreach_set('value',g)
    d.tag_positions_changed()


def add_frame(s,o,f,index):
    if 'gleam' in globals():
        gleam.default_value=float(.019+.55*f.cam.under**2)
        gleam.keyframe_insert(data_path='default_value',frame=index)
    cam=s.camera
    cam.data.lens=36./f.cam.fov
    cam.location=f.cam.eye*10.
    cam.rotation_mode='QUATERNION'
    cam.rotation_quaternion=Matrix(f.cam.rot.T).to_quaternion()
    cam.keyframe_insert(data_path='location',frame=index)
    cam.keyframe_insert(data_path='rotation_quaternion',frame=index)
    target=s.objects['Focus']
    target.rotation_quaternion=cam.rotation_quaternion
    target.location=10*f.hero
    target.keyframe_insert(data_path='location',frame=index)
    target.keyframe_insert(data_path='rotation_quaternion',frame=index)
    if not f.paths:return 0
    sizes,xyz,radius,opacity,color,g,order=visible(f)
    layers=list(o.data.layers)
    cuts=[] if len(layers)==1 else [30.,48.,55.,70.]
    ends=[0,*np.searchsorted(order,cuts),len(sizes)]
    start=0
    for layer,a,b in zip(layers,ends,ends[1:]):
        d=layer.frames.new(index).drawing
        stop=start+sum(sizes[a:b])
        write_layer(d,sizes[a:b],xyz[start:stop],radius[start:stop],opacity[start:stop],
                    color[a:b],g[a:b])
        start=stop
    return len(xyz)

def add_movie(tex,path,n):
    img=bpy.data.images.load(str(path))
    img.name='Soundings   |   Ray-marched camera pass'
    img.source='MOVIE'
    tex.image=img
    tex.image_user.frame_duration=n
    tex.image_user.frame_start=1
    tex.image_user.use_auto_refresh=True

def preview(s,o,tex,out,args):
    import subprocess
    fps=args.draft
    s.render.fps=fps
    s.frame_end=round(args.until*fps)
    s.sync_mode='FRAME_DROP'
    width=args.movie_width
    height=width*9//16
    movie=out/'field.mp4'
    cmd=['ffmpeg','-hide_banner','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24',
         '-s',f'{width}x{height}','-framerate',str(fps),'-i','pipe:0','-an',
         '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
         '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
         '-c:v','h264_nvenc','-gpu','0','-preset','p6','-tune','hq','-g',str(fps),
         '-rc','vbr','-cq','14','-b:v','0','-movflags','+faststart',str(movie)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    names=[(0.,'Approach'),(3.86,'First turn'),(6.69,'A distant call'),
           (8.47,'Answer'),(15.39,'Tributaries'),(20.86,'The arch'),
           (28.8,'Through the needle'),(31.22,'An echo'),(35.1,'The little sea'),
           (36.03,'Eight arms'),(38.64,'A sea of voices'),(43.79,'Another call'),
           (45.61,'Learn the rising note'),(47.96,'Pass it on'),(54.59,'The ink returns'),
           (60.13,'Back into the school')]
    for sec,title in names:
        if c.clock(sec)<args.until:s.timeline_markers.new(title,frame=round(c.clock(sec)*fps)+1)
    for k in range(s.frame_end):
        f=c.Film(c.phase(k/fps),args.quality).build()
        n=add_frame(s,o,f,k+1)
        p=sea.frame(f.cam,width,args.rays,args.style,260,f.hero,f.light)
        proc.stdin.write(np.clip(p[:,:,:3]*255.+.5,0,255).astype('uint8').tobytes())
        if k%36==0:print(f'Exposure {k}/{s.frame_end}, {n} points',flush=True)
    proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError('The hardware encoder failed')
    add_movie(tex,movie,s.frame_end)
    s.frame_set(1+round(6.3*fps))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'watch.blend'),compress=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--times',type=float,nargs='+',default=[.6,2.,4.,6.,8.5,10.5,14.,16.,18.,20.,22.,24.,26.,28.,30.,32.,34.,35.,36.,38.,40.,42.,44.,47.])
    parser.add_argument('--out',default='.work/board')
    parser.add_argument('--size',type=int,default=25)
    parser.add_argument('--quality',type=float,default=1.)
    parser.add_argument('--aperture',type=float,default=.012)
    parser.add_argument('--tilt',type=float,default=.38)
    parser.add_argument('--no-finish',action='store_true')
    parser.add_argument('--samples',type=int,default=6)
    parser.add_argument('--rays',type=int,default=8)
    parser.add_argument('--draft',type=int)
    parser.add_argument('--until',type=float,default=c.LENGTH)
    parser.add_argument('--movie-width',type=int,default=1024)
    parser.add_argument('--style',type=int,default=13)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    sea.prepare()
    s,o=new_scene()
    tex=background(s)
    s.render.resolution_percentage=args.size
    if args.aperture>=0:
        lens.build(o,s.objects['Focus'],args.aperture,args.tilt)
    if not args.no_finish:
        global gleam
        gleam=light.build(s,args.size)
    s.eevee.taa_render_samples=args.samples
    out=Path(args.out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    if args.draft:
        preview(s,o,tex,out,args)
        return
    for k,t in enumerate(args.times):
        st=time.monotonic()
        index=round(c.clock(t)*c.FPS)+1
        f=c.Film(c.phase((index-1)/c.FPS),args.quality).build()
        n=add_frame(s,o,f,index)
        expose(f,tex,args.size,args.rays,args.style)
        print(f'{t:6.2f}s  {len(f.paths)} strokes  {n} points  built in {time.monotonic()-st:.3f}s',flush=True)
        s.frame_set(index)
        s.render.filepath=str(out/f'{k:04}.png')
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':main()
