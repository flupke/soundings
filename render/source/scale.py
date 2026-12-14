"""Physical scales and coordinate frames for the 3D descent.

Relative coordinates are in units of the remaining camera distance. Scene
units are rescaled before each exposure so the last micron is as precise
in Blender as the first metre.
"""
import math
from pathlib import Path
import numpy as np
FPS=60
LENGTH=72
LAST=64.
START=2.2
LAP=math.log2(1.e12)
END=START+LAP
PI=math.pi
TAU=math.tau

def ramp(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2*t)

def clock(t):
    """Film seconds. The instant of contact unfolds in slow motion."""
    return t+4.6*ramp(35.1,37.83,t)+2.4*ramp(37.83,48.,t)+ramp(48.,62.,t)

_PHASES=np.linspace(0.,LAST,32001)
_SECONDS=clock(_PHASES)
def phase(seconds):
    return np.interp(seconds,_SECONDS,_PHASES)

def harmonic(u,t,fu,ft):
    return fu*u+ft*t-math.remainder(fu*LAP+ft*LAST,TAU)*(t/LAST)

def timing(keys):
    """Cubic interpolation using slopes in stops per second."""
    times,stops,rates=np.array(keys).T
    def at(t):
        k=np.clip(np.searchsorted(times,t)-1,0,len(times)-2)
        dt=times[k+1]-times[k]
        a=np.clip((t-times[k])/dt,0.,1.)
        b=1.-a
        return (stops[k]*b*b*(1.+2.*a)+stops[k+1]*a*a*(1.+2.*b)
               +dt*(rates[k]*b-rates[k+1]*a)*a*b)
    return at

_zoom=timing([
    (0.,-1.05,.032),(3.86,-.25,.42),(7.42,1.43,.38),(9.18,2.,.35),
    (13.55,4.27,.62),(18.94,7.36,.52),(24.01,10.17,.60),
    (28.8,13.18,.72),(31.22,14.61,.21),(33.85,15.,.17),(35.1,15.46,.63),
    (38.88,18.79,.94),(43.79,23.12,.84),(46.38,25.02,.52),
    (48.,26.21,.84),(52.,29.67,.88),(57.,34.23,.94),(61.,37.90,.64),
    (LAST,LAP-1.05,.032)])
# Log distance remaining. Changes of speed here let the tip lead the lens,
# approach a fork cautiously, then dart into a new channel.
lead=timing([
    (0.,.42,.25),(1.13,1.16,.85),(3.15,2.50,.41),(4.5,2.68,-.08),
    (6.69,2.3,-.13),(7.42,2.22,-.06),(8.47,2.46,.42),(9.7,2.95,.15),
    (11.4,2.59,-.28),(13.7,2.12,-.07),(15.39,2.64,.32),
    (18.94,2.42,-.19),(21.2,2.24,.09),(24.3,2.75,.05),(27.36,2.50,-.08),
    (30.82,2.78,.11),(32.4,2.75,-.06),(33.85,2.65,-.08),
    (35.61,3.37,.54),(37.75,3.05,-.51),(40.16,2.03,-.16),
    (41.88,2.39,.38),(43.79,2.83,-.08),(45.61,2.43,-.14),
    (48.,3.45,.18),(50.45,2.52,-.37),(52.32,2.23,-.04),(54.,2.55,.29),
    (55.8,2.73,-.22),(57.1,2.39,-.07),(59.2,2.64,.05),(61.,1.83,-.47),
    (62.65,1.22,-.05),(LAST,1.41,.25)])

def zoom(t):
    return _zoom(t)+START+1.05

def head(t):
    return zoom(t)+lead(t)-.65*ramp(.28,2.32,t)+.34*ramp(2.42,0.,t)

def width(z):
    return 2.**(-z)

def unit(x):
    return x/np.maximum(np.abs(x),1.e-40)

def pulse(t,notes,duration):
    return np.sum(np.exp(-((np.asarray(notes)-t)/duration)**2))


ROOT=Path(__file__).resolve().parent.parent
PERIOD=72
PAD=36
N=150
dot=lambda a,b:np.sum(a*b,axis=-1)
norm=lambda a:np.sqrt(dot(a,a))

def normalize(a):
    return a/np.maximum(norm(a)[...,None],1.e-30)

def loom():
    """Each step squares a translated three dimensional vector about a new axis.

    The origin is a repelling fixed point at every step. Its Jacobian is kI.
    A curl from an earlier iteration thus contains smaller, rotated copies
    of what follows, without changes of camera roll or any cuts.
    """
    axes=[]
    progress=0.
    phi=-.13
    for i in range(PERIOD):
        a,b,c=.47,.71,.24
        z=progress
        # The narrow folds at the centre of the passage separate again below it.
        corridor=ramp(9.2,14.4,z)*ramp(21.,17.65,z)
        garden=ramp(17.,21.45,z)*ramp(27.5,23.,z)
        k=1.462+.076*math.sin(1.13*i-.27)+.035*math.cos(.54*i)
        k+=.073*garden-.034*corridor
        azimuth=b+.098*math.cos(i*.59-.3)+.062*math.cos(i*1.76)-.088*corridor+.051*garden
        elevation=c+.34*math.cos(.80*i+.1)+.14*math.cos(1.68*i+.7)-.16*garden+.05*corridor
        # Scale-dependent rotation and twist. This table is sampled in world
        # coordinates. Pulling the camera back later reproduces the same coast.
        angle,tilt,coil,radius=profile(z)
        azimuth+=angle
        elevation+=tilt
        axes.append([math.cos(phi)*math.cos(elevation),math.sin(phi)*math.cos(elevation),
                     math.sin(elevation),k,coil,radius,.16,0.])
        phi+=azimuth
        progress+=math.log2(k)
    a=np.array(axes)
    # Close one period of the derivative at exactly a trillion. Approaching
    # the pole by another period gives the same landscape at the new scale.
    a[-18:,3]*=2.**((LAP-progress)/18)
    az=np.arctan2(a[:,1],a[:,0])
    align=math.remainder(-.13-phi,TAU)*ramp(54.,72.,np.arange(PERIOD))
    a[:,:2]=np.stack([np.cos(az+align),np.sin(az+align)],axis=-1)*np.sqrt(1.-a[:,2:3]**2)
    return a[(np.arange(N)-PAD)%PERIOD]

KNOTS=[
    # stop, azimuth increment, elevation offset, twist, twist radius squared
    (0.,.04,-.23,-.81,.47),
    (4.4,.05,-.27,-1.12,.52),
    (8.,.04,-.16,-.72,.45),
    (10.,.02,-.10,-.04,.45),
    (13.,.04,-.23,-.45,.31),
    (16.,.052,-.19,-1.19,.47),
    (18.7,.025,-.31,-1.67,.52),
    (20.2,.045,-.22,-1.18,.54),
    (23.,.01,-.11,-.15,.42),
    (27.,.041,-.21,-.57,.32),
    (30.,.03,-.20,-1.29,.50),
    (34.,.04,-.29,-1.4,.51),
    (37.,.04,-.23,-.48,.41),
    (39.7,.04,-.26,-.77,.47)]
def profile(z):
    p=np.asarray(KNOTS)
    return tuple(np.interp(z,p[:,0],q) for q in p[:,1:].T)

AXIS=loom()
STOPS=np.r_[0.,np.cumsum(np.log2(AXIS[:,3]))]
PRE=STOPS[PAD]
STOPS-=PRE

def curl(p,stage,sign=1.):
    r2=dot(p,p)
    a=stage[:3]
    twist=sign*stage[4]*r2/(stage[5]+r2)
    b=np.cross(a,p)
    return p+np.sin(twist)[...,None]*b+(1.-np.cos(twist))[...,None]*np.cross(a,b)

def advance(p,stage):
    a=stage[:3]
    x=(stage[3]+2.*dot(p,a))[...,None]*p-dot(p,p)[...,None]*a
    return curl(x,stage)

def back(p,stage,opposite=False):
    p=curl(p,stage,-1.)
    a=stage[:3]
    h=stage[3]*.5
    q=p+a*(h*h)
    z=dot(q,a)
    proj=norm(q)
    r=np.sqrt(np.maximum(1.e-30,.5*(proj+z)))
    # Keep tiny preimages accurate when subtracting two almost equal radii.
    d=dot(p,a)
    along=(d+(dot(p,p)+2*h*h*d)/(proj+h*h))/(2.*(r+h))
    if opposite:
        r=-r
        along=r-h
    return along[...,None]*a+(p-d[...,None]*a)/((2*r)[...,None])

def preimage(p,index,reverse=()):
    for j in range(index-1,-1,-1):
        p=back(p,AXIS[j],j in reverse)
    return p*2.**PRE

def distance(p):
    """Distance estimator in absolute world units, with zero inside the ink."""
    p=np.asarray(p,dtype=float)
    shape=p.shape[:-1]
    result=np.zeros(p.size//3)
    p=p.reshape(-1,3)*width(PRE)
    idx=np.arange(len(p))
    gain=np.full(len(p),width(PRE))
    for stage in AXIS:
        if not len(p):break
        gain*=2.*norm(p+stage[:3]*(stage[3]*.5))
        p=advance(p,stage)
        r2=dot(p,p)
        h=r2/(stage[5]+r2)
        m=abs(stage[4])*h*(1.-h)*stage[6]
        gain*=np.sqrt(1.+m*m)+m
        escaped=r2>36.
        if np.any(escaped):
            r=np.sqrt(r2[escaped])
            result[idx[escaped]]=.55*r*np.log(r)/np.maximum(gain[escaped],1.e-12)
            idx=idx[~escaped]
            p=p[~escaped]
            gain=gain[~escaped]
    return result.reshape(shape)

# Cross the current slowly. The sightline stays near the pole but never
# needs to roll with the orbit of the little thread.
VIEW=[
    # Time, horizontal and vertical angles of the eye, lateral framing.
    (0.,-.214,.043,-.153,-.031),
    (3.86,-.156,-.023,-.010,-.019),
    (6.69,.019,-.059,.063,-.045),
    (9.18,.107,-.037,.044,.006),
    (12.50,.033,.039,-.062,.046),
    (16.81,-.135,.018,-.073,-.025),
    (20.86,-.15,-.043,.051,.003),
    (24.01,.024,-.020,.016,.047),
    (28.13,.098,.044,-.068,.011),
    (30.82,.112,.057,-.043,-.038),
    (32.23,.084,.087,.015,-.054),
    (35.10,-.054,.027,.059,.006),
    (36.33,-.176,-.04,.037,.048),
    (37.75,-.111,-.081,-.046,.029),
    (40.16,-.02,-.02,-.095,-.031),
    (43.79,.138,.047,.034,-.057),
    (46.38,.118,.074,.084,.017),
    (50.45,-.013,.002,-.044,.021),
    (54.59,-.079,-.108,-.075,-.056),
    (57.1,.043,-.148,.015,-.019),
    (59.2,.007,-.083,.062,.025),
    (61.,-.137,-.017,-.052,.014),
    (64.,-.214,.043,-.153,-.031)]

def smoothkeys(rows):
    times,*data=np.asarray(rows).T
    out=[]
    for y in data:
        rates=np.gradient(y,times)
        for i in range(1,len(rates)-1):
            if (y[i]-y[i-1])*(y[i+1]-y[i])<=0.:rates[i]=0.
        rates[0]=rates[-1]=0.
        out.append(timing(list(zip(times,y,rates))))
    return out
_STEER=smoothkeys(VIEW)
EYE=np.array([.12,-.11,1.05])
AX=-normalize(EYE)
RIGHT=normalize(np.cross(AX,[0.,1.,0.]))
UP=np.cross(RIGHT,AX)

class Camera:
    def __init__(self,t):
        self.t=t
        self.level=zoom(t)
        self.width=width(self.level)
        a,b,x,y=[at(t) for at in _STEER]
        self.eye=norm(EYE)*normalize(-AX+RIGHT*a+UP*b)
        self.aim=x*RIGHT+y*UP
        self.fov=1.66
        self.forward=normalize(self.aim-self.eye)
        self.right=normalize(np.cross(self.forward,[0.,1.,0.]))
        self.up=np.cross(self.right,self.forward)
        self.rot=np.stack((self.right,self.up,-self.forward))
        self.under=ramp(22.7,29.3,t)*ramp(60.2,53.35,t)
        self.focal_depth=.76
        self.aperture=.0

    def project(self,p):
        u=(p-self.eye)@self.rot.T
        return u[...,:2]/(-u[...,2:3]*self.fov),-u[...,2]

    def unproject(self,uv,t):
        u=uv[...,:1]*self.right+uv[...,1:]*self.up
        return self.eye+(u*self.fov+self.forward)*np.asarray(t)[...,None]
