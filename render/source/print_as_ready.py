"""Print completed camera exposures in order, while the camera is running.

Only complete PNGs enter the visible directory. A missing input times out
instead of letting a broken camera pass propagate through the whole print.
"""
from pathlib import Path
import argparse
import os
import struct
import sys
import time
import zlib
import bpy

ROOT=Path(__file__).resolve().parents[1]
TAKE=ROOT/'.work'/'take'
SIZE=3840,2160
END=4320

def check(p):
    with p.open('rb') as f:
        if f.read(8)!=bytes.fromhex('89504e470d0a1a0a'):
            raise ValueError(f'Incomplete PNG header in {p}')
        head=False
        while True:
            length,kind=struct.unpack('>I4s',f.read(8))
            if length>100000000:raise ValueError(f'Bad chunk in {p}')
            chunk=f.read(length)
            if zlib.crc32(chunk,zlib.crc32(kind))!=struct.unpack('>I',f.read(4))[0]:
                raise ValueError(f'PNG checksum failed in {p}')
            if kind==b'IHDR':
                assert struct.unpack('>II',chunk[:8])==SIZE
                head=True
            if kind==b'IEND':
                assert head and not f.read(1)
                return

def run(first,last,size,out):
    s=bpy.context.scene
    assert bpy.app.background and s.name=='Soundings | 01   The dive'
    assert s.render.engine=='BLENDER_EEVEE' and s.render.compositor_device=='GPU'
    assert s.render.resolution_percentage==100
    assert s.render.image_settings.file_format=='PNG'
    assert (s.render.resolution_x,s.render.resolution_y)==SIZE
    assert 1<=first<=last<=END and size>0
    assert Path(bpy.data.filepath).resolve()==(TAKE/'negative.blend').resolve()
    out.mkdir(exist_ok=True,parents=True)
    stage=out.parent/(out.name+'-pending')
    stage.mkdir(exist_ok=True)
    s.render.filepath=str(stage/'f')
    s.render.use_overwrite=True
    def photo(k):return (TAKE/'field'/f'ink{k:04d}.exr').is_file()
    def final(k):return out/f'f{k:04d}.png'
    current=first
    print('Printing from',current,'to',last,'pid',os.getpid(),flush=True)
    while current<=last:
        if final(current).exists():
            check(final(current))
            current+=1
            continue
        alarm=time.monotonic()+240.
        while not photo(current):
            if time.monotonic()>=alarm:
                raise TimeoutError(f'Waiting for camera exposure {current}')
            time.sleep(.45)
        stop=current
        while stop<min(current+size-1,last) and photo(stop+1) and not final(stop+1).exists():
            stop+=1
        s.frame_start=current
        s.frame_end=stop
        result=bpy.ops.render.render(animation=True)
        if 'FINISHED' not in result:raise RuntimeError(result)
        for k in range(current,stop+1):
            src=stage/f'f{k:04d}.png'
            check(src)
            if final(k).exists():raise FileExistsError(final(k))
            src.rename(final(k))
        print('Finished',stop,'of',last,flush=True)
        current=stop+1
    print('Printed all frames in range',first,last,flush=True)

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--first',type=int,default=1)
    args.add_argument('--last',type=int,default=END)
    args.add_argument('--batch',type=int,default=8)
    args.add_argument('--out',type=Path,default=TAKE/'render')
    opt=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    run(opt.first,opt.last,opt.batch,opt.out.resolve())
