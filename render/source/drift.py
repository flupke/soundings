"""Grease Pencil currents in the frame local coordinates of the 3D field."""
from scale import *
WORK=ROOT/'.work'

def interpolate(u,x,y):
    return np.stack([np.interp(u,x,a) for a in y.T],axis=-1)

class Path3D:
    def __init__(self):
        route=np.load(WORK/'course.npz')
        self.u=route['u']
        self.d=route['d']
        p=self.d*width(self.u)[:,None]
        tang=normalize(-np.gradient(p,axis=0))
        # Parallel transport defines a continuous section of the brush.
        cross=np.cross(tang[:-1],tang[1:])
        c=dot(tang[:-1],tang[1:])
        b=normalize(np.cross(tang[0],[0.,0.,1.]))
        normal=[b]
        for (x,y,z),k in zip(cross,c):
            a,d,e=b
            p1=y*e-z*d
            p2=z*a-x*e
            p3=x*d-y*a
            b=(a+p1+(y*p3-z*p2)/(1.+k),
               d+p2+(z*p1-x*p3)/(1.+k),
               e+p3+(x*p2-y*p1)/(1.+k))
            normal.append(b)
        self.nx=normalize(np.array(normal))
        self.ny=np.cross(tang,self.nx)
        # Parallel transport round a closed three dimensional loop leaves a
        # residual rotation. Distribute that twist over the whole passage.
        i=np.abs(self.u-head(0.)).argmin()
        j=np.abs(self.u-head(LAST)).argmin()
        error=math.atan2(dot(self.ny[j],self.nx[i]),dot(self.nx[j],self.nx[i]))
        roll=(error*(self.u-self.u[i])/LAP)[:,None]
        self.nx=self.nx*np.cos(roll)+self.ny*np.sin(roll)
        self.ny=np.cross(tang,self.nx)
        self.tangent=tang
    def at(self,u,z=0.):
        return interpolate(u,self.u,self.d)*np.asarray(2.**(z-u))[...,None]
    def normal(self,u):
        return interpolate(u,self.u,self.nx),interpolate(u,self.u,self.ny)

course=Path3D()

class Film:
    def __init__(self,t,q=1.):
        self.t=t
        self.cam=Camera(t)
        self.level=self.cam.level
        self.z=self.level
        self.head=head(t)
        self.hero=course.at(self.head,self.z)
        self.depth=self.cam.project(self.hero)[1]
        self.cam.focal_depth=self.depth+self.cam.project(self.hero)[0][1]*self.depth*self.cam.fov*.38
        self.hush=ramp(29.72,31.29,t)*ramp(35.24,34.94,t)
        self.bloom=ramp(35.16,36.64,t)*ramp(51.64,46.39,t)
        self.dive=ramp(19.73,22.64,t)*ramp(27.27,23.89,t)
        self.cam.aperture=.0072+.0051*self.bloom+.0039*self.hush
        self.q=q
        self.paths=[]
        notes=[.29,1.13,3.86,8.47,9.18,11.06,15.39,16.81,20.86,22.55,25.21,28.8,30.19,33.85,34.55,35.10,37.75,40.16,41.32,43.79,45.61,46.38,47.23,47.96,50.45,51.18,54.59,55.32]
        self.signal=sum(pulse(t+j,notes,.18) for j in [-LAST,0.,LAST])
        self.light=(.32+.25*self.cam.under)*(1.-.76*self.hush)+.54*self.signal

    def gridround(self,n,limit):
        return np.linspace(0,limit-1,min(limit,max(12,round(self.q*n)))).round().astype(int)

    def grid(self,n,start=0.,end=1.):
        return np.linspace(start,end,max(6,round(self.q*n)))

    def ink(self,p,r,a,pigment=0,order=0,layer=0):
        self.paths.append((p,np.broadcast_to(r,len(p)),np.broadcast_to(a,len(p)),pigment,layer,order))

    def explorer(self):
        t=self.t
        s=self.signal
        lag=self.grid(624,2.65,.0)
        u=self.head-lag
        r=2.**(self.z-u)
        src=course.at(u,self.z)
        x,y=course.normal(u)
        tang=np.cross(x,y)
        grazed=norm(np.cross(tang,normalize(self.cam.eye-src)))
        shape=.25+.75*ramp(.07,.59,grazed)
        a=harmonic(u,t,3.21,-1.42)+.72*np.cos(harmonic(u,t,2.7,-.92))
        wave=np.sin(harmonic(u,t,5.41,-1.76)+.76*np.sin(harmonic(u,t,1.48,-1.1)))
        noise=np.cos(harmonic(u,t,9.63,-3.1)+.93*wave)
        press=.76+.18*wave+.15*noise+.15*np.sin(harmonic(u,t,2.51,-1.))
        fold=ramp(0.,.137,lag)**.45
        tail=ramp(2.47,1.36,lag)
        flare=1.+(.5+.71*s)*np.exp(-((lag-.081)/.133)**2)
        handoff=ramp(head(35.10)-.021,head(35.10)+.041,u)
        child=.21+.79*ramp(head(35.1),head(37.72),u)
        # With each smaller tributary less pigment reaches the tip.
        # The last two heartbeats are passed to a new stroke at the junction.
        thirst=ramp(24.26,30.52,t)*ramp(35.79,35.04,t)
        yield_ink=(1.-thirst*.71)
        scale=.0135*r**.84*(1.-handoff*(1.-child))*yield_ink
        crossing=ramp(head(47.96)-.022,head(47.96)+.019,u)
        small=.25+.75*ramp(head(47.96),head(50.45),u)
        scale*=1.-crossing*(1.-small)
        before=tail.copy()
        tail*=1.-self.hush*(.03+.965*ramp(.096,.78,lag))
        loss=ramp(35.13,35.64,t)*ramp(40.,37.6,t)
        tail*=1.-(1.-handoff)*loss
        tail*=1.-(1.-crossing)*ramp(48.13,49.14,t)*ramp(53.,52.,t)
        # The daughter carries a vein of gold, which condenses into a red nib.
        front=(t-35.1)
        copper=ramp(-.04,.12,front-.26*lag)*ramp(36.75,35.75,t)
        # On the next call the explorer has learned to make the rising fifth.
        copper+=ramp(45.19,45.68,t-lag*.46)*ramp(50.05,49.16,t)*(1.-crossing)
        copper+=ramp(50.,50.45,t-lag*.41)*ramp(52.4,51.57,t-lag*.21)*.79
        red=tail*(1.-copper**2)
        w=scale*fold*press*flare
        turn=a+.35*wave
        n=x*np.cos(turn)[:,None]+y*np.sin(turn)[:,None]
        m=y*np.cos(turn)[:,None]-x*np.sin(turn)[:,None]
        p=src+n*(scale*fold*(.3*wave+.19*noise))[:,None]
        # An intermittent dry edge keeps the red legible against either paper.
        self.ink(p,w*1.54,red*.31,2,70)
        self.ink(p,w*1.09,red*.92,2,71)
        self.ink(p,w*.86,red*.97,1,73)
        brass=tail*copper
        if brass.max()>.003:
            self.ink(p,w*1.62,brass*.42,12,71)
            self.ink(p,w*1.19,brass,9,72)
            self.ink(p,w*.84,brass,5,73)
            self.ink(p+n*(.28*w[:,None]),w*.33,brass*.86,4,78)
        self.ink(p+n*(.47*w[:,None]),w*.24,red*(.51+.25*noise),3,75)
        count=18
        for k in range(count):
            b=2.*(k/(count-1)-.5)
            v=np.sin(harmonic(u,t,4.3,-1.76)+.43*k+.96*b*noise)
            c=np.sin(harmonic(u,t,7.7,-2.89)+.56*k)
            spread=(.81+lag*.52)*fold*scale*shape
            h=(3.26*b+1.67*v+.61*c)
            z=(2.14*np.sin(harmonic(u,t,3.2,-1.28)+.5*k)+.69*c)
            pos=p+(n*h[:,None]+m*z[:,None])*spread[:,None]
            freq=.43+.19*c+.34*press
            density=(.86-.27*abs(b))*(.84+.23*c)
            rad=scale*fold*freq*(.073+.182*(k%5)/4.)
            self.ink(pos,rad,density*red,[2,1,3,1,2,1,3,1,1][k%9],74+k%2,1)
            if brass.max()>.003 and k%2==0:
                self.ink(pos,rad*1.43,density*brass,5 if k%4 else 4,75,1)
        # A visible note travels up the fibres before a reply.
        note=lag*0.
        for when in [.29,1.13,8.47,9.18,15.39,16.81,20.86,33.85,34.55,35.1,37.75,
                     39.27,41.32,43.79,45.61,46.38,50.45,51.18,54.59,55.32]:
            d=(when-t+.86) % LAST - .86
            if -.27<d<.63:
                note+=np.exp(-((lag-d*3.93)/.111)**2)*ramp(.63,.39,d)
        hot=ramp(.21,.036,lag)
        self.ink(p,w*.64,hot*(.46+.47*s)*red,3,80)
        self.ink(p+n*(.21*w[:,None]),w*.36,red*(.63*hot+.89*note),9,81)
        self.ink(p+n*(.13*w[:,None]),w*.14,tail*(hot*(.47+.51*s)+note),4,82)
        if note.max()>.005:
            self.ink(p,w*.96,note*tail*.84,5,83)
            self.ink(p,w*.42,note*tail*.9,4,84)
        if self.hush>.001:
            self.ink(p,w*.32,before*self.hush*(.25+.15*wave),12,69)

    def build(self):
        import habitat
        habitat.field(self)
        import river
        river.shoal(self)
        import delta
        delta.tributaries(self)
        import signals
        signals.signal(self)
        import echo
        echo.echo(self)
        import murmur
        murmur.draw(self)
        import lantern
        lantern.lantern(self)
        self.explorer()
        return self
