"""Plan the explorer in spherical coordinates at decreasing world radii."""
from scale import *
import argparse
from scipy.interpolate import CubicSpline

WORK=ROOT/'.work'

# Keys in seconds, azimuth in turns, angle away from the sight axis in radians.
KEYS=[
    (0.,.531,1.10),(.82,.56,1.25),(1.8,.640,1.22),
    (3.3,.80,1.02),(4.5,.87,.82),(6.69,.955,1.12),(7.42,.969,1.06),
    (8.47,1.08,.67),(9.18,1.16,.98),(11.06,1.255,1.28),
    (13.55,1.405,1.24),(14.16,1.434,.89),(15.39,1.528,.52),
    (16.16,1.58,.44),(16.81,1.565,.29),(18.94,1.349,.95),(20.86,1.223,.69),
    (22.55,1.32,1.06),(24.01,1.416,.80),(25.21,1.53,1.10),
    (26.4,1.615,.94),(27.36,1.70,.69),(28.13,1.835,.74),
    (29.36,1.952,1.07),(30.19,1.85,1.25),(31.22,1.795,1.28),
    (32.23,1.80,1.24),(33.85,1.815,1.17),(34.55,1.89,.95),
    (35.10,2.025,.43),(35.61,2.13,.77),(36.33,2.18,.88),
    (37.75,2.28,.57),(39.27,2.56,.422),(40.16,2.649,.69),
    (41.32,2.77,1.07),(42.51,2.953,.69),(43.79,3.051,1.05),
    (45.61,3.252,1.31),(46.38,3.366,1.12),(48.,3.485,.82),
    (49.3,3.577,1.04),(50.45,3.634,1.21),(51.47,3.672,1.06),(52.32,3.717,.72),
    (53.15,3.812,.43),(54.,3.83,.54),(54.59,3.883,.63),(55.21,3.941,1.02),(56.4,4.047,.79),
    (57.1,4.126,.63),(58.27,4.32,.93),(59.2,4.405,1.09),
    (60.13,4.471,1.24),(61.,4.494,1.24),(62.65,4.518,1.12),(64.,4.531,1.10)]

def headings(theta,beta):
    dz=np.cos(beta)[...,None]
    dx=(np.sin(beta)*np.cos(theta))[...,None]
    dy=(np.sin(beta)*np.sin(theta))[...,None]
    return RIGHT*dx+UP*dy-AX*dz

def design(keys):
    t,th,b=np.asarray(keys).T
    knots=head(t)
    from scipy.ndimage import gaussian_filter1d
    u=np.linspace(knots[0],knots[-1],4097)
    def soft(x):
        rate=(x[-1]-x[0])/LAP
        # Smooth across the boundary of the orbit without blunting the tangent.
        y=x-rate*(knots-knots[0])
        y[-1]=y[0]
        raw=CubicSpline(knots,y,bc_type='periodic')(u[:-1])
        y=gaussian_filter1d(raw,.108/(u[1]-u[0]),mode='wrap')
        curve=CubicSpline(u,np.r_[y,y[0]],bc_type='periodic')
        return lambda r:curve(r)+rate*(r-knots[0])
    return soft(th*TAU),soft(b)

def check(angles):
    from sea import sight
    t=phase(np.arange(LENGTH*FPS+1)/FPS)
    z=zoom(t)
    u=head(t)
    a,b=angles
    r=2.**(z-u)
    dirs=headings(a(u),b(u))
    p=dirs*r[:,None]
    cams=[Camera(s) for s in t]
    uv=np.stack([f.project(x)[0] for x,f in zip(p,cams)])
    eyes=np.stack([f.eye for f in cams])
    depth,mask=np.stack([sight(x[None,:],level,f.eye,320) for x,level,f in zip(p,z,cams)])[:,:,0].T
    clearance=sight(eyes,z,EYE,0)[0]
    inside=depth/r
    v=norm(np.diff(uv,axis=0))*FPS
    assert np.all(np.diff(z)>0.) and np.all(np.diff(u)>0.)
    print('Magnification',2.**(z[-1]-z[0]),'minimum advance',np.min(np.diff(u)),'fastest',v.max(),'at',t[v.argmax()])
    print('Extent',uv.min(axis=0),uv.max(axis=0))
    def report(label,test):
        ids=np.where(test)[0]
        if len(ids):
            cuts=np.where(np.diff(ids)>1)[0]+1
            print(label,len(ids),[(round(float(t[g[0]]),2),round(float(t[g[-1]]),2)) for g in np.split(ids,cuts)])
    print('Minimum surface distances',inside.min(),clearance.min())
    report('Below ground',inside<.018)
    report('Hidden',mask<-.002)
    report('Margin',np.any(abs(uv)>[.47,.235],axis=1))
    report('Rapid',np.r_[v>.6,False])
    local=dirs*width(u)[:,None]
    tangent=normalize(np.gradient(local,u,axis=0))
    skew=norm(np.cross(tangent,normalize(eyes-p)))
    report('Cusp',skew<.25)
    assert np.min(mask)>-.002 and np.min(clearance)>.008
    assert np.max(abs(uv)/[.5,.28125])<.96
    return p

def cache(angles):
    a,b=angles
    u=head(0.)+np.arange(-4600,28401)*(LAP/24000)
    d=headings(a(u),b(u))
    assert np.max(np.abs(d[:-24000]-d[24000:]))<1.e-10
    WORK.mkdir(exist_ok=True)
    np.savez(WORK/'course.npz',u=u,d=d)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--curve-only',action='store_true',help='Supply the live cross sections without testing the camera on CUDA')
    args=parser.parse_args()
    angles=design(KEYS)
    if not args.curve_only:
        from sea import prepare
        prepare()
        check(angles)
    cache(angles)
