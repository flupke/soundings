"""A moving front splits at real points on the parent, four generations deep."""
import numpy as np
from scale import *
from drift import head, course, interpolate

def lookup(t,x):
    i=np.clip(int(t*(len(x)-1)),0,len(x)-2)
    a=t*(len(x)-1)-i
    return (1.-a)*x[i]+a*x[i+1]

class Branch:
    def __init__(self,key,g=1):
        self.g=g
        rng=np.random.default_rng(key)
        self.theta=rng.uniform(5.3,9.6)
        self.decay=rng.uniform(.193,.345)
        self.phi=rng.random()*TAU
        self.roll=rng.uniform(-.72,.72)
        self.split=[]
        if g<4:
            for j,h in enumerate(([.27,.48,.72] if g==1 else ([.33,.62] if g==2 else [.45]))):
                self.split.append((h+rng.uniform(-.047,.047),rng.uniform(.26,.51),
                                   -1. if j%2==0 else 1.,Branch(key*4+j+1,g+1)))

    def grow(self,f,origin,tangent,wing,r,age,span,cap,event=0):
        g=self.g
        if age<0 or abs(r)<.0025 or cap<.002:return
        t=f.t
        if event==2 and t>50.:t-=LAST
        a=self.phi
        wind=1.86*t+.52*g+a
        u=f.grid([0,154,83,56,36][g])
        theta=self.theta*(1.+.117*math.cos(wind*.59))
        k=self.decay*(1.+.14*math.cos(wind))
        x=tangent
        roll=self.roll+.21*math.cos(wind*.81)
        z=normalize(np.cross(x,wing))
        y=normalize(np.cross(z,x))*math.cos(roll)+z*math.sin(roll)
        z=np.cross(x,y)
        # Exponentially shorter oscillations make a spiral with a finite tip.
        arc=u*theta
        fall=np.exp(-k*arc)
        zz=(np.exp((-k+1j)*arc)-1.)/(-k+1j)
        # A long stroke leading into the curl gives daughters room to separate.
        a0=zz.real+1.07*np.tanh(u*3.7)
        a1=zz.imag*.74+.21*u*np.sin(wind+u*5.2)
        a2=.32*np.sin(u*3.9)*np.sin(u*2.7+wind*.62)+u*.27
        p=origin+r*(a0[:,None]*x+a1[:,None]*y+a2[:,None]*z)
        tang=normalize(np.gradient(p,axis=0))
        side=normalize(np.cross(z,tang))
        # Phase and root timings use the same persistent coordinate, so a
        # child's first point coincides with the arriving parent front.
        travel=age/span
        dt=travel-u
        grow=ramp(.0,.051,dt)
        flame=np.exp(-((dt-.038)/.079)**2)
        pulse=1.+1.42*flame
        bulk=1.+.23*np.sin(10.*u-wind)+.19*np.sin(5.3*u-1.4*wind)
        scale=(1.-u)**.40*(.27+.73*np.sqrt(fall))
        base=r*.022*scale*bulk*pulse*(.95+.145*g)
        a=cap*grow*ramp(1.02,.77,u)
        d=ramp(.0025,.013,r)
        density=a*d*(1.06-.065*g)
        live=ramp(2.4,.74,travel)
        if event==1:
            density*=ramp(1.34,.19,dt)
            base*=.59+.14*g
            dark,core,rim,edge=(9,5,4,4)
        elif event==2:
            base*=.78
            dark,core,rim,edge=(0,0,8,2)
        else:
            dark,core,rim,edge=(2,1,3,5)
        if g<=2:
            f.ink(p,base*1.52,density*.71,dark,48,g)
            f.ink(p,base,density*(.63+.34*live),core,51,g)
            f.ink(p+side*(.42*base[:,None]),base*.31,density*(.22+.64*live),rim,52,g)
            for i in range(3 if g==1 else 1):
                wave=np.sin(9.*u-wind+.91*i)
                wiggle=base*wave*ramp(0.,.18,u)
                q=p+side*(wiggle*(1.42+1.23*i))[:,None]+z*(wiggle*.40)[:,None]
                f.ink(q,base*(.173+.108*wave),density*(.56+.21*wave),
                      dark if i==0 else core,49,g)
        else:
            f.ink(p,base*1.12,density*.92,core,50,g)
        if travel<1.28:
            f.ink(p,base*.69,density*flame,edge,53,g)
        for h,weight,sign,child in self.split:
            if travel<=h:continue
            basepoint=lookup(h,p)
            forward=normalize(lookup(h,tang))
            along=normalize(lookup(h,side))
            goal=normalize(forward+.11*sign*along)
            child.grow(f,basepoint,goal,sign*along,r*weight,age-h*span,span*.69,cap,event)

def schools():
    # A primary imparts some of its pigment to the branches that carry a note.
    keys=[(.46,1,.064,.94),(1.13,-1,.081,1.10),(3.86,1,.104,1.62),
          (6.69,-1,.054,1.28),(8.47,1,.099,1.48),(9.18,-1,.077,1.61),
          (11.06,-1,.113,1.35),(13.55,1,.058,1.05),(14.16,-1,.066,1.18),
          (16.81,-1,.082,1.39),(18.94,1,.10,1.49),(20.86,-1,.064,1.12),
          (22.55,1,.079,1.17),(24.01,-1,.094,1.34),(25.21,1,.054,1.07),
          (26.4,-1,.074,1.06),(27.36,1,.071,.95),(28.13,-1,.048,1.04),
          (28.8,1,.046,1.),(29.36,-1,.034,.95),(29.83,1,.026,.81),
          (37.75,1,.062,1.03),(39.27,-1,.087,1.16),(41.32,1,.091,1.21),
          (43.79,-1,.062,1.53),(45.61,1,.071,1.13),(46.38,-1,.056,1.07),
          (48.,1,.076,1.21),(50.45,-1,.051,1.14),(51.18,1,.073,1.23),
          (54.59,1,.081,1.44),(55.32,-1,.05,1.11),(57.1,1,.064,.94)]
    return [(at,sign,r,span,Branch(j+1288)) for j,(at,sign,r,span) in enumerate(keys)]

primary=schools()
def tributaries(f):
    for at,sign,r,span,tree in primary:
        age=f.t-at
        if age<0 or age>span*3.7:continue
        u=head(at)
        delta=f.head-u
        if delta>2.66:continue
        origin=course.at(u,f.z)
        if norm(origin)>1.65:continue
        d=-normalize(interpolate(u,course.u,course.tangent))
        tangent=normalize(d-.38*f.cam.forward*dot(d,f.cam.forward))
        wing=normalize(np.cross(-f.cam.forward,d))*sign
        force=.87*ramp(2.35,1.31,delta)*ramp(2.83,1.28,age/span)
        linked=1 if at in (45.61,46.38,50.45,51.18) else 0
        tree.grow(f,origin,tangent,wing,r*.86*2.**(f.z-zoom(at)),age,span,force*(1.-f.hush),linked)
