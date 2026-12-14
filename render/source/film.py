"""Blender production assembly. Use --pilot for representative full-size stills."""
import sys
import argparse
import time
import os
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
import ocean
import lens
import light
import sea
from scale import *
from drift import Film

TAKE=ROOT/'.work'/'take'
COUNT=FPS*LENGTH
PICTURE='Soundings | 01   The dive'
PILOT=[1,2,3,111,402,666,1175,1484,1806,1968,2074,2144,2261,2620,3138,3338,3511,3728,3950,4156,COUNT-1,COUNT]
KEYS=[
    (0.,'The school'),(3.86,'Break away'),(6.69,'A rising fifth'),
    (8.47,'Answer'),(13.55,'Another signal'),(18.94,'The arch'),
    (22.55,'Through the ink'),(28.8,'Give the colour away'),
    (31.22,'Last breath'),(32.23,'A voice in the dark'),(33.85,'Reflection'),
    (35.10,'Touch'),(36.16,'Eight arms'),(38.64,'A sea of voices'),
    (45.61,'Learn the rising note'),(47.96,'Pass it on'),(49.64,'A smaller life'),
    (54.59,'Return to paper'),(60.13,'Back in the school')]
def camera_plate(s,tex):
    path=TAKE/'field'/'ink0001.exr'
    img=bpy.data.images.load(str(path))
    img.name='Soundings   |   Linear camera originals'
    img.source='SEQUENCE'
    tex.image=img
    tex.image_user.frame_duration=COUNT
    tex.image_user.frame_start=1
    tex.image_user.use_auto_refresh=True
    tex.image_user.use_cyclic=True
    print('Camera',img.filepath,img.colorspace_settings.name,img.size[:],flush=True)

def setup():
    s,o=ocean.new_scene()
    s.name=PICTURE
    s.sync_mode='FRAME_DROP'
    s.use_audio_scrub=False
    s.render.use_sequencer=False
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='8'
    s.render.image_settings.compression=18
    s.render.dither_intensity=.74
    s.render.use_overwrite=False
    s.render.use_file_extension=True
    s.eevee.taa_render_samples=16
    s.eevee.taa_samples=5
    o.name='Signals   |   Grease Pencil'
    o.data.layers[0].name='01   Black currents'
    for title in ['02   Sound waves','03   Tributaries','04   Gold and the bloom','05   Red thread and replies']:
        layer=o.data.layers.new(title,set_active=True)
        layer.use_lights=False
    print('Ink layers',[p.name for p in o.data.layers])
    m=lens.build(o,s.objects['Focus'],.012,.38)
    ocean.gleam=light.build(s,100)
    tex=ocean.background(s)
    camera_plate(s,tex)
    for sec,title in KEYS:s.timeline_markers.new(title,frame=round(clock(sec)*FPS)+1)
    for exponent in range(1,13):
        t=np.linspace(0.,LAST,4097)
        at=np.interp(START+math.log2(10.)*exponent,zoom(t),t)
        if exponent in (3,6,9,12):
            title=['','Thousand','Million','Billion','Trillion'][exponent//3]
            s.timeline_markers.new(title+' times',frame=min(COUNT,round(clock(at)*FPS)+1))
    s['Format']='3840 x 2160 at 60 fps. Duration 72 seconds.'
    s['Scale']='1 to one trillion. Positions are rebased at each exposure.'
    s['Light']='Seven blade lens, 176 degree shutter. Focus follows the active stroke.'
    o['Drawing']='The coordinates, brush pressure, opacity and generation of every fibre are stored on its Grease Pencil drawing.'
    s.render.filepath=str(TAKE/'render'/'f')
    return s,o

SPLIT=2304

def bake(mode):
    test=mode=='--pilot'
    sea.prepare()
    if mode=='--finish':
        s=bpy.data.scenes[PICTURE]
        o=next(o for o in s.objects if o.type=='GREASEPENCIL')
        assert all(len(layer.frames)==SPLIT for layer in o.data.layers)
        graph=s.compositing_node_group
        ocean.gleam=next(n for n in graph.nodes if n.label=='In the ink').outputs[0]
    else:
        s,o=setup()
    start=time.monotonic()
    keys=PILOT if test else range(SPLIT+1 if mode=='--finish' else 1,
                                   SPLIT+1 if mode=='--part' else COUNT+1)
    print('Process',os.getpid(),mode,'first',keys[0],'last',keys[-1],flush=True)
    total=0
    s.frame_set(1)
    for k in keys:
        t=phase((k-1)/FPS)
        f=Film(t,1.).build()
        n=ocean.add_frame(s,o,f,k)
        total+=n
        if test or k%120==0 or k==1:
            print(f'Ink {k}/{COUNT}   {n} points   total {total:,}   {time.monotonic()-start:.1f} seconds',flush=True)
        if test:
            s.frame_set(k)
            s.render.filepath=str(TAKE/'layers'/f'f{k:04d}.png')
            bpy.ops.render.render(write_still=True)
    s.frame_set(2261)
    print('Warnings',[item.message for item in o.modifiers[0].node_warnings],flush=True)
    if not test:
        assert all(len(layer.frames)==keys[-1] for layer in o.data.layers)
        s.render.filepath=str(TAKE/'render'/'f')
    name={'--pilot':'layers.blend','--part':'reel.blend'}.get(mode,'negative.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(TAKE/name),compress=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    assert bpy.app.background and args in [['--pilot'],['--bake'],['--part'],['--finish']]
    bake(args[0])
