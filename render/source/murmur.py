"""Suspended strokes and short, advected trails in the microcurrent."""
from drift import *

def stroke_cloud(f,p,r,density,pigments,order,g=2):
    centre=p[:,-1,:]
    uv,h=f.cam.project(centre)
    on=(h>.084)&(h<4.2)&(abs(uv[:,0])<.63)&(abs(uv[:,1])<.39)&(density>.008)
    alpha=density*ramp(.092,.42,h)*ramp(3.43,1.37,h)
    count=p.shape[1]
    tap=np.sin(np.linspace(.10,3.04,count))**.66
    tap*=np.linspace(.47,1.28,count)
    for i in np.flatnonzero(on):
        f.ink(p[i],r[i]*tap,alpha[i],int(pigments[i]),order,g)

class Life:
    def __init__(self):
        rng=np.random.default_rng(1081)
        n=3700
        self.s=rng.uniform(0.,LAP,n)
        self.r=rng.random((n,11))
        self.ash=rng.random((264,10))

    def plankton(self,f):
        t=f.t
        base=np.round((f.z+1.42-self.s)/LAP)
        pool=self.s+LAP*base
        ids=abs(pool-f.z-1.42)<3.86
        s=pool[ids]
        # Neighbours use the local clock of their own generation.
        time=t-LAST*base[ids]
        # Neighbours travel in the same angular current, with turbulence
        # at three wavelengths. Length depends on their local advection.
        a,b,c,d,e,g,k,j,m,l,h=self.r[ids].T
        night=f.cam.under
        length=.014+.23*g**4
        delay=np.linspace(-1.,0.,11)[None,:]*length[:,None]
        now=time[:,None]+delay
        alpha=(2.*a-1.)[:,None]
        orbit=(b*TAU)[:,None]+(.21+.175*c[:,None])*now+.6*np.sin(.7*self.s[ids,None]+now*.38)
        bias=(.69+.38*alpha)+.25*np.sin(.52*now+(h*TAU)[:,None])
        scale=2.**(f.z-s)
        side=.64*np.cos(orbit)+.18*np.sin(3.*orbit+alpha)+.13*np.cos(.93*now)
        vert=.54*np.sin(orbit)+.11*np.cos(2.*orbit-alpha)+.08*np.sin(.81*now+alpha)
        depth=.4*np.sin(.44*now+orbit*.8+.7)+.96*(k-.32)[:,None]
        p=(f.cam.right*side[:,:,None]+f.cam.up*vert[:,:,None])*bias[:,:,None]
        p=(p-f.cam.forward*depth[:,:,None])*scale[:,None,None]
        swell=(.43+.38*np.sin(d*53.+time*1.63)+.23*np.cos(time*2.83+k*35.))
        bright=np.clip(swell,.07,1.)
        fade=ramp(.048,.21,scale)*ramp(3.95,1.17,scale)
        density=(.28+.65*bright)*fade*(1.-.57*f.hush)
        radius=(.00039+.00246*e**3)*np.power(scale,.72)*(.76+.56*bright)
        color=np.where(m<.81,0,np.where(m<.91,8,2))
        if night<.997:
            stroke_cloud(f,p,radius,density*(1.-night),color,30)
        if night>.001:
            color=np.where(m<.4,11,np.where(m<.84,12,np.where(m<.97,5,4)))
            glow=1.+.88*ramp(35.,35.27,t)*ramp(40.9,37.,t)
            stroke_cloud(f,p,radius*1.10,density*(.28+.59*bright)*night*glow,color,30)
    def wake(self,f):
        t=f.t
        u=f.head
        # A few broken hairs are continually overtaken by the head.
        a,b,c,d,e,h,g,k,m,j=self.ash[:139].T
        phase=(t*np.round(LAST*(.25+.28*a))/LAST+b)%1.
        age=phase[:,None]-np.linspace(.05,0.,9)[None,:]*(.22+1.6*e)[:,None]
        lag=age*(.91+1.32*c[:,None])-.078
        offset=u-lag
        scale=2.**(f.z-offset)
        x,y=course.normal(offset)
        theta=(g*TAU)[:,None]+age*(2.+6.*h)[:,None]+.88*np.cos(age*7.1+TAU*t*(9./LAST))
        dist=(.025+.68*age**2)*(.19+.89*k[:,None])*scale
        q=course.at(offset,f.z)+dist[:,:,None]*(x*np.cos(theta)[:,:,None]+y*np.sin(theta)[:,:,None])
        radius=(.00022+.0020*m**2)*(.70+.43*phase)
        alpha=ramp(.02,.21,phase)*ramp(.91,.42,phase)
        color=np.where(j<.40,1,np.where(j<.72,12,np.where(j<.87,9,5)))
        stroke_cloud(f,q,radius,.85*alpha*(1.-.94*f.hush),color,66)

    def eruption(self,f):
        t=f.t
        if t<35.10 or t>40.7:return
        a,b,c,d,e,h,g,k,m,j=self.ash.T
        # The same source produces nested groups with shorter and shorter lives.
        spawn=35.1+1.48*b**2
        span=.67+1.81*h
        age=(t-spawn)/span
        q=(age[:,None]-np.linspace(.14,0.,10)[None,:]*(.12+e**2)[:,None]).clip(0,1.5)
        spin=(1.+3.*c[:,None])*np.where(g<.5,-1.,1.)[:,None]
        turn=(a*TAU+.41*np.sin(a*TAU*4.))[:,None]
        angle=turn+spin*q**1.25
        r=(.12+.32*d[:,None])*(1.-np.exp(-2.*q))
        value=(.26+.54*k)[:,None]
        xyz=(f.cam.up*np.sin(angle)[:,:,None]+f.cam.right*np.cos(angle)[:,:,None])*value[:,:,None]
        xyz-=f.cam.forward*(.76*np.sin(m*13.)[:,None]+.26*np.cos(q*2.))[:,:,None]
        scale=2.**(f.z-zoom(spawn))
        p=course.at(head(spawn),f.z)[:,None,:]+xyz*(scale[:,None,None]*r[:,:,None])
        alpha=ramp(.0,.13,age)*ramp(1.0,.48,age)
        radius=(.00032+.00125*j**2)*np.minimum(2.1,scale**.77)
        color=np.where(c<.41,4,np.where(c<.80,5,9))
        stroke_cloud(f,p,radius,alpha,color,61,3)

life=Life()
def draw(f):
    life.plankton(f)
    life.wake(f)
    life.eruption(f)
