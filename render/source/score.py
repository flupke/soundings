"""An original circular score for Soundings. No samples or instruments are required."""
import math
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR=48000
from scale import LENGTH, clock
N=SR*LENGTH
PI=np.pi
rng=np.random.default_rng(411)
direct=np.zeros((N,2))
send=np.zeros_like(direct)
def seconds(d):
    return np.arange(round(d*SR))/SR

def ease(a):
    t=np.clip(a,0.,1.)
    return t*t*(3.-2*t)

def tone(k):
    return 440*2**((k-69)/12)

def add(at,x,pan,level,ambience=.55):
    idx=round(at*SR)%N
    p=np.asarray(pan)
    ang=(1+p)*PI/4
    pair=np.stack((x*np.cos(ang),x*np.sin(ang)),axis=1)*level
    stop=min(N-idx,len(x))
    for buffer,mul in [(direct,1.),(send,ambience)]:
        buffer[idx:idx+stop]+=pair[:stop]*mul
        if stop<len(x):buffer[:len(x)-stop]+=pair[stop:]*mul

def band(t,lo,hi):
    poles=signal.butter(2,[lo,hi],fs=SR,output='sos',btype='bandpass')
    s=signal.sosfilt(poles,rng.normal(size=len(t)))
    return s/s.std().clip(1.e-6)

def bell(at,key,gain,pan=0.,size=1.,depth=.88,release=None,motion=None):
    f=tone(key)
    t=seconds(4.6*size)
    u=t/size
    y=np.zeros_like(t)
    for partial,level,rate in [(1,.84,1.3),(2.003,.25,2.1),(2.986,.12,3.8),(4.17,.064,6.6),(5.79,.035,11),(8.13,.027,23)]:
        if f*partial>12000:break
        phase=2*PI*f*partial*(t-.00022*np.exp(-56*u))
        y+=level*np.cos(phase+rng.uniform(-.27,.27))*np.exp(-u*rate)
    y+=.16*np.cos(2*PI*f*1.004*t)*np.exp(-1.78*u)
    y+=.046*band(t,900,6100)*np.exp(-u*47.)
    if release is not None:
        # Keep the first pitch resonating softly under the second. Its
        # beating partial used to swell just as the upper note arrived.
        y*=1.-.73*ease((t/release-.42)/.51)
    if motion:
        duration,target=motion
        pan=pan+(target-pan)*ease(t/duration)
    add(at,y*ease(u/.009)*ease((4.6-u)/.2),pan,gain,depth)

def current(start,peak,end,gain,pan,lo,hi,arc=.15):
    t=seconds(end-start)
    a=peak-start
    h=ease(t/a)*ease((end-start-t)/(end-peak))
    for j in [-1,1]:
        tint=band(t,lo,hi)+.33*band(t,hi,hi*2.7)
        drift=.78+.09*np.sin(3*t+j)+.13*np.sin(8.81*t+2.7*j)
        add(start,h*tint*drift,np.clip(pan+j*.29+arc*np.sin(t),-.96,.96),gain,.31)

def bow(at,d,key,level,pan,high=.48,swim=.18):
    t=seconds(d)
    f=tone(key)
    y=np.zeros_like(t)
    for n,volume,split in [(1,.73,-1),(1,.48,1),(2,.26,1),(3,.13,-1),(4,.05,1),(5,.03,1)]:
        phase=rng.random()*2*PI
        drift=(1+split*.0013)*t+.00041*np.sin(.91*t+phase)+.000053*np.cos(5.2*t+phase)
        vib=.8+.14*np.sin(2.15*t+phase)+.06*np.cos(6.7*t)
        y+=volume*vib*np.sin(2*PI*n*f*drift+phase)*(high if n>1 else 1.)
    y+=.036*band(t,f*.88,3.5*f)
    env=ease(t/(d*.42))*ease((d-t)/(d*.5))
    add(at,y*env,pan+swim*np.sin(t*.64),level,.44)

def swell(at,key,gain):
    t=seconds(4.6)
    f=tone(key)
    note=np.sin(2*PI*f*(t-.040*np.exp(-4.68*t)))
    note+=.22*np.sin(2*PI*2*f*t)*np.exp(-t*1.8)
    add(at,note*ease(t/.18)*np.exp(-1.24*t)*ease((4.6-t)/.8),0.,gain,.17)

def whisper(at,key,amplitude,pan,muted=False,answer=False):
    """The pressure wave at the front of a note, with a much shorter tail."""
    t=seconds(.65 if not muted else .49)
    f=tone(key)
    up=-1 if answer else 1
    attack=t+.0068*up*np.exp(-78*t)
    y=(.53*np.sin(2*PI*f*attack)+.17*np.sin(2*PI*2.013*f*attack))
    y+=.069*band(t,620,1750)+.17*band(t,1340,3800)*np.exp(-84*t)
    amplitude*=.57 if muted else 1.
    add(at-.006,y*amplitude*ease(t/.003)*np.exp(-10*t)*ease((t[-1]-t)/.12),
        pan+.046*np.sin(17*t),1.,.51)

def reed(at,d,key,level,pan):
    """A resonant paper stroke, with a slightly faster moving overtone."""
    t=seconds(d)
    f=tone(key)
    env=ease(t/(d*.16))*ease((d-t)/(.65*d))
    phi=t+.00071*np.sin(3*t+.57)+.00031*np.sin(8.7*t)
    y=.68*np.sin(2*PI*f*phi)+.21*np.sin(2*PI*2*f*phi)
    y+=.15*np.sin(2*PI*3.003*f*phi)*(.55+.35*np.sin(7.7*t))
    y+=.051*band(t,1.58*f,3.8*f)
    add(at,env*y,pan+.12*np.sin(1.7*t),level,.88)

# A continuous four-octave descent, exactly one octave per thousandfold
# magnification. Every partial disappears outside the same register.
def soundings():
    import scale
    knots=np.arange(0,LENGTH+1/100.,1/100.)
    beat=scale.phase(knots)
    depth=4.*(scale.zoom(beat)-scale.START)/scale.LAP
    sec=seconds(LENGTH)
    q=np.interp(sec,knots,depth)
    phi=np.cumsum(2.**(-q))/SR
    bed=(.33+.67*ease((sec-3)/10.))*ease((30.94-sec)/3.2)
    bed+=ease((sec-35.1)/3.4)*(.85-.52*ease((sec-55.)/15.))
    for k in range(-1,9):
        f=tone(38)*2.**k
        wi=np.exp(-.5*((k-q-.65)/.874)**2)
        c=f*phi
        # The phase of every octave continues from its predecessor at the seam.
        shift=math.floor(c[-1]+.5)-c[-1]
        y=np.sin(2*PI*(c+shift*sec/LENGTH))*.74
        y+=.23*np.sin(4*PI*(c+shift*sec/LENGTH))
        add(0.,y*wi*bed,.13*np.cos(6*PI*sec/LENGTH),.029,.19)

def strokes():
    """Short bursts of fibre moving with the thread in the stereo field."""
    import scale
    route=np.load(Path(__file__).parent.parent/'.work'/'course.npz')
    t=np.arange(0,LENGTH+1./30,1./30)
    stage=scale.phase(t)
    z=scale.zoom(stage)
    u=scale.head(stage)
    tip=np.stack([np.interp(u,route['u'],q) for q in route['d'].T],axis=-1)*2.**(z-u)[:,None]
    proj=np.stack([scale.Camera(a).project(p)[0] for a,p in zip(stage,tip)])
    speed=np.linalg.norm(np.gradient(proj,axis=0),axis=-1)*30.
    for i in range(510):
        start=rng.uniform(0.,LENGTH)
        amount=float(np.interp(start,t,speed))
        if 30.15<start<35.5:continue
        d=rng.uniform(.048,.36)
        h=seconds(d)
        bright=1.-.69*ease((start-18.)/6.)*ease((63.-start)/7.)
        pan=np.clip(np.interp(start,t,proj[:,0])*1.9+rng.normal()*.13,-.87,.87)
        src=band(h,630,3810)+.42*band(h,4090,7810)
        dry=(.38+.62*rng.random())*(.28+amount*6.27)
        add(start,src*ease(h/(.04*d))*ease(1.-h/d),pan,.0051*bright*dry,.13)

def ringing():
    # The eight arm response. Each voice sends the same contour to a
    # smaller register, in a different location in the stereo image.
    for index,key in enumerate([62,69,76,78,81,85,88,90]):
        rank=math.sin(index*.75*PI)
        at=35.1+.14+.095*rank+.179*index
        pan=.57*math.cos(.25*PI*index)
        for k,r in enumerate([0.,.16,.239,.31,.405,.542]):
            volume=.044*(.81**index)*(.61**k)
            start=clock(at+r*.83)
            bell(start,min(key+k*2,98),volume,pan*(1.-.063*k),.86-.059*k,.93)

def currents():
    # A thin sparkling band behind the new school, with space for the red tip.
    for i in range(190):
        when=rng.uniform(37.39,48.91)
        amp=.013*rng.uniform(.31,1.)*ease((when-37.39)/2)*ease((48.91-when)/2.)
        key=int(rng.choice([69,71,74,76,81,83,86,88,90,93]))
        pan=.74*math.sin(1.46*when)+.13*rng.uniform(-1.,1.)
        whisper(clock(when),key,amp,pan,muted=(i%2==0),answer=(i%4==0))
        if i%7==0:
            bell(clock(when),key,amp*.72,pan,.41,.69)

def after_contact():
    # Physical seconds after the first touch. Keep the final D open across
    # the loop so the returning brush is audible before the first note.
    for a,d,key,level,pan in [
        (32.6,4.7,45,.05,-.36),(34.12,10.,38,.146,.1),(34.65,7.9,50,.086,-.36),
        (35.,7.1,57,.069,.32),(35.4,6.4,66,.043,-.27),(36.1,8.4,62,.041,.5),
        (36.65,8.5,73,.029,-.49),(39.,9.2,45,.072,.15),(41.,7.1,52,.045,-.21),
        (42.,6.61,64,.027,.41),(43.7,8.,35,.13,.0),(45.55,7.,50,.055,-.29),
        (45.84,7.91,59,.039,.41),(47.96,9.,66,.027,-.64),(48.91,8.66,57,.043,.13),
        (50.72,6.71,31,.112,-.03),(51.16,7.47,50,.057,-.36),(52.33,5.23,62,.031,.51),
        (54.21,6.93,57,.044,-.31),(55.46,7.78,35,.081,.13),(55.83,6.36,66,.037,.47),
        (57.11,8.01,52,.036,-.32),(58.41,6.94,40,.068,-.19),(60.41,6.24,64,.03,.35),
        (61.02,6.86,59,.033,.29),(61.64,8.74,33,.096,.06),(63.14,6.85,45,.048,-.51),
        (64.42,6.74,57,.029,.26),(66.11,6.92,50,.052,-.19),(68.39,7.91,62,.018,.56)]:
        bow(a,d,key,level,pan)
    for at,d,key,level,pan in [
        (5.8,2.4,57,.017,-.12),(11.3,4.1,54,.034,.42),(14.6,4.1,52,.031,-.28),
        (17.7,3.8,59,.022,.49),(21.,5.8,57,.045,-.19),(25.6,4.1,62,.035,.23),
        (33.95,1.23,45,.021,.08),(36.01,4.6,69,.044,-.35),(38.21,4.5,66,.041,.36),
        (41.81,4.6,64,.038,-.32),(45.07,6.33,62,.032,.31),(47.11,4.2,59,.025,-.18),
        (50.87,5.14,59,.03,.13),(54.78,6.,57,.032,-.21),(59.,4.51,55,.026,.29),
        (62.73,5.12,57,.017,.24),(65.27,5.34,52,.019,-.38)]:
        reed(at,d,key,level,pan)

# Low currents, with air left between the entries.
for at,d,key,level,pan in [
    (-3.1,10.6,38,.103,-.08),(-.7,7.2,57,.048,.31),(1.6,6.8,45,.069,.17),
    (4.4,5.9,52,.042,-.49),(7.7,8.5,35,.118,.09),(9.7,7.2,50,.072,-.2),
    (10.,11.,57,.049,.35),(12.,7.,42,.068,.38),(14.6,7.6,40,.088,-.21),
    (15.8,8.7,47,.061,.17),(17.,6.1,59,.042,-.25),(18.2,10.,33,.125,-.04),
    (21.,8.,52,.084,-.12),(21.5,8.2,57,.049,.35),(23.55,7.6,40,.08,.2),
    (25.,5.8,50,.053,-.32),(26.,5.17,64,.041,-.44),(26.6,4.62,69,.034,.45)]:
    bow(at,d,key,level,pan)
after_contact()

for a,b,c,g,x in [(-1.,1.4,4.2,.006,.12),(.6,4.6,8.1,.014,-.23),(5.8,7.1,8.9,.005,.5),
                   (8.5,11.1,14.7,.009,.36),(11.8,14.6,17.1,.017,-.31),(15.2,17.4,19.5,.008,.38),
                   (18.2,20.72,24.,.009,-.15),(20.2,24.5,28.7,.014,.19),(24.8,30.18,30.93,.017,-.15),
                   (27.2,30.36,31.18,.024,.1),(33.2,35.28,38.52,.012,.02),(36.7,38.88,44.22,.014,-.09),
                   (39.65,43.53,47.13,.009,.29),(43.61,45.71,47.89,.008,-.25),
                   (45.1,47.4,49.5,.008,.24),(47.7,51.58,53.79,.019,-.36),
                   (52.54,54.8,56.21,.009,.21),(53.1,55.01,58.17,.012,-.39),
                   (56.,58.99,60.87,.014,.3),(60.58,62.12,66.,.013,-.13),
                   (63.45,64.9,68.12,.011,-.36),(66.89,68.6,71.12,.006,.11)]:
    current(a,b,c,g,x,97,910)
    current(a+.1,b,c,g*.29,-x,1200,4360)

# Each call rises a fifth. Its answer inverts the interval.
seconds_by_call={6.69:7.42,13.55:14.16,32.23:33.07,45.61:46.38,50.45:51.18,54.59:55.32}
# Follow the small strokes across the gap. After the encounter the
# explorer sings the invitation, so the stereo direction reverses.
travel={32.23:(.63,.36),33.07:(.69,.41),33.85:(.58,-.38),34.55:(.47,0.),
        45.61:(.68,.37),46.38:(.69,.41),47.23:(.56,-.27)}
for a,k,g,p,s in [(.29,57,.104,-.27,1.1),(1.13,64,.074,-.08,1.19),
    (3.86,62,.066,.31,1.38),(6.69,81,.106,-.25,.84),(7.42,88,.079,-.18,.73),
    (8.47,76,.097,.34,.86),(9.18,69,.141,.24,1.35),
    (11.06,59,.16,.2,1.45),(12.32,66,.07,.45,.87),
    (13.55,81,.068,-.21,.86),(14.16,88,.063,-.4,.64),
    (15.39,76,.066,-.15,.84),(16.81,64,.123,.14,1.38),
    (18.94,71,.091,-.16,.85),(20.86,69,.095,.33,.94),(22.55,76,.09,-.24,.75),
    (24.01,78,.081,-.46,.63),(25.21,81,.067,.4,.55),(26.4,83,.056,.28,.61),
    (27.36,85,.045,-.31,.59),(28.13,88,.053,.33,.48),
    (28.8,90,.037,-.49,.47),(29.36,93,.03,.44,.47),(29.83,95,.022,-.36,.42),
    (32.23,81,.079,-.47,.94),(33.07,88,.069,-.34,.71),(33.85,76,.069,.42,.68),
    (34.55,69,.087,.12,.87),(35.10,62,.165,0.,1.55),(35.12,50,.136,0.,1.72),
    (35.61,69,.076,-.26,1.31),(36.33,78,.094,.36,1.45),
    (37.75,81,.081,-.23,1.23),(39.27,88,.066,.32,.82),
    (40.16,73,.087,-.31,1.27),(41.32,69,.103,.08,1.56),
    (43.79,64,.081,.32,1.18),(45.61,81,.106,-.26,.84),(46.38,88,.079,-.11,.73),
    (47.23,76,.097,.23,.86),(47.96,69,.136,.11,1.35),
    (49.3,62,.074,-.46,1.27),(50.45,81,.091,-.16,.83),(51.18,88,.057,.14,.77),
    (52.32,76,.071,.32,.89),(53.15,71,.079,-.37,.93),
    (54.59,81,.066,.16,.87),(55.32,88,.052,.11,.73),
    (56.4,76,.057,.26,.92),(57.1,69,.082,.08,1.11),
    (58.27,64,.059,-.22,.96),(59.2,57,.082,-.39,1.23),
    (60.13,52,.072,.04,1.31),(62.65,62,.043,-.49,1.2)]:
    at=clock(a)
    release=clock(seconds_by_call[a])-at if a in seconds_by_call else None
    if a in seconds_by_call.values():g*=1.13
    if a==33.07:release=clock(33.85)-at
    motion=None
    if a in travel:
        d,pos=travel[a]
        motion=clock(a+d)-at,pos
    bell(at,k,g,p,s,depth=.46 if release else .88,release=release,motion=motion)
    if a<35.12 or a>44.:
        whisper(at,k+12,(.21 if a==33.85 else .37)*g,p,muted=(k>=84),answer=(k in [69,76]))

for at,key,g in [(1.2,38,.1),(11.,35,.13),(16.7,40,.1),(22.8,33,.121),(30.19,26,.219),(35.05,26,.28),(39.2,38,.101),(44.23,31,.117),(47.96,31,.129),(50.45,35,.106),(54.59,28,.14),(58.27,33,.074)]:
    swell(clock(at),key,g)

def cascade(start,level,side):
    if level>=4:return
    for j,path in enumerate([.63,1.49,2.32]):
        when=start+path/3.12*.83**level
        pan=side*(.14+.15*level)+.16*sinus(j+when)
        key=[74,81,86,90,93,97][j+level]
        bell(when,key,.022*(.49**level),pan,.41,.92)
        cascade(when,level+1,-side if j==0 else side)

sinus=math.sin
cascade(35.1,0,1)
cascade(36.67,0,-1)
cascade(39.24,0,1)
cascade(clock(45.61),1,-1)
cascade(clock(47.96),1,1)
cascade(clock(54.59),1,-1)
ringing()
currents()
strokes()
soundings()

# Wrap both direct sounds and room tails so a loop never chops a note.
def room(channel):
    t=seconds(6.6)
    ir=(band(t,270,4400)+band(t,100,900))*.3*np.exp(-t*1.37)*ease((t-.03)/.062)
    ir*=.48/np.linalg.norm(ir)
    for sec in [.069,.091,.164,.272,.421,.731,.875]:
        ir[round((sec+.011*channel)*SR)]+=.17*np.exp(-sec*1.4)*(-1)**channel
    field=send[:,channel]+.46*send[:,1-channel]
    out=signal.fftconvolve(field,ir)
    out[:len(ir)-1]+=out[N:]
    return out[:N]

out=direct+np.column_stack([room(0),room(1)])
out=signal.sosfilt(signal.butter(2,26,fs=SR,btype='high',output='sos'),np.vstack((out[-SR:],out)),axis=0)[SR:]
silence=1.-.96*ease((seconds(LENGTH)-30.47)/.75)*ease((32.24-seconds(LENGTH))/.86)
out*=silence[:,None]
# Smooth saturation leaves the waveform continuous at the splice.
out=np.tanh(out*1.72)/1.72
peak=np.abs(out).max()
print('Unscaled peak',peak,'crest',20*np.log10(peak/np.std(out)))
dest=Path(__file__).parent.parent/'.work'
wavfile.write(str(dest.parent/'Score.wav'),SR,(.77*out/peak).astype('f'))
# A separate brief completion signal. Nothing plays during a build.
direct.fill(0.)
send.fill(0.)
for sec,key,pan,level in [(0.,74,-.17,.46),(.37,81,.21,.33),(.83,78,-.19,.25),(1.11,86,.12,.19),(1.13,74,.04,.18)]:
    bell(sec,key,level,pan,.83)
alert=direct[:round(3.82*SR)]
alert*=ease(np.linspace(4.,0.,len(alert)))[:,None]
wavfile.write(str(dest/'chime.wav'),SR,(alert*23000./np.max(np.abs(alert))).astype('<i2'))
