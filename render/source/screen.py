"""Compile the optional offline viewing page from the same clock as the film."""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
import numpy as np
from scale import START,FPS,LENGTH,zoom,phase,ROOT

CUES=[
    (0.,'In the current, one thread runs red.'),
    (3.86,'It slips out of line.'),
    (6.45,'Gold calls. Two notes rise.'),
    (8.47,'Red answers. Two notes fall.'),
    (12.74,'Again, the call.'),
    (15.39,'This time a curl breaks away.'),
    (18.94,'One black line is wide enough to enter.'),
    (22.55,'Light passes through the ink.'),
    (25.21,'Each smaller branch takes a little of the red.'),
    (28.8,'Barely enough for one reply.'),
    (30.92,''),
    (32.23,'Gold is close.'),
    (33.85,'Red mirrors gold.'),
    (35.10,'They touch.'),
    (37.42,'One curl opens into eight.'),
    (42.68,'The dark is full of voices.'),
    (47.55,'A little gold stays in the red.'),
    (52.19,'Now red sings the rising notes.'),
    (54.96,'Inside its tip, a smaller voice answers.'),
    (57.89,'The smaller one leads.'),
    (62.04,'Its voice opens the ink into paper.'),
    (67.56,'Here, too, a thread runs red.'),
    (70.8,'')
]

def story_vtt():
    def stamp(seconds):
        minutes,millis=divmod(round(seconds*1000),60000)
        return f'00:{minutes:02d}:{millis//1000:02d}.{millis%1000:03d}'
    lines=['WEBVTT','']
    for (start,words),(end,_) in zip(CUES,CUES[1:]+[(LENGTH,'')]):
        if words:
            lines.extend([f'{stamp(start)} --> {stamp(end)}',words,''])
    return '\n'.join(lines)+'\n'

def make(preview=False,cli=None):
    source=(ROOT/'source'/'watch.md').read_text(encoding='utf-8')
    at=np.arange(FPS*LENGTH+1)/FPS
    log=(zoom(phase(at))-START)*np.log10(2.)
    assert abs(log[-1]-12.)<1.e-10 and np.all(np.diff(log)>0.)
    source=source.replace('__Z__',json.dumps(log.round(8).tolist(),separators=(',',':')))
    source=source.replace('__CUES__',json.dumps(CUES,ensure_ascii=False))
    output=ROOT/'Watch.html'
    if preview:
        source=source.replace('Soundings.mp4','take/screen-22-14.mp4').replace('Soundings.png','take/layers/f2620.png')
        output=ROOT/'.work'/'watch-test.html'
    if cli is not None:
        cmd=['node',str(cli)]
    elif shutil.which('am'):
        cmd=['am']
    else:
        cmd=['node',str(Path.home()/'.agents'/'skills'/'answer-me-with-html'/'scripts'/'am.mjs')]
    subprocess.run([*cmd,'render','-','-o',str(output),'--no-open'],input=source,text=True,
                   check=True,env={**os.environ,'AM_NO_UPDATE_CHECK':'1','AM_HOME':str(ROOT/'.work'/'manual')})

    if not preview:
        (ROOT/'Story.vtt').write_text(story_vtt(),encoding='utf-8')

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--preview',action='store_true')
    args.add_argument('--cli',type=Path)
    opt=args.parse_args()
    make(opt.preview,opt.cli)
