"""Inspect the delivered footage for frozen frames, changes and local occlusion."""
import sys
import subprocess as proc
import json
from pathlib import Path
import numpy as np
from scale import *

def inspect(filepath):
    query=['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_frames,duration,sample_rate,channels','-of','json',str(filepath)]
    tracks=json.loads(proc.check_output(query))['streams']
    video=next(t for t in tracks if t.get('width'))
    audio=next(t for t in tracks if t.get('sample_rate'))
    assert abs(float(video['duration'])-LENGTH)<.001 and abs(float(audio['duration'])-LENGTH)<.01
    fps=round(int(video['nb_frames'])/LENGTH)
    print(video['width'],video['height'],fps,audio['sample_rate'],audio['channels'])
    w,h=480,270
    n=int(video['nb_frames'])
    cmd=['ffmpeg','-hide_banner','-v','error','-xerror','-i',str(filepath),'-an','-vf',f'scale={w}:{h}:flags=area','-f','rawvideo','-pix_fmt','rgb24','-']
    pipe=proc.Popen(cmd,stdout=proc.PIPE)
    route=np.load(ROOT/'.work/course.npz')
    t=np.arange(n)/fps
    stages=phase(t)
    z=zoom(stages)
    u=head(stages)
    tip=np.stack([np.interp(u,route['u'],q) for q in route['d'].T],axis=-1)*2.**(z-u)[:,None]
    proj=np.stack([Camera(a).project(p)[0] for a,p in zip(stages,tip)])
    proj=(np.array([w/2,h/2])+proj*np.array([w,-w])).round().astype(int)
    steps=[]
    margins=[]
    colours=[]
    streaks=[]
    last=None
    for i,(x,y) in enumerate(proj):
        frame=np.frombuffer(pipe.stdout.read(w*h*3),np.uint8).reshape((h,w,3)).astype(np.int16)
        if i==0:first=frame;last=frame
        delta=np.mean(abs(frame-last))
        steps.append(delta)
        brightness=frame.mean()
        white=frame[:,:,0]-frame[:,:,2]
        warmth=np.percentile(white[max(0,y-11):y+12,max(0,x-11):x+12],99.2)
        red=(frame[:,:,0]-frame[:,:,1])
        margins.append(warmth)
        colours.append([brightness,float(np.mean(red>64)),float(np.mean(white>94))])
        streaks.append(np.mean(np.max(abs(frame-last),axis=-1)>128))
        last=frame
    assert len(pipe.stdout.read())==0 and pipe.wait()==0
    steps[0]=np.mean(abs(first-last))
    d=np.array(steps)
    x=np.array(colours)
    high=np.array(streaks)
    w=np.array(margins)
    def intervals(label,mask):
        g=np.where(mask)[0]
        if len(g):
            split=np.split(g,np.flatnonzero(np.diff(g)>1)+1)
            print(label,len(g),[(round(float(t[v[0]]),3),round(float(t[v[-1]]),3)) for v in split[:16]])
    def outliers(label,q):
        j=np.argsort(-q)[:9]
        print(label,t[j].round(3),q[j].round(3))
    print('Change at seam',d[0].round(3),'nearby',np.r_[d[-3:],d[1:4]].round(3))
    print('Frame change 0 .. 100 percentile',np.percentile(d,[0,1,5,50,95,99,100]).round(3))
    outliers('Most movement',d)
    outliers('Most hard changes',high)
    outliers('Change in brightness',abs(np.r_[x[0,0]-x[-1,0],np.diff(x[:,0])]))
    outliers('Most sudden motion',d/(.1+np.minimum(np.roll(d,1),np.roll(d,-1))))
    intervals('Frozen',d<.01)
    intervals('Poorly lit',x[:,0]<6.)
    intervals('Low local pigment',w<51.)
    intervals('Little warm ink',x[:,2]<.00019)
    assert np.all(d>.01)
    return np.column_stack((t,stages,z,u,d,w,x,high))

if __name__=='__main__':
    data=inspect(sys.argv[1])
    if len(sys.argv)>2:np.savetxt(sys.argv[2],data,delimiter=',',fmt='%.7f',header='seconds,phase,level,head,motion,tip,light,red,warm,edges')
