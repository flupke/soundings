"""Inverse images of curves in the 3D field, drawn in Grease Pencil."""
import numpy as np
from scale import *

def arc(p):
    t=np.r_[0.,np.cumsum(norm(np.diff(p,axis=0)))]
    return t/t[-1],t[-1]

def at(u,t,p):
    return np.stack([np.interp(u,t,c) for c in p.T],axis=-1)

class Frond:
    def __init__(self,j,kind,points,rng):
        self.j=j
        self.kind=kind
        self.level=STOPS[j]
        p=points/width(self.level)
        a,self.length=arc(p)
        self.u=np.linspace(0.,1.,258)
        self.p=p=at(self.u,a,p)
        tangent=normalize(np.gradient(p,axis=0))
        side=normalize(np.cross(tangent,[.1,-.13,1.]))
        normal=np.cross(side,tangent)
        self.x=side
        self.y=normal
        self.phi=rng.random()*TAU
        self.speed=rng.uniform(.77,1.67)
        self.press=rng.uniform(.45,1.37)
        self.lo=norm(p).min()
        self.hi=norm(p).max()
        self.handed=rng.choice([-1.,1.])

    def draw(self,f):
        size=2.**(f.z-self.level)
        if self.lo*size>4.7 or size*self.hi<.046:return
        fade=ramp(.046,.18,self.hi*size)*ramp(4.7,1.36,self.lo*size)
        if self.length*size<.022 or fade<.001:return
        t=f.t
        a=self.phi
        rate=self.speed
        def osc(k):
            return round(LAST*rate*k/TAU)*TAU*self.handed*t/LAST
        idx=f.gridround(158,258)
        u=self.u[idx]
        src=self.p[idx]*size
        x=self.x[idx]
        y=self.y[idx]
        uv,dist=f.cam.project(src)
        if not np.any((dist>.08)&(abs(uv[:,0])<.63)&(abs(uv[:,1])<.41)):return
        l=self.length
        s=min(1.,l*.56)*size
        wave=np.sin(u*11.+osc(1.)+a)
        wave2=np.cos(u*22.+osc(1.57)-a)
        tilt=.028*np.cos(u*5.7+osc(.54)+a)
        edges=np.sin(PI*u)**.52
        wobble=((.014*wave+.004*wave2+tilt)[:,None]*x+(.019*np.sin(u*10.-osc(.5))+.011*wave2)[:,None]*y)
        pos=src+wobble*s*edges[:,None]
        # Brush pressure travels along the image of the curve.
        press=.57+.28*wave+.16*wave2
        w=(.00324*s**.82)*edges*self.press
        base=w*(.3+1.6*press)
        depth=ramp(.045,.278,dist)*ramp(3.2,1.03,dist)
        night=f.cam.under
        amp=depth*fade*edges
        for color,mix in [(0,1.-night),(11,night*.122*(1.-.997*f.hush)*(1.-.79*f.bloom))]:
            if mix<.01:continue
            f.ink(pos,base*(1.-.33*night),amp*(.76+.18*wave)*mix,color,10.,0)
            for k in range(5):
                phase=u*14.+a+osc(1.)+.96*k
                offset=.0047*(k-2.)+.0083*np.cos(phase)+.003*wave2
                off2=.011*(k-2.)+.012*np.sin(.79*(u*14.+a+.96*k)+osc(.79))
                p=pos+s*edges[:,None]*(x*offset[:,None]+y*off2[:,None])
                f.ink(p,w*(.164+.08*k)*(.8+press*.4),amp*mix*(.46+.33*wave2),
                      color,10.15+k*.06,1)

def threads():
    out=[]
    for j in range(PAD-13,PAD+PERIOD+19):
        rng=np.random.default_rng(311+((j-PAD)%PERIOD)*519)
        a=AXIS[j,:3]
        b=normalize(np.cross([0.,0.,1.],a))
        c=np.cross(a,b)
        u=np.linspace(0.,1.,432)
        seeds=[]
        phase=rng.uniform(0.,TAU)
        for k in range(2):
            th=u*rng.uniform(3.8,6.45)+phase+k*TAU/3.
            x=np.cos(th)
            y=np.sin(th)
            r=rng.uniform(.45,.83)+.14*np.cos(2.9*u+phase)
            z=rng.uniform(.01,.37)+.19*np.sin(th*.91+phase)
            seed=[(-.57+r*x,r*y,z),(-.38+.81*x,-.23+.82*y,.36*np.cos(th*2.)+.28),
                  (-.71+.30*y,.89*x,.55+.42*y)][k]
            seeds.append(a*seed[0][:,None]+b*seed[1][:,None]+c*seed[2][:,None])
        paths=preimage(np.stack(seeds),j)
        for k,p in enumerate(paths):out.append(Frond(j,k,p,rng))
    return out

background=None
def field(f):
    global background
    if background is None:background=threads()
    for r in background:r.draw(f)
