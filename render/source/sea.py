"""The CUDA ocean. A frame's fourth channel is axial depth in camera units."""
from scale import *
import ctypes as ct
import argparse
import time

WORK=ROOT/'.work'
gpu=ct.CDLL(str(WORK/'sea.so'))
gpu.prepare.argtypes=[ct.c_void_p,ct.c_void_p]
gpu.expose.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,ct.c_int,ct.c_void_p]
def prepare(axes=AXIS):
    table=np.ascontiguousarray(axes[:,:4],dtype='f')
    flow=np.ascontiguousarray(axes[:,4:],dtype='f')
    flow[:,3]=STOPS[:-1]
    assert table.shape==(150,4)
    gpu.prepare(table.ctypes.data,flow.ctypes.data)

gpu.sight.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p]
def sight(p,z,eye,steps=204):
    x=np.empty((*p.shape[:-1],4),'f')
    x[...,:3]=p
    x[...,3]=z
    out=np.empty((*p.shape[:-1],2),'f')
    e=np.asarray(eye,dtype='f',order='C')
    gpu.sight(x.ctypes.data,e.ctypes.data,p.size//3,steps,out.ctypes.data)
    return out[...,0],out[...,1]

def frame(cam,size,ss,style=13,steps=300,tip=(0.,0.,0.),pulse=0.,shutter=None):
    """Sample a physical lens, optionally at multiple times per exposure."""
    w=size
    h=size*9//16
    shots=[(cam,tip,pulse)]
    if shutter:shots.extend(shutter)
    passes=max(1,len(shots)-1)
    assert math.gcd(passes,3)==1 and ss>=passes
    a=np.zeros((len(shots),72),'f')
    for i,(c,p,v) in enumerate(shots):
        rings=getattr(c,'rings',[])
        data=[*c.eye,*c.aim,c.fov,c.level,c.t,c.aperture,c.focal_depth,.38,
              c.under,style,steps,*p,v,*getattr(c,'cue',np.zeros(9)),len(rings),
              *[x for ring in rings for x in ring]]
        a[i,:len(data)]=data
        a[i,-1]=passes
    out=np.empty((h,w,4),'f')
    gpu.expose(a.ctypes.data,w,h,ss,out.ctypes.data)
    return out

def moment(t):
    from drift import Film
    from signals import signal
    from echo import echo
    f=Film(t)
    signal(f,drawing=False)
    echo(f,drawing=False)
    return f.cam,f.hero,f.light

def photograph(seconds,size=3840,samples=80,fps=FPS,angle=176.,passes=8):
    def take(sec):
        return moment(phase(sec%LENGTH))
    cam,tip,light=take(seconds)
    times=None
    if angle>0 and passes>1:
        times=[take(seconds+angle/(360.*fps)*((j+.5)/passes-.5)) for j in range(passes)]
    return frame(cam,size,samples,13,328,tip,light,times)

def save_png(out,path):
    import OpenImageIO as oiio
    p=oiio.ImageOutput.create(str(path))
    spec=oiio.ImageSpec(out.shape[1],out.shape[0],3,oiio.UINT8)
    spec.attribute('png:compressionLevel',2)
    assert p.open(str(path),spec)
    assert p.write_image(np.clip(out[:,:,:3]*255.+.5,0.,255.).astype('uint8'))
    p.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder')
    parser.add_argument('--times',nargs='+',type=float)
    parser.add_argument('--width',type=int,default=800)
    parser.add_argument('--ss',type=int,default=4)
    parser.add_argument('--aperture',type=float,default=.012)
    parser.add_argument('--style',type=int,default=7)
    parser.add_argument('--steps',type=int,default=280)
    parser.add_argument('--depth',action='store_true')
    args=parser.parse_args()
    prepare()
    out=(ROOT/args.folder).resolve()
    out.mkdir(exist_ok=True,parents=True)
    for k,t in enumerate(args.times or list(range(0,int(LAST),2))):
        cam=Camera(t)
        cam.aperture=args.aperture
        start=time.perf_counter()
        q=frame(cam,args.width,args.ss,args.style,args.steps)
        wall=time.perf_counter()-start
        print(f'{k:3d} {t:5.2f}s {wall*1000:6.1f} ms  3D depth {np.percentile(q[:,:,3],[.2,25,50,75]).round(3)}',flush=True)
        save_png(q,out/f'{k:04d}.png')
        if args.depth:np.save(out/f'z{k:04d}',q[:,:,3])
