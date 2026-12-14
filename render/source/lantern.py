"""An unfurling spiral that inherits the same two voices at every scale."""
from drift import *
from delta import lookup
from murmur import stroke_cloud
BIRTH=35.1
GOLDEN=PI*(3.-math.sqrt(5.))

def curl(f,origin,d,v,r,age,span,sign,index,depth,fog,colour):
    g=depth
    if age<0. or age>3.32*span or r<.0017 or fog<.003:return
    q=age/span
    phi=index*2.731+g*1.697
    u=f.grid([0,256,110,66,34][g])
    z=normalize(np.cross(d,v))
    v=np.cross(z,d)
    # Meet the terminal spiral along its tangent. The next generation
    # initially shares the velocity of the point it grows from.
    stem=.421 if g==1 else .27
    a=np.minimum(u/stem,1.)
    b=np.maximum(0.,(u-stem)/(1.-stem))
    wind=q*.84+phi
    twirl=(1.74+.23*math.sin(1.43*q)) if g==1 else .71+.21*math.cos(wind)
    twirl*=sign
    whorl=(.225 if g==1 else .317)+.009*math.cos(wind)
    ang=(12.+.63*np.cos(q))*np.log1p(.88*b)*sign
    k=-.207*sign
    scroll=(np.exp((k+1j)*ang)-1.)/(k+1j)*sign
    rot=complex(1.,twirl)/math.sqrt(1.+twirl**2)
    xy=a*np.exp(1j*twirl*(a-1.))+whorl*rot*scroll
    height=(.22+.19*np.sin(phi+1.23*q))*a*a
    height+=.067*np.sin(ang*.75+phi)*np.tanh(5.4*b)
    p=origin+r*(xy.real[:,None]*d+xy.imag[:,None]*v+height[:,None]*z)
    tang=normalize(np.gradient(p,axis=0))
    side=normalize(np.cross(z,tang))
    dt=q-u
    front=np.exp(-((dt-.043)/.057)**2)
    behind=ramp(.0,.034,dt)*ramp(2.89,1.14,dt)
    taper=ramp(0.,.16,u)**.5*ramp(1.,.945,u)
    pressure=.89+.29*np.sin(11.*u-wind)+.32*np.sin(3.*u-q)
    scale=(.0104+.0057*g)*r*(.82-.52*u)*taper
    base=scale*(pressure+1.21*front)
    live=behind*fog
    warm,body,edge=colour
    if g<=2:
        f.ink(p,base*1.89,live*.36,warm,55,g)
        f.ink(p,base*1.07,live*.94,body,56,g)
        count=9 if g==1 else 2
        for j in range(count):
            value=(j-(count-1)*.5)
            wave=np.sin(5.7*u-.91*wind+.89*j+.46*np.cos(ang))
            off=(3.24*wave+2.37*value)*scale
            f.ink(p+side*off[:,None]+z*(off*.72*wave)[:,None],
                  scale*(.34+.16*wave),live*(.5+.32*wave),body if j%3!=1 else edge,57,g)
        f.ink(p+side*base[:,None]*.33,base*.42,live,edge,58,g)
    else:
        f.ink(p,base*1.53,live,body,58,g)
    if q<1.17:
        f.ink(p,base*1.71,live*front*1.35,edge,59,g)
    if g>=4 or (f.t>40. and g==3):return
    config=([.16,.239,.31,.405,.542] if g==1 else [.215,.401,.68] if g==2 else [.29])
    for j,k0 in enumerate(config):
        at=k0+.009*math.cos(1.74*phi+j)
        if q<at:continue
        point=lookup(at,p)
        forward=normalize(lookup(at,tang))
        wing=normalize(lookup(at,side))
        pole=normalize(np.cross(forward,wing))
        roll=.63*math.sin(phi+1.79*j)+.17*math.sin(2.1*q)
        lateral=wing*math.cos(roll)+pole*math.sin(roll)
        handed=sign*(1. if j%2==0 else -1.)
        swerve=handed*(.71+.27*math.cos(phi+j))
        out=normalize(forward+lateral*swerve)
        turn=normalize(np.cross(np.cross(out,lateral),out))
        ratio=([.197,.242,.292,.263,.148][j] if g==1 else .33+.061*math.cos(phi-1.95*j))
        curl(f,point,out,turn,r*ratio,age-at*span,span*.64,handed,index*7+j+1,g+1,fog,colour)

def lantern(f):
    daughter=f.t>40.
    when=47.96 if daughter else BIRTH
    time=f.t-when
    if time<0. or time>2.87:return
    ratio=2.**(f.z-zoom(when))*(.465 if daughter else 1.)
    origin=course.at(head(when),f.z)
    polar=normalize(-AX+UP*(.37-.43*time)+RIGHT*(.071-.19*time))
    e1=normalize(np.cross(UP,polar))
    e2=np.cross(polar,e1)
    ext=.23+.77*ramp(0.,1.21,time)
    lift=.045*ramp(.06,1.28,time)
    centre=origin+polar*ratio*lift
    for layer,count in enumerate([8] if daughter else [8,5]):
        for j in range(count):
            theta=j*TAU/count+.74*time+.13+layer*.21
            tangent=e1*math.cos(theta)+e2*math.sin(theta)
            side=np.cross(polar,tangent)
            rank=math.sin(j*TAU/count*3.)
            out=normalize(tangent+polar*(.11+.18*rank+.27*layer+.16*math.cos(time*2.1+theta)))
            birth=.14+.095*rank+.18*layer
            duration=(.825 if daughter else .96)+.076*rank
            alpha=ramp(2.78,1.65,time)*ramp(.06,.22,time)
            reach=.131*(1.-.56*layer+.074*rank+.083*math.cos(time*2.18+j))
            colour=(10,13,14) if layer else ((12,5,4) if j%4 else (12,9,5))
            curl(f,centre,out,side,ratio*reach*ext,time-birth,duration,1. if not layer else -1.,
                 j+37+layer*11,1,alpha,colour)
