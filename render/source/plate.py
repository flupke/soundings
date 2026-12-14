"""Compact the linear 4K camera originals for playback in the editable scene.

The movie in the editable scene holds light in Blender's Filmic Log curve.
The finished film is composited directly from the original half floats.
"""
from pathlib import Path
import argparse
import json
from gate import CURVE,GAIN
import PyOpenColorIO as ocio
import os
import subprocess
import numpy as np
import OpenImageIO as oiio
from exposure import path, PILOT, SIZE, TAKE, COUNT, FPS, ROOT

def lookup(config=None):
    if config is None:
        choices=sorted(Path('/usr/share/blender').glob('*/datafiles/colormanagement/config.ocio'))
        if not choices:raise FileNotFoundError('Pass the Blender colour configuration with --config')
        config=choices[-1]
    print('Color configuration',config,CURVE,GAIN,flush=True)
    colors=ocio.Config.CreateFromFile(str(config))
    processor=colors.getProcessor('scene_linear',CURVE).getDefaultCPUProcessor()
    # The 65536 possible half-float bit patterns fit in a small lookup table.
    with np.errstate(invalid='ignore'):
        x=np.arange(65536,dtype='uint16').view('float16').astype('f')
    x=np.nan_to_num(x,nan=0.,posinf=40.,neginf=0.).clip(0,40.)
    y=np.repeat(x[:,None],3,axis=-1)/GAIN
    processor.applyRGB(y)
    return np.rint(65535.*y[:,0].clip(0.,1.)).astype('<u2')

def read(k,table):
    inp=oiio.ImageInput.open(str(path(k)))
    if not inp:raise OSError(str(path(k)))
    try:
        raw=inp.read_image(oiio.HALF)
        if raw is None:raise OSError(inp.geterror())
        if raw.shape!=(SIZE*9//16,SIZE,3):raise ValueError((k,raw.shape))
        return table[raw.view(np.uint16)]
    finally:
        inp.close()

def build(frames,output,cq=4,gop=15,chroma='444',config=None):
    if output.exists():raise FileExistsError(output)
    table=lookup(config)
    temp=output.with_suffix('.partial.mp4')
    fmt,profile={'420':('p010le','main10'),'444':('yuv444p16le','rext')}[chroma]
    # Round to 10 bits before widening for the encoder. Direct truncation tints the paper green.
    rounded='yuv'+chroma+'p10le'
    command=['ffmpeg','-hide_banner','-v','warning','-n','-f','rawvideo','-pix_fmt','rgb48le',
             '-video_size',f'{SIZE}x{SIZE*9//16}','-framerate',str(FPS),'-i','pipe:0','-an',
             '-vf',f'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format={rounded},format={fmt}',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','unspecified',
             '-c:v','hevc_nvenc','-gpu','0','-profile:v',profile,'-preset','p6','-tune','hq',
             '-rc','constqp','-qp',str(cq),'-g',str(gop),'-bf','2','-tag:v','hvc1',
             '-movflags','+faststart','-metadata','title=Soundings | Camera negative',
             '-metadata','comment=Use the gate shader in Soundings.blend to decode the light.',str(temp)]
    print('Encoding',len(frames),'exposures',output,'pid',os.getpid(),flush=True)
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for i,k in enumerate(frames):
            data=read(k,table)
            encoder.stdin.write(memoryview(data))
            if i%120==0:print(f'Gate {i+1}/{len(frames)} from frame {k}',flush=True)
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError('The hardware video encoder failed')
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
            '-show_streams','-of','json',str(temp)]))['streams'][0]
    assert int(info['nb_frames'])==len(frames) and info['avg_frame_rate']==f'{FPS}/1'
    assert (info['width'],info['height'])==(SIZE,SIZE*9//16)
    assert info['pix_fmt']==rounded,(info['pix_fmt'],rounded)
    temp.rename(output)
    print(output.name,output.stat().st_size,flush=True)

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--pilot',action='store_true')
    args.add_argument('--output',type=Path)
    args.add_argument('--quality',type=int,default=4)
    args.add_argument('--config',type=Path)
    args.add_argument('--chroma',choices=('420','444'),default='444')
    args.add_argument('--gop',type=int,default=15)
    a=args.parse_args()
    build(PILOT if a.pilot else range(1,COUNT+1),
          a.output or (TAKE/'gate.mp4' if a.pilot else ROOT/'Optics.mp4'),
          a.quality,a.gop,a.chroma,a.config)
