"""Call and response. The second current approaches along the future track."""
from drift import *
from delta import Branch

MEET=35.1
CALLS=[6.69,7.42,13.55,14.16,18.94,22.55,24.01,25.21,26.4,27.36,
       28.13,28.80,29.36,29.83,32.23,33.07,35.10,45.61,46.38]
FRONTS=[(4.5,10.8),(6.69,11.06),(7.42,11.3),(8.47,12.41),(9.18,13.6),
        (13.55,16.3),(14.16,16.8),(16.81,20.86),(18.94,22.4),(22.55,26.4),
        (26.4,29.92),(29.83,33.2),(31.3,36.4),(32.23,37.6),(33.07,37.1),
        (33.85,36.15),(34.55,35.65),(35.10,35.10)]
LIMBS=[(0.,-.56,.062,.91,-1),(0.,2.67,.054,.78,1),(.085,1.76,.045,1.03,1),
       (.14,4.30,.034,.89,1),(.26,.64,.046,.83,1),(.46,3.54,.044,.88,-1)]
fans=[Branch(2041+j) for j in range(len(LIMBS))]
for j,tree in enumerate(fans):
    tree.roll=.38*np.sin(j*3.1+.64)
    tree.theta+=2.5

def source(t):
    if t<40.:
        grid=np.asarray(FRONTS)
        return head(np.interp(t,grid[:,0],grid[:,1]))
    return 31.37+(head(47.96)-31.37)*ramp(45.65,47.96,t)

def signal(f,drawing=True):
    t=f.t
    part=ramp(5.8,6.69,t)*ramp(10.21,8.35,t)
    part+=ramp(12.81,13.56,t)*ramp(16.34,14.59,t)
    part+=ramp(18.34,18.97,t)*ramp(20.76,19.37,t)
    part+=ramp(22.13,22.55,t)*ramp(31.03,30.23,t)
    part+=ramp(31.93,32.23,t)*ramp(35.56,35.14,t)
    part+=ramp(44.93,45.61,t)*ramp(48.34,47.94,t)
    # A distant call from the same material point that will be reached later.
    u=source(t)
    # Echoes of the advancing front converge in three dimensions.
    scale=2.**(f.z-u)
    star=course.at(u,f.z)
    active=part*pulse(t,CALLS,.19)
    flare=ramp(34.977,35.13,t)*ramp(35.98,35.13,t)
    after=ramp(35.053,35.23,t)*ramp(37.97,35.44,t)
    origin=course.at(head(MEET if t<40. else 54.59),f.z)
    call=(.287*part+1.04*active)
    lift=ramp(35.27,35.86,t)*ramp(37.39,36.16,t)
    # After contact it is the explorer who sends the rising interval.
    candle=f.hero if 44.6<t<47.96 else star
    if t>45.:call+=.56*math.exp(-((t-47.96)/.133)**2)
    f.cam.cue=[*candle,*origin,call*(1.-.29*f.hush),flare,after*(1.-.94*lift)]
    if not drawing:return
    if 6.05<t<9.91:duet(f,f.hero,star,True,stamp=32.23+(t-6.69)*.913,ratio=.51)
    if 12.98<t<17.15:duet(f,f.hero,star,True,stamp=32.23+(t-13.55)*.824,ratio=.62)
    if t<35.1 and t>31.73:duet(f,f.hero,star,True)
    if 45.23<t<47.96:duet(f,f.hero,star,False)
    if part>.001 and t<40.:
        density=part*(1.-.91*f.hush)*(.54 if t<17.15 else 1.)
        q=f.grid(113)
        delay=1.36*q
        body=course.at(u+delay,f.z)
        x,y=course.normal(u+delay)
        k=TAU*(.7*q+.17*t)
        r=(.022+.022*active)*scale
        shape=(1.-q)**1.11*ramp(.0,.13,q)**.48
        p=body+r*shape[:,None]*(x*np.sin(k)[:,None]+y*np.cos(k)[:,None])
        stroke=(.023*scale+.00095)*shape
        f.ink(p,stroke*1.52,density*.86,12,65)
        f.ink(p,stroke,density,5,66)
        f.ink(p,stroke*.43,density,4,67)
        tip=star
        tangent=normalize(interpolate(u,course.u,course.tangent))
        side=normalize(np.cross(tangent,-f.cam.forward))
        d=normalize(np.cross(side,-f.cam.forward))
        for j in [-1,1]:
            fraction=1.+j*.22
            h=q*(4.4+.9*j+.5*np.cos(t*2.7))
            z=(1.-np.exp((-.274+1j)*h))/(.274-1j)
            span=(scale*.20+.015)*fraction*(1.+.42*active)
            a=span*(z.real+.42*np.tanh(q*2.1))
            b=span*j*(z.imag+.09*np.sin(q*7.+t*1.9))
            p=tip+a[:,None]*d+b[:,None]*side+span*.43*q[:,None]*f.cam.forward
            sz=(.012*scale+.00082)*(.74+.26*np.sin(q*7.-t*3.1))*shape
            f.ink(p,sz*1.54,density*.88,9,65)
            f.ink(p,sz,density*.92,5,66)
            f.ink(p,sz*.43,density*(.77+.22*active),4,67)
    if 35.1<t<38.0:
        for j,(delay,angle,extent,dur,sign) in enumerate(LIMBS[:3]):
            age=t-35.1-delay
            r=extent*2.**(f.z-zoom(35.1))
            taper=ramp(37.97,36.16,t)
            pos=origin
            d=normalize(np.cos(angle)*f.cam.right+np.sin(angle)*f.cam.up-.11*f.cam.forward)
            side=normalize(np.cross(-f.cam.forward,d))
            fans[j].grow(f,pos,d,side*sign,r,age,dur,taper,event=1)

def duet(f,near,far,opening,stamp=None,ratio=1.):
    """The little voice and its reflection tune to one another in the dark."""
    t=f.t if stamp is None else stamp
    gap=far-near
    # Use a fixed tangent near contact when the gap itself becomes zero.
    d=normalize(gap+.0012*UP)
    s=normalize(np.cross(-f.cam.forward,d))
    n=np.cross(d,s)
    end=35.1 if opening else 47.96
    for i,origin in enumerate((far,near)):
        start=(31.73 if i==0 else 33.26) if opening else (46.68 if i==0 else 45.23)
        a=ramp(start,start+.41,t)*ramp(end,end-.12,t)
        if a<.004:continue
        age=t-start
        answer=(i==1) if opening else (i==0)
        palette=(2,1,3,5) if answer else (12,9,5,4)
        # The first replies are timid. The last reaches the size of the call.
        extent=ratio if i==0 else .27
        if stamp is None:
            if opening and answer:extent=.39+.51*ramp(33.32,34.63,t)
            if not opening:extent=1.48 if answer else .78-.39*ramp(46.43,47.78,t)
        scale=extent*(.048 if opening else .031)
        throb=pulse(t,[32.23,33.07,33.85,34.55,45.61,46.38,47.41],.21)
        R=scale*(.86+.25*throb+.27*ramp(end-1.,end-.18,t))
        side=1. if i else -1.
        for j in range(3):
            u=f.grid(240)
            sign=1. if j!=1 else -1.
            shrink=[1.,.51,.27][j]
            angle=-.21-.48*j+sign*(.39*math.sin(1.74*age)+.91*ramp(end-.82,end,t))
            x=d*math.cos(angle)+s*math.sin(angle)
            y=s*math.cos(angle)-d*math.sin(angle)
            turn=(12.7-1.6*j)*u
            z=(np.exp((-.234+1j)*turn)-1.)/(-.234+1j)
            w=z.real+.99*np.tanh(turn*.58)
            h=z.imag+.12*np.sin(turn*.8-2.7*age)*u
            alt=.53*np.sin(.38*turn+.16*age)*np.tanh(turn)
            pos=origin+(x*w[:,None]+sign*y*h[:,None]+n*alt[:,None])*side*R*shrink
            delay=1.42-.28*j
            tip=age/delay-.17*j
            alpha=ramp(0.,.042,tip-u)*a
            path=np.exp(-u*2.7)*(.64+.55*np.sin(1.3*turn-age)**2)
            flash=np.exp(-((tip-u-.046)/.082)**2)
            taper=ramp(0.,.084,u)**.44*ramp(1.,.73,u)
            radius=R*.087*taper*(path+.23*flash)*shrink**.55
            for k,(shade,weight) in enumerate(zip(palette,[1.91,1.27,.68,.26])):
                f.ink(pos+(k-1.5)*y*radius[:,None]*.16,radius*weight,
                     alpha*[.4,.95,.93,.87][k],shade,85+k,j+1)
            for k in range(4 if not j else 1):
                wave=np.sin(turn*.67+age*2.14+.92*k)
                q=pos+radius[:,None]*(y*wave[:,None]*(.75+k)+.47*n)
                f.ink(q,radius*(.12+.065*k),alpha*.79,palette[1+k%2],85,j+1)
            if j<2:
                for k,at in enumerate([32.23,33.07,33.85,34.55] if opening else [45.61,46.38,47.36]):
                    delta=t-at
                    if 0.<delta<1.1:
                        ring=delta*1.21
                        travel=ring if k%2==0 else 1.-ring
                        part=np.exp(-((u-travel)/.064)**2)
                        f.ink(pos,radius*2.37,part*alpha,palette[3],90,j+1)

    # A note crosses the gap. After the first meeting its direction reverses.
    if stamp is not None:return
    beats=[32.23,33.07,33.85,34.55] if opening else [45.61,46.38,47.23]
    span=norm(gap)
    for k,start in enumerate(beats):
        duration=[.63,.69,.58,.47][k] if opening else [.68,.69,.56][k]
        progress=(t-start)/duration
        if progress<=0. or progress>=1.48:continue
        answer=k>=2
        flip=opening==answer
        side=-1. if k%2==0 else 1.
        u=f.grid(116)
        q=u if flip else 1.-u
        bend=np.sin(PI*q)**.84
        amp=span*bend*((.23 if opening else .39)+.06*np.sin(TAU*q))
        path=near+q[:,None]*gap+amp[:,None]*(side*s+n*np.cos(TAU*q+.44*k)[:,None]*.44)
        pulse_at=progress-u
        life=ramp(0.,.049,pulse_at)*ramp(.42,.06,pulse_at)*ramp(end,end-.12,t)
        taper=(1.-np.clip(pulse_at*2.35,0.,1.))**1.7*ramp(0.,.03,pulse_at)
        weight=(.0031+.0008*answer)*taper*(1. if opening else 1.83)
        pigments=[2,1,3,5] if answer else [12,9,5,4]
        for j,c in enumerate(pigments):
            f.ink(path,weight*[1.78,1.3,.86,.46][j],life*[.34,.83,.96,1.][j],c,91+j,1)
        for j in [-1,1]:
            fibre=path+(bend*np.sin(10.*q+j*.51)*.0032)[:,None]*s*j
            f.ink(fibre,weight*.21,life*.73,pigments[2],91,2)
