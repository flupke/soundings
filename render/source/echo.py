"""Visible fronts of the voices. Each propagates in the space of its birth."""
from drift import *
import signals

# A falling fifth from the thread answers a rising fifth from the ink.
# A little pulse at the end calls the next thread down. A change of register
# uses a wider wave speed rather than an edit or a move of the lens.
INVITATION=[
    (6.69,.32,1.),(7.42,.32,.82),(13.55,.39,.87),(14.16,.41,.69),
    (18.94,.37,.96),(22.55,.39,1.),(24.01,.36,.91),(25.21,.40,.74),
    (26.4,.33,.79),(27.36,.41,.74),(28.13,.37,.62),(28.80,.41,.57),
    (29.36,.37,.41),(29.83,.34,.31),(32.23,.19,.63),(33.07,.19,.53),(47.23,.25,.71),(47.96,.28,.8)]
REPLY=[
    (8.47,.37,1.),(9.18,.37,.87),(15.39,.38,1.),(16.81,.36,.69),
    (20.86,.42,1.),(33.85,.21,.53),(34.55,.21,.72),
    (35.10,.64,.98),(36.33,.56,.64),(39.27,.41,.67),
    (41.32,.37,.82),(43.79,.36,.86),(45.61,.39,1.),(46.38,.39,.89),
    (50.45,.34,1.),(51.18,.34,.91),(54.59,.48,.88),(55.32,.48,.81)]

def strike(f,when,speed,gain,answer,drawing):
    age=f.t-when
    if age<0. or age>=2.12:return
    exp=2.**(f.z-zoom(when))
    u=head(when) if answer else signals.source(when)
    origin=course.at(u,f.z)
    radius=(age+.28*age*age)*speed
    amp=gain*ramp(0.,.079,age)*ramp(2.12,.78,age)
    red=(answer and when<35.) or (not answer and when>40.)
    f.cam.rings.append([*origin,1./exp,radius,amp,float(red)])
    if not drawing:return
    # Off-axis slivers of the wavefront, with gaps in the brush.
    # Kept short so we see it through the current instead of a graphic overlay.
    fading=amp*ramp(1.48,.29,age)
    if fading<.02:return
    phi=(.16 if answer else -.32)+.097*math.sin(when*.90)
    axis=normalize(UP*math.cos(phi)+RIGHT*math.sin(phi))
    side=normalize(np.cross(axis,AX))
    perp=normalize(.54*axis+.84*AX)
    cen=origin
    pigment=3 if red else 5
    major=when in (6.69,13.55,32.23,45.61,50.45,54.59)
    for k in range(3 if major else 2):
        amt=.046 if k==1 else 0.
        high=.9 if k==0 else .44
        offset=k*2.7+.23*math.sin(when)
        base=radius*exp*(1.-amt)
        samples=f.grid(170)
        theta=TAU*(samples*(.85 if k==0 else .48)+.22*age)+offset
        p=cen+base*(np.cos(theta)[:,None]*side+np.sin(theta)[:,None]*perp)
        life=(np.sin(samples*PI)**.63)*(.64+.36*np.sin(theta*3.1+4.*age))
        w=exp*(.00097+.00028*k)*life
        f.ink(p,w*(2.4 if major else 1.8),fading*high*life*.57,2 if red else 12,45,2)
        f.ink(p,w,fading*high*(.56+.44*life),pigment,46,2)
        if k==0:
            f.ink(p,w*.43,fading*life*.82,4,47,2)

def echo(f,drawing=True):
    f.cam.rings=[]
    for group,answer in ((INVITATION,False),(REPLY,True)):
        for when,speed,gain in group:
            strike(f,when,speed,gain,answer,drawing)
    f.cam.rings=f.cam.rings[-6:]
