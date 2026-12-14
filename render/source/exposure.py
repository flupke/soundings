"""Render the film's camera plate on CUDA, with restartable EXR frames."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import shutil
import time
import numpy as np
import OpenImageIO as oiio
from scale import FPS, LENGTH, phase, clock, ROOT
import sea

COUNT=FPS*LENGTH
TAKE=ROOT/'.work'/'take'
SIZE=3840
PILOT=[1,2,3,111,402,666,1175,1484,1806,1968,2074,2144,2261,2620,3138,3338,3511,3728,3950,4156,COUNT-1,COUNT]
oiio.attribute('threads',6)

def path(k):
    return TAKE/'field'/f'ink{k:04d}.exr'

def available(k):
    p=path(k)
    if not p.is_file():return False
    f=oiio.ImageInput.open(str(p))
    if not f:return False
    spec=f.spec()
    ok=(spec.width,spec.height,spec.nchannels)==(SIZE,SIZE*9//16,3)
    f.close()
    return ok

def save(k,data):
    if not np.isfinite(data).all():raise FloatingPointError(f'Invalid sample at {k}')
    # Work in linear light from here through the Blender compositor. Keep
    # values above diffuse white to give the lens energy for its glow.
    rgb=np.ascontiguousarray(data[:,:,:3])
    black=rgb<.04045
    low=rgb[black]/12.92
    rgb+=.055
    rgb*=1./1.055
    np.power(rgb,2.4,out=rgb)
    rgb[black]=low
    tmp=path(k).with_suffix('.part.exr')
    out=oiio.ImageOutput.create(str(tmp))
    spec=oiio.ImageSpec(SIZE,SIZE*9//16,3,oiio.HALF)
    spec.attribute('compression','zip')
    spec.attribute('oiio:ColorSpace','Linear')
    spec.attribute('FramesPerSecond',oiio.TypeDesc('rational'),(FPS,1))
    if not out.open(str(tmp),spec) or not out.write_image(rgb) or not out.close():
        raise OSError(out.geterror())
    tmp.replace(path(k))
    return k,round(path(k).stat().st_size/1e6,2),round(float(rgb.max()),2)

def develop(frames):
    path(1).parent.mkdir(exist_ok=True,parents=True)
    sea.prepare()
    print(f'Process {os.getpid()} | {len(frames)} frames at {SIZE} pixels, {FPS} fps',flush=True)
    start=time.monotonic()
    work=0
    with ThreadPoolExecutor(1) as writer:
        wait=None
        for k in frames:
            if available(k):continue
            if shutil.disk_usage(TAKE).free<36*1024**3:
                raise RuntimeError('Less than 36 GiB available for the film')
            a=time.monotonic()
            sec=(k-1)/FPS
            stage=phase(sec)
            # Eight shutter positions. The spectral contours need the
            # extra angular samples most, especially in the last soundings.
            samples=80
            if 19.33<=stage<=26.18 or 49.44<=stage<=58.55:samples=96
            if 30.87<=stage<=34.73:samples=56
            p=sea.photograph(sec,SIZE,samples,FPS,176.,8)
            wall=time.monotonic()-a
            if wait is not None:
                saved,mb,peak=wait.result()
                if work%30==0 or len(frames)<30 or work==1:
                    print(f'{saved}/{COUNT}   {mb} MB   peak {peak}   {wall:.3f}s   average {(time.monotonic()-start)/(work+1):.3f}s',flush=True)
            wait=writer.submit(save,k,p)
            work+=1
        if wait is not None:print('Last frame, MB and peak',wait.result(),flush=True)
    print(f'Wrote {work} frames in {time.monotonic()-start:.1f} seconds',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--pilot',action='store_true')
    parser.add_argument('--first',type=int,default=1)
    parser.add_argument('--last',type=int,default=COUNT)
    opts=parser.parse_args()
    assert 1<=opts.first<=opts.last<=COUNT
    develop(PILOT if opts.pilot else range(opts.first,opts.last+1))
