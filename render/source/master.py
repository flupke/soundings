"""Join the finished Blender frames and score, preserving the film clock."""
import argparse
import json
from pathlib import Path
import subprocess
from scale import clock, FPS, LENGTH, ROOT
TAKE=ROOT/'.work'/'take'
COUNT=FPS*LENGTH

def chapters():
    cues=[(0.,'The current'),(6.69,'A call from below'),(18.94,'Through the ink'),
          (28.8,'The last of the red'),(35.1,'Touch'),(38.64,'A sea of voices'),
          (45.61,'The next call'),(54.59,'Return to paper')]
    marks=[round(clock(t)*FPS) for t,_ in cues]+[COUNT]
    lines=[';FFMETADATA1','title=Soundings','comment=A journey through twelve orders of magnitude.']
    for i,(_,name) in enumerate(cues):
        lines.extend(['[CHAPTER]',f'TIMEBASE=1/{FPS}',f'START={marks[i]}',
                      f'END={marks[i+1]}',f'title={name}'])
    p=TAKE/'chapters.txt'
    p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return p

def encode(pilot=False,count=COUNT,qp=14,destination=None):
    if pilot:
        paths=sorted((TAKE/'layers').glob('f????.png'))
        count=len(paths)
        assert count>0
        src=['-pattern_type','glob','-i',str(TAKE/'layers'/'f????.png')]
    else:
        paths=[TAKE/'render'/f'f{k:04d}.png' for k in range(1,count+1)]
        src=['-start_number','1','-i',str(TAKE/'render'/'f%04d.png')]
    for file in paths:
        if not file.exists() or file.stat().st_size<10000:raise FileNotFoundError(file)
    complete=count==COUNT and not pilot
    output=destination or (ROOT/'Soundings.mp4' if complete else TAKE/f'screen-{count}-{qp}.mp4')
    if output.exists():raise FileExistsError(output)
    partial=output.with_suffix('.partial.mp4')
    args=['ffmpeg','-hide_banner','-v','warning','-xerror','-n','-framerate',str(FPS),
          *src,'-i',str(ROOT/'Score.wav')]
    if complete:
        args+=['-f','ffmetadata','-i',str(chapters()),'-map_metadata','2','-map_chapters','2']
    args+=['-map','0:v:0','-map','1:a:0','-t',str(count/FPS),
           '-vf','scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p',
           '-colorspace','bt709','-color_trc','iec61966-2-1','-color_primaries','bt709',
           '-c:v','h264_nvenc','-gpu','0','-preset','p7','-tune','hq','-profile:v','high',
           '-rc','constqp','-qp',str(qp),'-g',str(FPS),'-bf','3','-b_ref_mode','middle',
           '-c:a','aac','-b:a','512k','-aac_coder','fast','-aac_pns','0',
           '-cutoff','20000','-ar','48000',
           '-metadata:s:v:0','handler_name=Soundings','-metadata:s:a:0','handler_name=Score',
           '-movflags','+faststart',str(partial)]
    print('Encoding',count,'frames to',output,flush=True)
    subprocess.run(args,check=True)
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
                                             '-show_chapters','-of','json',str(partial)]))
    video,sound=info['streams'][:2]
    print('Picture',video['nb_frames'],video['avg_frame_rate'],video['duration'],video['bit_rate'])
    print('Sound',sound['sample_rate'],sound['channels'],sound['duration'])
    print('Size',partial.stat().st_size)
    assert (int(video['nb_frames']),video['avg_frame_rate'])==(count,f'{FPS}/1')
    assert abs(float(video['duration'])-count/FPS)<.001
    assert (video['width'],video['height'])==(3840,2160)
    assert abs(float(sound['duration'])-count/FPS)<.001
    if complete:assert len(info['chapters'])==8
    partial.rename(output)

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--pilot',action='store_true')
    args.add_argument('--frames',type=int,default=COUNT)
    args.add_argument('--qp',type=int,default=14)
    args.add_argument('--out',type=Path)
    opt=args.parse_args()
    assert 1<=opt.frames<=COUNT
    encode(opt.pilot,opt.frames,opt.qp,opt.out)
