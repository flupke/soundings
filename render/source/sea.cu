// Implicit ink. The renderer is called through the small C API at the end.
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>

#include <string>
#include <algorithm>
#include <filesystem>
#include <cstdint>
#include <chrono>
#define gpu(call) do { auto err=call; if(err!=cudaSuccess){fprintf(stderr,"CUDA failed at %d: %s\n", __LINE__,cudaGetErrorString(err)); exit(1);} } while(0)
#define H __host__ __device__ __forceinline__
#define D __device__ __forceinline__

constexpr float TAU=6.28318530718f;
struct V {
    float x,y,z;
    H V():x(0),y(0),z(0){}
    H V(float a):x(a),y(a),z(a){}
    H V(float a,float b,float c):x(a),y(b),z(c){}
    H V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
    H V operator*(float b)const{return {x*b,y*b,z*b};}
    H V operator/(float b)const{return *this*(1.f/b);}
    H V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    H V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    H V operator-()const{return {-x,-y,-z};}
    H V& operator+=(V b){return *this=*this+b;}
    H V& operator*=(float b){return *this=*this*b;}
    H float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    H V cross(V b)const{return V(y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x);}
    H float sq()const{return dot(*this);}
    H float len()const{return sqrtf(sq());}
    H V unit()const{return *this/fmaxf(1.e-12f,len());}
    H V ab()const{return {fabsf(x),fabsf(y),fabsf(z)};}
    H V mn(V b)const{return {fminf(x,b.x),fminf(y,b.y),fminf(z,b.z)};}
    H V mx(V b)const{return {fmaxf(x,b.x),fmaxf(y,b.y),fmaxf(z,b.z)};}
};
H float sat(float x){return fminf(1.f,fmaxf(0.f,x));}
H float smooth(float x){x=sat(x);return x*x*(3.f-2.f*x);}
H float ease(float a,float b,float x){return smooth((x-a)/(b-a));}
H float mix(float a,float b,float x){return a+(b-a)*x;}
H V mix(V a,V b,float x){return a+(b-a)*x;}
H float len(float a,float b){return sqrtf(a*a+b*b);}
H void rot(float& x,float& y,float a){float u=cosf(a),v=sinf(a),q=u*x-v*y;y=v*x+u*y;x=q;}
H float fract(float a){return a-floorf(a);}
H float cell(float a){return 2.f*fract(.5f*a+.5f)-1.f;}
H float sq(float x){return x*x;}
H float line(float x,float w){return expf(-sq((x-roundf(x))/w));}

struct Strike{
    V focus;
    float inv,radius,energy,red;
};
struct Shot{
  V eye,aim;
  float lens,time,seconds,aperture,focus,tilt;
  float night;
  int style,steps;
  V tip;
  float pulse;
  V star,origin;
  float call,bloom,wave;
  int begin;
  int rings;
  Strike echo[6];
  V bend,ink;
  float rise;
};
struct Field{float r, pigment, vein, mask;};
constexpr int N=150;
struct Orbit{float4 axes[N];};
__constant__ Orbit orbit;
__constant__ Orbit eddies;
__constant__ Orbit quadratic;
__constant__ Orbit fibres;
// Expand the tiny ancestors together to second order. Their combined
// quadratic part has the same vector form as the square in the main loop.
D void address(Shot &s){
    int lo=0,hi=N-1;
    while(hi>lo+1){
        int j=(lo+hi)>>1;
        if(eddies.axes[j].w<s.time-12.5f)lo=j; else hi=j;
    }
    float4 b=quadratic.axes[lo],c=fibres.axes[lo];
    s.bend=V(b.x,b.y,b.z);
    s.ink=V(c.x,c.y,c.z);
    s.rise=c.w;
    s.begin=lo;
    s.time-=eddies.axes[lo].w;
}
// A radius-preserving twist about the axis of this level. At the pole its
// differential is identity. It therefore changes the folds without altering
// the measured magnification. Its inverse is the same twist with sign reversed.
D V curl(V p,V a,int i,float &dr){
    float r2=p.sq();
    float4 flow=eddies.axes[i];
    float h=r2/(flow.y+r2);
    V b=a.cross(p);
    float angle=h*flow.x;
    float m=fabsf(flow.x)*h*(1.f-h)*flow.z;
    dr*=sqrtf(1.f+m*m)+m;
    return p+b*sinf(angle)+a.cross(b)*(1.f-cosf(angle));
}
D float map(V p,const Shot&s){
    float dr=exp2f(-s.time);
    p*=dr;
    float shift=1.f+2.f*p.dot(s.bend);
    dr*=shift;
    p=p*shift-s.bend*p.sq();
    float r2=p.sq();
    for(int i=s.begin;i<N;i++){
        if(r2>36.f)break;
        float4 o=orbit.axes[i];
        V a(o.x,o.y,o.z);
        float q=p.dot(a);
        float k=o.w;
        float r=fmaxf(1.e-10f,r2+q*k+k*k*.25f);
        dr*=2.f*sqrtf(r);
        p=curl(p*(k+2.f*q)-a*r2,a,i,dr);
        r2=p.sq();
    }
    if(r2<=36.f)return 0.f;
    float r=sqrtf(r2);
    return .55f*r*logf(r)/fmaxf(1.e-15f,dr);
}
D V normal(V p,float d,const Shot& s){
    V g;
    #pragma unroll 1
    for(int j=0;j<4;j++){
        V dir=V((j&1)?1:-1,(j&2)?1:-1,(j==0||j==3)?1:-1);
        g+=dir*map(p+dir*d,s);
    }
    return g.unit();
}
D float ao(V p,V n,float eps,const Shot& s){
    float a=0,ws=0;
    for(int j=0;j<6;j++){
        float r=eps*3.f*exp2f(1.45f*j);
        float w=1.f/(1.f+1.5f*r);
        float d=map(p+n*r,s);
        a+=sat(d/r)*w;
        ws+=w;
    }
    return a/ws;
}
D void brush(V p,const Shot&s,float &u,float&v,float&w){
    p*=exp2f(-s.time);
    float gain=1.f,v0=p.dot(s.ink),v1=p.z*s.rise,v2=p.x*s.ink.y-p.y*s.ink.x;
    p=p*(1.f+2.f*p.dot(s.bend))-s.bend*p.sq();
    float r2=p.sq();
    for(int i=s.begin;i<N;i++){
        if(r2>8.f||gain<.003f)break;
        float4 o=orbit.axes[i];
        V a(o.x,o.y,o.z);
        float q=p.dot(a);
        float k=o.w;
        float h=1.f/(1.f+3.1f*r2);
        float amount=gain*h;
        v0+=q*amount;
        v1+=p.z*amount;
        v2+=(p.x*a.y-p.y*a.x)*amount;
        gain*=1.f/(1.f+1.35f*r2);
        float ignore=1.f;
        p=curl(p*(k+2.f*q)-a*r2,a,i,ignore);
        r2=p.sq();
    }
    u=v0;v=v1;w=v2;
}
D float shadow(V p,V light,float eps,const Shot &s){
    float m=1.f,t=eps*6.f;
    for(int j=0;j<28&&t<1.6f;j++){
        float r=map(p+light*t,s);
        m=fminf(m,5.6f*r/t);
        if(m<.01f)break;
        t+=fmaxf(r*.90f,t*.085f);
    }
    return sat(m);
}
D float beam(V eye,V ray,float t,V p,float size){
    V to=p-eye;
    float along=to.dot(ray);
    float d=(to-ray*along).len();
    float halo=expf(-4.f*d/size);
    float core=expf(-sq(14.f*d/size));
    return (halo+.4f*core)*ease(along-.07f,along,t);
}
D V pulse(V eye,V ray,float t,const Shot &s){
    V warm(1.f,.474f,.104f);
    V red(.88f,.11f,.023f);
    V col=warm*(s.call*.70f*beam(eye,ray,t,s.star,.097f));
    col+=red*(s.pulse*.55f*beam(eye,ray,t,s.tip,.084f));
    if(s.bloom>0.f){
        col+=V(1.0f,.65f,.24f)*(.76f*s.bloom*beam(eye,ray,t,s.origin,.34f));
    }
    return col;
}
// The volume is struck like a membrane. A sound travels in the coordinates
// of its source, so a far-away ripple subtends a smaller angle than a near one.
struct Answer{float wash,edge,thin,red;};
D Answer answer(V p,const Shot&s){
    Answer r={};
    for(int i=0;i<s.rings;i++){
        Strike a=s.echo[i];
        V v=(p-a.focus)*a.inv;
        float d=v.len();
        float rough=.006f*sinf(v.x*33.f+v.z*3.f)*cosf(v.y*29.f)
                   +.007f*cosf(v.y*13.f+v.z*27.f);
        float offset=d+rough-a.radius;
        float fade=a.energy;
        float spot=expf(-sq(offset/(.008f+.007f*d)));
        float tail=expf(-sq((offset+.042f)/(.074f+.038f*d)));
        float thin=tail*line(offset*67.f+.35f*sinf(9.f*v.z),.067f);
        float broad=expf(-sq((offset+.135f)/(.174f+.09f*d)));
        r.wash+=fade*(.79f*broad+.21f*tail);
        r.edge+=fade*(spot+.18f*tail);
        r.thin+=fade*(.67f*thin+.48f*line(offset*39.f,.12f)*tail);
        r.red+=a.red*fade*(tail+spot);
    }
    return r;
}
D V sounding(V p,V ray,float u,float v,float w,const Shot&s,float tide,float glass,float view,float occ){
    // During a sounding the front face becomes a translucent stack of
    // etched sections. Sample the warped volume behind the true ray hit.
    V light(0.f);
    float radius=fmaxf(p.len(),.024f);
    float transmit=.92f;
    float pos=0.f;
    float time=s.seconds;
    for(int i=0;i<7;i++){
        if(i>0){
            pos+=.022f+.009f*i;
            brush(p+ray*(pos*radius),s,u,v,w);
        }
        float t=cosf(w*7.7f+v*8.6f);
        float shear=.7f*cosf(v*4.f+w*6.f)+w*13.f;
        float flow=26.f*u+5.9f*v+shear;
        float arc=19.f*w-6.64f*u+4.f*cosf(v*5.7f)+t;
        float dash=.45f+.55f*powf(.5f+.5f*cosf(13.f*arc+time*3.f),4.f);
        float ribbon=line(flow,.032f+.018f*t);
        float rim=line(flow*.33333f-.667f,.046f);
        float root=line(arc-.2f*cosf(19.f*w),.065f);
        float pip=powf(.5f+.5f*sinf(19.f*arc+6.f*time+1.6f*flow),11.f);
        float cell=powf(.5f+.5f*cosf(6.283f*(flow+.13f*sinf(11.f*v))),3.f);
        float spark=cell*root*pip;
        V a=mix(V(.20f,.52f,.68f),V(.3f,.93f,.94f),tide);
        V b=mix(V(.66f,.92f,.96f),V(1.f,.68f,.21f),tide);
        V c=a*(.8f*ribbon*dash+.074f*rim+.26f*root*line(flow+arc,.12f));
        c+=b*(1.35f*rim*ribbon+.086f*cell*root+2.6f*spark);
        light+=c*transmit;
        transmit*=.83f*(1.f-.38f*cell);
    }
    return light*(.36f+occ*.65f)+V(.046f,.18f,.31f)*(.18f+.36f*(1.f-view));
}
// The last signal spreads through the fibres from one fixed point, exposing
// the paper at the next scale. Evaluate the stain in its original units.
D float soak(V p,const Shot&s,float &wet){
    wet=0.f;
    float age=s.seconds-54.59f;
    if(s.style<13 || age<=0.f || age>5.63f)return s.night;
    float gain=.24175f/fmaxf(1.e-6f,s.origin.len());
    V u=(p-s.origin)*gain;
    V g=u;
    float r=u.len();
    float warp=0.f,amp=.027f;
    for(int k=0;k<5;k++){
        float a=sinf(32.f*g.x+14.f*g.y+3.f*g.z);
        float b=cosf(32.f*g.y+17.f*g.z);
        warp+=amp*a*b;
        g=V(-.52f*g.x+.83f*g.y,g.z,.83f*g.x+.52f*g.y)*2.13f;
        amp*=.59f;
    }
    float reach=.039f*age+.011f*age*age;
    float edge=r+.54f*warp+warp*cosf(r*92.f+11.f*u.z)-reach;
    float a=ease(.0f,.65f,age)*ease(5.43f,3.55f,age);
    wet=a*expf(-sq(edge/.017f))*(.48f+line(114.f*edge,.136f)+.29f*line(381.f*edge,.078f));
    float flow=ease(-.032f,.051f,edge)*ease(5.61f,3.75f,age);
    // Let the new wave take over from the ambient light over twelve frames.
    return mix(s.night,flow,.84f*ease(0.f,.18f,age));
}

D V engrave(V p,V ray,const Shot&s,V col,V sky,float color,float occ,float view,float lit,float sh,
            float t,float u,float v,float w,float shape,float wave,float stroke,float hair){
    float sec=s.seconds;
    float wetting;
    float night=soak(p,s,wetting);
    float hush=ease(29.72f,31.29f,sec)*ease(35.24f,34.94f,sec);
    float bloom=ease(35.16f,36.64f,sec)*ease(51.64f,46.39f,sec);
    float dive=ease(19.73f,22.64f,sec)*ease(27.27f,23.89f,sec);
    float leaf=ease(49.02f,52.26f,sec)*ease(59.78f,55.64f,sec)*night;
    float drift=sec*(3.f/64.f);
    float intaglio=shape*2.7f+.27f*cosf(v*9.f+w*4.f)-drift;
    float striae=.24f+.76f*sq(cosf(5.2f*v+11.f*u));
    float silk=1.f-line(intaglio,.049f)-.48f*line(intaglio*2.f+.14f,.049f);
    float h=15.3f*w+18.7f*v+.19f*cosf(8.f*u);
    float etched=line(h,.113f)*line(intaglio,.182f);
    float fleece=powf(.5f+.5f*cosf(h*17.f+7.f*w),4.f)*.43f;
    float patina=.74f+.22f*cosf(shape*1.41f+1.4f*wave);
    float edge=sq(1.f-view);
    V cream(.975f,.947f,.866f);
    V lampblack(.016f,.020f,.031f);
    float step=smooth((color-.13f+.09f*wave+.077f*silk-.17f*etched)/.72f);
    float print=sat(step*(.52f+.48f*lit)+color*.23f-.086f*edge-.14f*fleece);
    float wet=powf(.5f+.5f*cosf(h+.72f*shape),4.f);
    float varnish=wet*line(2.f*shape+.18f*cosf(13.f*u),.05f);
    V day=mix(lampblack,cream,print);
    day=mix(day,V(.056f,.228f,.264f),(.49f+.27f*step)*(1.f-print)*wet*striae);
    day+=V(.68f,.37f,.09f)*varnish*(.18f+.56f*sh);
    float silver=sat(.51f*color+.27f*edge*occ+.11f*stroke);
    V pearl=mix(V(.011f,.023f,.047f),V(.58f,.78f,.84f),silver);
    pearl+=V(.17f,.43f,.57f)*(.34f*etched+.19f*hair)*(.48f+.52f*lit);
    V out=mix(day,pearl,night);
    Answer a=answer(p,s);
    float ink=sat((.87f*a.wash+.41f*a.edge)+dive+bloom*.93f+leaf*.75f);
    if(ink>.005f){
        V glass=sounding(p,ray,u,v,w,s,bloom,ink,view,occ);
        V linecolor=mix(V(.038f,.151f,.245f),V(.025f,.066f,.149f),night);
        V plate=linecolor*(.44f+.83f*color)+glass*(.68f+.24f*night+.11f*leaf);
        plate+=V(.46f,.71f,.81f)*(.28f*stroke+.26f*edge+.20f*hair)*occ;
        plate+=V(1.f,.53f,.12f)*bloom*(.74f*varnish+.12f*stroke*wet+.17f*etched)*patina;
        out=mix(out,plate,ink);
    }
    V tint=mix(V(1.f,.60f,.18f),V(.99f,.13f,.043f),sat(1.13f*a.red));
    out+=tint*((a.edge*.95f+a.thin*.63f)*(.47f+.58f*occ)+a.wash*.31f*stroke);
    out=mix(out,V(.013f,.02f,.044f)+pearl*(.103f+.15f*stroke),hush);
    out+=V(.97f,.38f,.046f)*(wetting*(.37f+.81f*stroke+.4f*hair));
    out*=1.f-.26f*ease(35.56f,35.88f,sec)*ease(37.09f,36.48f,sec);
    float fog=1.f-expf(-(.098f+.054f*night)*powf(t,1.66f));
    return mix(out,sky,sat(.97f*fog));
}
// The reply wets the reverse of the sheet. Project a ray onto the
// moving volume of dye and let small capillary paths outrun the front.
D V enter(V eye,V ray,float t,const Shot &s,V sky,V ground,V wash){
    if(s.style<13 || s.seconds<=19.73f || s.seconds>=22.64f)return sky;
    const float age=s.seconds-20.86f;
    float stain=.067f*ease(-1.13f,.19f,age);
    V edge(0.f);
    if(age>0.f){
        for(int i=0;i<s.rings;i++){
            Strike a=s.echo[i];
            if(a.red<.5f)continue;
            V from=(eye-a.focus)*a.inv;
            float closest=fminf(-from.dot(ray),a.inv*t);
            float reach=(age+age*age*.233f)*.301f;
            float sum=0.f;
            for(int j=0;j<4;j++){
                float z=.032f*j;
                V q=from+ray*(closest+z);
                V v=q;
                float r=q.len();
                float grain=0.f;
                float amp=.043f;
                for(int l=0;l<5;l++){
                    grain+=amp*sinf(v.x*8.01f+v.z*1.94f-.1f*age)*cosf(v.y*14.64f+9.9f*v.z);
                    rot(v.x,v.y,.41f*cosf(v.z*5.f)+.24f*sinf(v.y*3.1f+.47f*l));
                    v=V(.74f*v.x+.67f*v.z,.67f*v.x-.74f*v.z,v.y)*2.046f;
                    amp*=.391f;
                }
                float vein=.41f*grain+.0031f*sinf(grain*167.f+36.f*r+1.5f*age);
                float ebb=r-reach+grain+vein;
                float ink=.52f+.48f*cosf(49.f*q.x+18.f*q.z+24.f*q.y+9.f*r+grain*61.f);
                float thread=powf(.5f+.5f*cosf(146.f*grain+23.f*q.x-17.f*q.z),2.f);
                float ring=expf(-sq(ebb/(.0042f+.004f*thread)));
                float strand=line(38.f*(ebb+.68f*reach)+.29f*sinf(vein*138.f+9.f*r),.064f+.036f*ink);
                float narrow=expf(-sq((ebb+.041f)/.077f));
                float rim=ring*(.65f+.43f*strand)+.47f*strand*narrow;
                float trail=ease(.006f,-.013f,ebb);
                float weight=1.f/(1.f+2.7f*j);
                edge+=V(.972f,.193f,.052f)*(.63f*rim*weight*(.59f+.60f*thread));
                edge+=V(.296f,.751f,.984f)*(.46f*weight*trail*narrow*(.108f+strand*(.69f+.61f*ink)));
                edge+=V(-.69f,-.654f,-.561f)*(.63f*weight*expf(-sq((ebb-.024f)/.042f))*(.51f+.49f*strand)*(.69f+.29f*ink));
                sum+=weight*trail;
            }
            stain+=.92f*sat(sum*.688f);
            edge*=ease(.07f,.43f,age)*ease(1.71f,1.27f,age);
        }
    }
    V paper=mix(ground,wash,stain);
    V dye=paper+edge;
    dye=V(fmaxf(dye.x,0.f),fmaxf(dye.y,0.f),fmaxf(dye.z,0.f));
    return mix(dye,sky,ease(1.27f,1.76f,age));
}
D V render(V eye,V ray,float cone,const Shot &s,float &depth){
    float t=.0006f;
    float e;
    float eps;
    int steps=0;
    float far=9.f;
    V paper(.982,.959,.892);
    V black(.028,.031,.044);

    for(;steps<s.steps;steps++){
        e=map(eye+ray*t,s);
        eps=fmaxf(.000004,t*cone*.45f);
        if(e<eps||t>far)break;
        t+=fminf(1.f,e*.805f);
    }
    depth=t;
    float night=s.night;
    V deep(.024f,.041f,.087f);
    float slant=sat(.39f+.32f*ray.y-.40f*ray.x);
    V ground=mix(V(.903f,.842f,.724f),paper,.40f+.60f*slant);
    float dip=ease(19.73f,22.64f,s.seconds)*ease(27.27f,23.89f,s.seconds);
    float hush=ease(29.72f,31.29f,s.seconds)*ease(35.24f,34.94f,s.seconds);
    float dye;
    float skyDusk=soak(eye+ray*fminf(1.46f,t),s,dye);
    V sky=mix(ground,deep*(.79f+slant*.67f),skyDusk);
    if(s.style>=10){
        sky=mix(sky,V(.044f,.137f,.181f)*(1.12f-.48f*slant),dip);
        sky*=1.f-.59f*hush;
        sky+=V(.61f,.39f,.08f)*dye;
    }
    sky=enter(eye,ray,t,s,sky,ground,V(.044f,.137f,.181f)*(1.12f-.48f*slant));
    V glow=pulse(eye,ray,t,s);
    if(t>far)return sky+glow;
    V p=eye+ray*t;
    V n=normal(p,eps*.82f,s);
    V light=V(-.52f,.75f,.30f).unit();
    float occ=ao(p,n,eps,s);
    float sh=shadow(p+n*eps*4.5f,light,eps,s);
    float lit=sat(n.dot(light)*.5f+.5f);
    float view=sat(-n.dot(ray));
    float refl=sat(n.dot((light-ray).unit()));
    float back=sat(n.dot(V(.75,-.3,-.56)));

    float u,v,w;
    brush(p,s,u,v,w);
    float wave=.5f+.5f*sinf(w*9.f+v*11.f);
    float shape=u*14.f+v*4.f+w*6.f+.26f*cosf(v*9.f+u*5.f);
    if(s.style==2||s.style==5)shape=w*23.f+.14f*sinf(u*11.f);
    if(s.style==3||s.style==6)shape=u*19.f+1.2f*cosf(v*8.f)+.7f*sinf(w*6.f);
    float stroke=.72f*line(shape,.039f+.079f*wave);
    float hair=.36f*line(shape*3.f+.09f*sinf(w*6.f),.072f);
    float grain=.14f*line(shape*8.f+.13f*sinf(u*18.f),.08f);
    float body=sat(.89f*lit+.2f*sh+.35f*occ-.35f);
    float hatch=stroke+hair+grain;
    float lightedge=sq(1.f-view)*sq(lit);
    float a=sat(.48f*occ*occ+1.19f*lit*sh+.08f*back-.22f);
    float b=sat(.12f+occ*.74f*lit+.34f*sh-.16f);
    float lith=sat((.87f*sh+.02f)*lit*.75f+.47f*occ+.11f*back-.21f);
    float d=sat((.52f*sh+.25f)*lit+.55f*occ-.14f);
    float color=0.f;
    if(s.style>=9){
        float fine=(1.f-ease(.0011f,.0057f,eps))*(.21f+.79f*view);
        float flow=shape*2.7f+.27f*cosf(v*9.f+w*4.f)-.046875f*s.seconds;
        float print=.56f*line(flow,.071f)+.22f*line(flow*3.f,.082f);
        float cross=.47f*line(2.07f*shape+.37f*cosf(5.2f*w),.16f);
        float wash=.096f*cosf(4.14f*shape+.5f*wave);
        color=sat(d*.94f-.206f+wash)+.54f*sq(refl)*sh+.32f*lightedge;
        float pigment=.69f*hatch+.54f*fine*print+.43f*cross;
        color=sat(color*(1.f-pigment)+fine*.07f*print);
    }else if(s.style<=3){
        color=sat((lith+.13f*wave)*(1.f-.87f*hatch)-.11f*(1.f-view));
        color+=.31f*powf(refl,14.f)*sh;
    }else if(s.style<=6){
        color=sat((.22f+.78f*a)*(.71f-.66f*hatch+.32f*cosf(shape*2.f)));
        color*=.35f+.65f*smooth(view*3.1f);
        color+=.26f*powf(refl,13.f)*sh;
    }else if(s.style==7){
        color=sat(d*.96f-.21f+.12f*sinf(4.14f*shape+.5f*wave));
        color+=.59f*sq(refl)*sh+.3f*lightedge;
        color=sat(color*(1.f-.88f*hatch));
    }else{
        color=sat(d*.93f-.36f);
        color+=.78f*powf(refl,9.f)*sh+.55f*lightedge+.24f*powf(back,4.f);
        color=sat(color*(.97f-.39f*hatch)+.09f*stroke);
    }
    V col=mix(black,paper,sat(color));
    float f=1.f-expf(-.16f*powf(t,1.78f));
    float silver=sat(.55f*color+.34f*(1.f-view)*occ+.13f*line(shape,.082f)*(.3f+.7f*sh));
    V midnight=mix(V(.007f,.011f,.023f),V(.63f,.78f,.84f),silver);
    col=mix(col,midnight,night);
    col=mix(col,sky,sat(.93f*f));
    if(s.style>=10)
        col=engrave(p,ray,s,col,sky,color,occ,view,lit,sh,t,u,v,w,shape,wave,stroke,hair);
    // Emission from the two filaments falls off in object coordinates.
    float local=expf(-10.f*(p-s.tip).len());
    col+=V(.97f,.178f,.031f)*(local*s.pulse*(.54f+.46f*occ));
    float host=(p-s.star).len();
    col+=V(1.f,.469f,.112f)*(expf(-14.f*host)*s.call*1.6f*(.36f+.64f*occ));
    if(s.wave>0.f) {
        float age=s.seconds-35.1f;
        float len=(p-s.origin).len();
        float ring=expf(-sq((len-.94f*age)/(.046f+.26f*age)));
        float after=expf(-sq((len-.61f*age)/(.19f+.26f*age)));
        float halo=expf(-3.f*len);
        float heat=(.76f*ring+.55f*after+.73f*halo);
        float veins=(.42f+.66f*stroke+.5f*hair+.29f*wave);
        V gilt=mix(V(1.f,.29f,.07f),V(1.f,.79f,.38f),sat(1.2f*stroke+.45f*ring));
        col+=gilt*(s.wave*heat*veins*(.48f+.60f*occ));
    }
    return col+glow;
}

// A deterministic subpixel and seven-sided lens sequence. A sample is
// traced from the real aperture to the tilted focal plane for every ray.
D unsigned hash(unsigned v){
    v^=v>>16;v*=0x7feb352du;v^=v>>15;v*=0x846ca68bu;v^=v>>16;return v;
}
D float random01(unsigned v){return (hash(v)>>8)*.0000000596046448f;}
D void lenspoint(float a,float b,float&x,float&y){
    float j=floorf(7.f*a);
    float phi=(j+.38f)*TAU/7.f;
    float psi=(j+1.38f)*TAU/7.f;
    float u=fract(7.f*a);
    float k=sqrtf(b);
    x=k*mix(cosf(phi),cosf(psi),u);
    y=k*mix(sinf(phi),sinf(psi),u);
}
#undef H
__global__ void frame(Shot s,int W,int H,int ss,int begin,int end,float4* out){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    int j=blockDim.y*blockIdx.y+threadIdx.y;
    if(i>=W||j>=H)return;
    address(s);
    V front=(s.aim-s.eye).unit();
    V right=front.cross(V(0,1,0)).unit(),up=right.cross(front);
    V total;
    float d=0.f;
    unsigned px=i+j*W;
    float sx=random01(4*px),sy=random01(4*px+1),su=random01(4*px+2),sv=random01(4*px+3);
    float cone=s.lens/W;
    if(begin>0){
        float4 prev=out[px];
        total=V(prev.x,prev.y,prev.z);
        d=prev.w;
    }
    for(int k=begin;k<end;k++){
        float x=ss==1?.5f:fract(sx+k*.7548776662f);
        float y=ss==1?.5f:fract(sy+k*.5698402910f);
        float u=(i+x-W*.5f)*cone;
        float v=(H*.5f-j-y)*cone;
        V direction=front+right*u+up*v;
        float du=0.f,dv=0.f;
        if(s.aperture>0.f && ss>1)
            lenspoint(fract(su+k*.61803398875f),fract(sv+k*.41421356f),du,dv);
        V pupil=(right*du+up*dv)*s.aperture;
        V ray=(direction*(s.focus/(1.f+s.tilt*v))-pupil).unit();
        float t=0.f;
        V c=render(s.eye+pupil,ray,cone,s,t);
        total+=c*c;
        d+=t*front.dot(ray);
    }
    if(end<ss){
        out[px]=make_float4(total.x,total.y,total.z,d);
        return;
    }
    total*=1.f/ss;
    out[px]=make_float4(sqrtf(total.x),sqrtf(total.y),sqrtf(total.z),d/ss);
}
#include "spores.cuh"
static size_t allocated=0;
static float4* buf=nullptr;
extern "C" int prepare(float *axes,float *flow){
    cudaDeviceProp info;
    gpu(cudaGetDeviceProperties(&info,0));
    printf("CUDA  %s\n",info.name);fflush(stdout);
    gpu(cudaMemcpyToSymbol(orbit,axes,sizeof(Orbit)));
    gpu(cudaMemcpyToSymbol(eddies,flow,sizeof(Orbit)));
    Orbit bend{},ink{};
    V b,c;
    float vertical=0.f;
    for(int j=0;j<N;j++){
        bend.axes[j]=make_float4(b.x,b.y,b.z,0.f);
        ink.axes[j]=make_float4(c.x,c.y,c.z,vertical);
        float* u=axes+4*j;
        float k=u[3];V a(u[0],u[1],u[2]);
        b=(b+a/k)/k;
        c=(c+a)/k;
        vertical=(vertical+1.f)/k;
    }
    gpu(cudaMemcpyToSymbol(quadratic,&bend,sizeof(Orbit)));
    gpu(cudaMemcpyToSymbol(fibres,&ink,sizeof(Orbit)));
    return 0;
}
static Shot unpack(float* a){
    Shot s={V(a[0],a[1],a[2]), V(a[3],a[4],a[5]),a[6],a[7],a[8],a[9],
       a[10],a[11],a[12],int(a[13]),int(a[14]),V(a[15],a[16],a[17]),a[18],V(a[19],a[20],a[21]),V(a[22],a[23],a[24]),a[25],a[26],a[27]};
    s.rings=std::min(6,int(a[28]));
    for(int i=0;i<s.rings;i++){
        float* u=a+29+i*7;
        s.echo[i]={V(u[0],u[1],u[2]),u[3],u[4],u[5],u[6]};
    }
    return s;
}
extern "C" int expose(float *a,int W,int H,int samples,float4* out){
    size_t n=size_t(W)*H*sizeof(float4);
    if(allocated<n){
        if(buf)gpu(cudaFree(buf));
        gpu(cudaMalloc(&buf,n));allocated=n;
    }
    dim3 block(16,16),grid((W+15)/16,(H+15)/16);
    int passes=int(a[71]);
    for(int j=0;j<passes;j++){
        int begin=(j*samples)/passes,end=((j+1)*samples)/passes;
        int idx=passes==1?0:(j*3)%passes+1;
        frame<<<grid,block>>>(unpack(a+72*idx),W,H,samples,begin,end,buf);
        gpu(cudaGetLastError());
    }
    illuminate(unpack(a),W,H,buf);
    gpu(cudaMemcpy(out,buf,n,cudaMemcpyDeviceToHost));
    return 0;
}
// Local field and line of sight for the Grease Pencil drawings. These use
// exactly the distance estimator, coordinates and stages used by the lens.
__global__ void survey(const float4 *q,V eye,int n,float2* dst,int steps){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    if(i>=n)return;
    float4 a=q[i];
    V p(a.x,a.y,a.z);
    Shot s={};
    s.time=a.w;
    address(s);
    float range=map(p,s);
    float t=.0006f;
    float limit=(p-eye).len();
    V ray=(p-eye).unit();
    if(steps>0)for(int j=0;j<steps;j++){
        float r=map(eye+ray*t,s);
        if(r<fmaxf(.000004f,t*.000245f))break;
        t+=fminf(1.f,r*.805f);
        if(t>limit+.03f)break;
    }
    dst[i]=make_float2(range,t-limit);
}
static size_t survey_size=0;
static float4* loc=nullptr;
static float2* probe=nullptr;
extern "C" int sight(float4* p,float* cam,int n,int steps,float2* dst){
    if(n<=0)return 0;
    if(survey_size<(size_t)n){
        survey_size=(n+511)/512*512;
        if(loc){gpu(cudaFree(loc));gpu(cudaFree(probe));}
        gpu(cudaMalloc(&loc,survey_size*sizeof(float4)));
        gpu(cudaMalloc(&probe,survey_size*sizeof(float2)));
    }
    gpu(cudaMemcpy(loc,p,n*sizeof(float4),cudaMemcpyHostToDevice));
    survey<<<(n+255)/256,256>>>(loc,V(cam[0],cam[1],cam[2]),n,probe,steps);
    gpu(cudaGetLastError());
    gpu(cudaMemcpy(dst,probe,n*sizeof(float2),cudaMemcpyDeviceToHost));
    return 0;
}
