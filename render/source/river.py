"""An upstream school. One filament comes free of a black braid."""
from drift import *
from delta import Branch,lookup

# Distance across the current, along it, depth, width and relative time.
BUNDLES=[
    (.268,.43,-.09,.73,.11),(.34,1.14,-.27,.41,.83),
    (.535,1.39,-.23,1.07,2.13),(.65,1.98,-.38,.42,3.8),
    (.75,2.46,-.22,.58,2.8),(.93,1.46,-.34,.42,5.3),
    (1.10,2.34,-.14,.91,4.7),(-.21,.32,-.05,.82,1.75),
    (-.327,.53,-.01,.36,2.1),(-.498,1.13,-.07,1.07,4.6),
    (-.58,1.57,-.27,.4,3.68),(-.78,1.98,-.32,.68,.26),
    (-1.04,1.69,-.23,.57,.67)]
OARS=[Branch(8401+j) for j in range(len(BUNDLES))]
ARC=course.u
DIR=normalize(np.cross(AX,course.tangent))
# Smooth a transported section to keep faster oscillations in the hairs.
x=np.linspace(-.67,.67,809)
kernel=np.exp(-(x/.36)**2)
kernel/=kernel.sum()
DIR=normalize(np.stack([np.convolve(v,kernel,mode='same') for v in DIR.T],axis=-1))

def shoal(f):
    eddies(f)
    t=f.t
    if 18.8<t<53.1:return
    t=t-LAST if t>50. else t
    amt=ramp(-10.9,-4.6,t)*ramp(18.8,11.38,t)
    if amt<.001:return
    # The ink stream separates when the answer comes. Migrating siblings
    # turn back into the old water as the red stroke dives underneath.
    branch=ramp(5.83,10.43,t)
    split=ramp(7.78,11.97,t)
    separation=.88+.16*math.cos(.87*t)
    base=f.head
    origin=base-(LAP if f.t>50 else 0.)
    for j,(d,bias,depth,strength,phi) in enumerate(BUNDLES):
        if j in (3,5,6,8):continue
        seed=phi+1.79*j
        flow=t*(.87+.28*math.sin(1.74*seed))
        sign=math.copysign(1.,d)
        offset=bias+.237*math.sin(flow*.87+seed)-1.12*branch+.87*math.sin(seed)*split
        age=f.grid(215,3.22,0.)
        local=offset-age
        s=origin+local
        u=base+local
        size=2.**(f.z-u)
        w=interpolate(u,ARC,DIR)
        yaw=.73*math.sin(1.6*seed)+.26*math.sin(flow)
        w=normalize(w*math.cos(yaw)+np.cross(w,AX)*math.sin(yaw))
        n=normalize(np.cross(w,AX))
        v=course.at(u,f.z)
        a=1.69*s-.72*flow+seed
        # The same travelling roughness is inherited by neighbouring strokes.
        wave=np.sin(a+.83*np.sin(1.27*s-.51*flow))
        wave2=np.cos(4.61*s-.67*flow+.73*seed+.24*np.sin(2.33*flow-2.*s))
        lean=(d*separation+.109*wave+.038*wave2+split*sign*.54)
        tilt=(depth+.154*np.cos(1.43*s-.41*flow+phi)+.039*wave2-.13*split)
        along=(.087*wave+.13*np.sin(2.02*s-flow*.55+seed))
        p=v+size[:,None]*(w*lean[:,None]+AX*tilt[:,None]+n*along[:,None])
        uv,h=f.cam.project(p)
        if not np.any((h>.19)&(abs(uv[:,0])<.59)&(abs(uv[:,1])<.34)):continue
        side=normalize(np.cross(normalize(np.gradient(p,axis=0)),AX))
        taper=ramp(0.,.212,age)**.48*ramp(3.21,1.93,age)
        pencil=.48+.31*np.sin(4.93*s-flow*1.77+seed)+.16*wave2
        scale=(.0133*strength)*size**.77*taper
        width=scale*(.44+1.21*pencil)
        density=amt*ramp(.125,.5,h)*ramp(2.62,1.15,h)*ramp(3.2,2.06,age)
        density*=.91-.112*np.cos(2.18*s-flow+phi)
        if j%3!=1:
            f.ink(p,1.26*width,density*.35,0,20,0)
            f.ink(p,.79*width,density*.95,0,21,0)
        count=9 if strength>.7 else 5
        for k in range(count):
            dist=2.*(k/(count-1)-.5)
            swerve=np.sin(3.95*s-.87*flow+seed+.43*k+.6*wave)
            flutter=np.cos(8.76*s-1.42*flow+1.53*k+.54*wave2)
            spread=(2.76*dist+1.7*swerve+.7*flutter)*(.63+.27*age)*scale
            a=p+side*spread[:,None]+AX*(scale*(swerve+dist*4.2))[:,None]
            f.ink(a,scale*(.076+.28*(k%5)/4.)*(.92+.40*flutter),
                  density*(.37+.22*swerve+.32*strength),0,21.5,1)
        if strength<.53:continue
        # Subdivide at the exact location of an arriving smaller eddy.
        birth=.24+(j*17%11)*.13
        lap=(t+birth+1.7) % 3.12
        if lap<.01 or lap>2.65:continue
        at=1.-(.34+lap*.60)/3.22
        k=round(at*(len(s)-1))
        r=.103*lookup(at,size)*(.8+.29*math.sin(1.84*seed))
        if h[k]<.14 or h[k]>1.7 or abs(uv[k,0])>.67 or abs(uv[k,1])>.43:continue
        tangent=normalize(lookup(at,np.gradient(p,axis=0)))
        cap=.79*amt*ramp(.22,.57,h[k])*ramp(2.65,1.66,lap)
        OARS[j].grow(f,lookup(at,p),tangent,sign*lookup(at,side),r,lap,1.13,cap,event=2)

# Angle and stroke length are functions of time in each eddy. The turn of
# the tip pulls three smaller spirals out of different depths of its flank.
SPIRALS=[
    # epoch, centre in film widths, axial depth, radius, entry angle, sense, duration
    (-4.65,.123,.123,1.37,.078,2.1,1,1.71),
    (-2.4,-.203,-.072,.784,.074,.39,-1,1.77),
    (.84,-.237,.109,.986,.103,-.78,1,2.61),
    (2.43,-.014,-.102,.896,.066,-1.92,-1,1.77),
    (4.12,-.291,.026,1.14,.095,1.26,-1,2.63),
    (6.69,-.216,-.047,.79,.068,1.93,1,2.21),
    (8.47,-.287,.028,1.24,.058,-1.13,1,2.01),
    (11.06,-.197,-.148,1.01,.067,.86,-1,1.97),
    (13.55,.254,.096,.89,.075,.94,1,1.82),
    (15.39,.24,-.097,.85,.057,.12,1,1.77),
    (17.88,-.25,.04,1.23,.075,2.15,-1,1.86),
    (20.86,.203,-.071,.912,.074,.11,1,2.22),
    (23.93,.259,.066,.949,.08,1.5,-1,2.05)]
BUDS=[[Branch(9308+5*i+j) for j in range(3)] for i in range(len(SPIRALS))]

def eddies(f):
    link=f.t>49.
    t=f.t-LAST if link else f.t
    if t< -9. or t>28.:return
    for j,(when,x,y,h,r,entry,direction,span) in enumerate(SPIRALS):
        age=(t-when)/span
        if age< -1.35 or age>1.17:continue
        opacity=ramp(-1.35,-.37,age)*ramp(1.17,.23,age)
        epoch=Camera(when%LAST)
        ratio=2.**(f.z-link*LAP-epoch.level+(when<0.)*LAP)
        if ratio>4.1:continue
        origin=epoch.unproject(np.array([x,y]),h)*ratio
        turn=entry+.76*age*direction
        slope=.53*math.sin(1.87*j+.6)+.28*math.sin(t*.61)
        tangent=epoch.right*math.cos(turn)+epoch.up*math.sin(turn)
        left=normalize(np.cross(-epoch.forward,tangent))
        side=left*math.cos(slope)+epoch.forward*math.sin(slope)
        deep=np.cross(tangent,side)
        unit=r*ratio*h*epoch.fov
        high=-1.85+11.7*ramp(-1.27,.63,age)
        low=-5.43+3.87*ramp(.0,1.27,age)
        u=f.grid(365,low,high)
        q=(u-low)/(high-low)
        a=entry+.72*t
        th=direction*(u+.40*np.sin(.53*u+a)+.21*np.cos(.92*u-.68*a))
        k=.258+.038*math.sin(a*.84)
        size=unit*np.exp(-k*u)
        bend=.33*np.sin(.59*u-.88*a)+.24*np.cos(.23*u+a)
        p=origin+size[:,None]*(tangent*np.cos(th)[:,None]+side*np.sin(th)[:,None]*.83+deep*bend[:,None])
        v=normalize(np.gradient(p,axis=0))
        n=normalize(np.cross(deep,v))
        dep=f.cam.project(p)[1]
        radii=.0186*size**.83*ramp(0.,.24,q)*ramp(1.,.90,q)**.68
        pressure=.83+.36*np.cos(1.56*u-2.37*a)+.22*np.sin(3.21*u-1.42*t)
        w=radii*pressure
        alpha=opacity*ramp(.17,.43,dep)*ramp(2.61,1.54,dep)
        alpha*=.89-.17*np.cos(u*1.29-a)
        if when>10.:alpha*=.71
        f.ink(p,w*1.37,alpha*.50,0,17,1)
        f.ink(p,w*.74,alpha*.92,0,18,1)
        for k in range(15):
            sn=np.sin(.97*u+.381*k-a+.39*bend)
            cs=np.cos(2.71*u-.72*k-.86*a)
            p0=radii*(.50*(k-7)+2.82*sn+.86*cs)
            p1=radii*(.84*(k-7)*sn+1.23*cs)
            f.ink(p+n*p0[:,None]+deep*p1[:,None],radii*(.27+.11*sn)*(.51+.38*cs+.075*(k%6)),
                  alpha*(.57+.32*sn),0,17.1,2)
        for i,angle in enumerate([-.78,1.39,3.98]):
            if high<angle:continue
            u0=(angle-low)/(high-low)
            length=lookup(u0,size)*[.43,.57,.46][i]
            loc=lookup(u0,p)
            hair=normalize(lookup(u0,n))*(1 if i%2 else -1)
            BUDS[j][i].grow(f,loc,normalize(lookup(u0,v)),hair,length,
                            (high-angle)*.18,.74,opacity*.93,event=2)
