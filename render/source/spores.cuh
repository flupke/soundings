// The same polynomial read backwards. A contact glint is an inverse image
// of one short stream, chosen from a binary tree of up to 512 tributaries.
D V reverse(V p,int i,bool alternate,float &quality){
    float4 h=orbit.axes[i];
    V axis(h.x,h.y,h.z);
    float4 flow=eddies.axes[i];
    float r2=p.sq();
    V a=axis.cross(p);
    float angle=-flow.x*r2/(flow.y+r2);
    p=p+a*sinf(angle)+axis.cross(a)*(1.f-cosf(angle));
    float l=.5f*h.w;
    float l2=l*l;
    float d=p.dot(axis);
    float r=(p+axis*l2).len();
    float x=sqrtf(fmaxf(1.e-24f,.5f*(r+d+l2)));
    float root=(d+(p.sq()+2.f*l2*d)/(r+l2))/(2.f*(x+l));
    quality*=ease(.016f,.105f,x);
    if(alternate){x=-x;root=x-l;}
    return axis*root+(p-axis*d)/(.00000000001f+2.f*x);
}
D V point(int stage,int offset,unsigned mask,float u,float bias,float phase,float epoch,float &quality){
    float a=1.84f*u+phase*.634f;
    float r=.63f+.24f*cosf(a+.14f*epoch)+.19f*sinf(.47f*u-1.11f*phase);
    r+=.065f*bias;
    float b=.36f*sinf(1.11f*u+.23f*epoch+.91f*phase)+.21f*bias;
    V p(r*cosf(u+phase),r*sinf(u+phase),b);
    rot(p.x,p.z,.37f*phase+.61f);
    rot(p.y,p.z,.96f*phase+.16f*sinf(epoch));
    for(int k=offset;k>=-31;k--){
        bool other=k==0||(k>0&&((mask>>k)&1u));
        p=reverse(p,stage+k,other,quality);
    }
    return p;
}
struct Cloud {float r,g,b;};
struct Drop {
    float x,y,depth;
    D Drop(V p,V right,V up,V front,int W,int H,float focal) {
        float z=front.dot(p);
        depth=z;
        x=.5f*W+focal*right.dot(p)/z;
        y=.5f*H-focal*up.dot(p)/z;
    }
};
// A light trail is a narrow tapered segment in focus. When it leaves the
// tilted plane its light is spread over a seven-blade pupil, with a bright rim.
D void deposit(Cloud* image,float4* gate,int W,int H,Drop a,Drop b,float width,
               float aperture,float power,V color,float opacity){
    float dx=b.x-a.x,dy=b.y-a.y;
    float lensq=dx*dx+dy*dy;
    if(lensq>sq(.028f*W))return;
    float blur=sqrtf(aperture*aperture+width*width+.20f);
    float hard=ease(1.26f,3.8f,aperture);
    float reach=blur*(1.73f-.62f*hard);
    float energy=(width*width+width*sqrtf(lensq)*.56f)/(blur*blur+blur*sqrtf(lensq)*.56f);
    float amount=energy*power*opacity;
    if(amount<.000021f)return;
    int x0=max(0,(int)floorf(fminf(a.x,b.x)-reach)), x1=min(W-1,(int)ceilf(fmaxf(a.x,b.x)+reach));
    int y0=max(0,(int)floorf(fminf(a.y,b.y)-reach)), y1=min(H-1,(int)ceilf(fmaxf(a.y,b.y)+reach));
    float inv=1.f/fmaxf(1.e-6f,lensq);
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
        float sx=x+.5f-a.x,sy=y+.5f-a.y;
        float ph=sat((sx*dx+sy*dy)*inv);
        float px=(sx-ph*dx)/blur,py=(sy-ph*dy)/blur;
        float r2=px*px+py*py;
        if(r2>3.1f)continue;
        float weight=expf(-2.41f*r2);
        if(hard>.0001f){
            float phi=atan2f(py,px)*7.f/TAU+.04f;
            float dist=sqrtf(r2)*cosf((phi-roundf(phi))*TAU/7.f);
            float rim=expf(-sq((dist-.84f)/.08f));
            float disk=(.37f+.54f*rim)*ease(.98f,.80f,dist);
            weight=mix(weight,disk,hard);
        }
        float taper=mix(.16f+.96f*ph,.9f,sat((2.f*blur)/(.001f+sqrtf(lensq))));
        float diff=gate[y*W+x].w-mix(a.depth,b.depth,ph);
        float vis=ease(-.028f,.018f,diff)+.34f*expf(-sq((diff+.04f)/.081f));
        float e=amount*taper*weight*vis;
        if(e<.0000006f)continue;
        Cloud* q=image+y*W+x;
        atomicAdd(&q->r,e*color.x);atomicAdd(&q->g,e*color.y);atomicAdd(&q->b,e*color.z);
    }
}
constexpr int LAYERS=17;
constexpr int GROUPS=179;
constexpr int THREADS=128;
__global__ void bioluminescence(Shot s,int W,int H,float4* gate,Cloud* image){
    int lo=0;
    for(int k=32;k<N-13;k++)if(eddies.axes[k].w<s.time-2.44f)lo=k;
    int j=lo+blockIdx.x/GROUPS;
    if(j<32||j>=N-11)return;
    float level=eddies.axes[j].w;
    float fade=ease(-2.44f,-.93f,level-s.time)*ease(5.47f,3.98f,level-s.time);
    if(fade<.0001f)return;
    int segment=blockIdx.x%GROUPS;
    int i=threadIdx.x;
    unsigned h=hash((j*GROUPS+segment)+9207u);
    unsigned seed=hash(i+THREADS*h);
    float t=s.seconds;
    float xi=random01(seed+1);
    float life=random01(seed+2);
    float phase=TAU*random01(h+1);
    float pace=.28f+.47f*random01(h+4);
    float trail=.95f+3.46f*random01(h+5);
    float u=.33f*phase+pace*t+trail*(float(i)+.5f*xi)/THREADS;
    float fire=sq(.5f+.5f*cosf((u-pace*t*1.6f)*3.2f+.12f*t));
    float glow=powf(.5f+.5f*cosf(5.2f*t+17.f*xi+18.f*life),3.f);
    float jitter=(random01(seed+4)-.5f)*(.021f+.29f*powf(life,4.f));
    float atten=fade*sq(sinf((float(i)+.5f)*.5f*TAU/THREADS));
    float lens=W/s.lens;
    float ratio=exp2f(s.time-eddies.axes[j-31].w);
    int layers=1+int(random01(h+18)*8.f);
    if(segment<11)layers=0;
    unsigned mask=hash(h+22);
    V p=point(j,layers,mask,u,jitter,phase,t,atten)*ratio;
    V front=(s.aim-s.eye).unit();
    V right=front.cross(V(0,1,0)).unit(),up=right.cross(front);
    Drop b(p-s.eye,right,up,front,W,H,lens);
    if(atten<.0005f || b.depth<.132f || b.depth>3.7f ||
        b.x<-W*.04f || b.x>1.04f*W || b.y<-H*.076f || b.y>H*1.076f)return;
    float gateDepth=gate[min(W-1,max(0,int(b.x)))+min(H-1,max(0,int(b.y)))*W].w;
    if(b.depth>gateDepth+.16f)return;
    float du=(.0028f+.018f*life*life+.041f*powf(xi,8.f))*pace;
    V q=point(j,layers,mask,u-du,jitter,phase,t,atten)*ratio;
    Drop a(q-s.eye,right,up,front,W,H,lens);
    float glint=powf(random01(seed+17),8.f);
    float size=(.00028f+.00109f*glint)*powf(exp2f(s.time-level),.63f);
    float radius=size*lens/b.depth;
    float near=ease(.13f,.64f,b.depth)*ease(3.38f,1.56f,b.depth);
    float circle=s.aperture*lens*fabsf(1.f/b.depth-(1.f+s.tilt*(.5f*H-b.y)/lens)/s.focus);
    circle=fminf(W*.018f,circle*(.48f+.26f*glint));
    float color=random01(h+11);
    V firefly=color<.62f?V(1.f,.39f,.055f):color<.92f?V(.071f,.64f,1.f):V(.96f,.065f,.009f);
    firefly=mix(firefly,V(1.f,.88f,.54f),glow*.52f);
    float charge=.44f+.52f*glow+3.f*fire;
    float strength=charge*(.48f+2.54f*glint);
    deposit(image,gate,W,H,a,b,radius,circle,strength,firefly,atten*near);
}

// A flock follows a twisted toroidal sheet one generation farther inside
// the ink. Its level, end positions and normals are fixed in the world.
D V ribbon(float u,float phi,float t,int j,float strand,float bias,float spread){
    float arc=phi+u;
    float x=1.97f*arc+t*.33f;
    float y=3.f*arc-.53f*t+phi;
    float pulse=sq(.5f+.5f*cosf(.7f*x+.49f*t));
    float size=.36f+.13f*sinf(x)+.071f*cosf(y);
    float r=spread*(.006f+.06f*pulse);
    float w=4.2f*arc+.71f*t+strand;
    float side=r*cosf(w);
    float h=r*sinf(w);
    float reach=size+side+.12f*bias;
    V p(reach*cosf(arc),reach*sinf(arc),
        .26f*sinf(x+1.48f)+.067f*cosf(4.32f*arc+t*.25f)+h+.032f*bias);
    rot(p.y,p.z,.72f+.61f*sinf(phi)+.23f*sinf(.6f*t));
    rot(p.x,p.y,phi*.86f+.27f*sinf(.34f*t+phi));
    return p+V(.086f*cosf(phi),.142f*sinf(phi),.119f);
}

constexpr int SHEETS=5;
constexpr int LINES=148;
constexpr int DUST=256;
__global__ void veil(Shot s,int W,int H,float4* gate,Cloud* image){
    int band=blockIdx.x/LINES;
    int j=band+(int)floorf(s.time*.5f)-1;
    float delta=2.f*j-s.time;
    float open=ease(-2.01f,-.79f,delta)*ease(5.14f,1.42f,delta);
    if(open<.0005f)return;
    float ratio=exp2f(-delta);
    unsigned h=hash((blockIdx.x%LINES)+LINES*j);
    unsigned seed=hash(h+THREADS*threadIdx.x);
    float phi=TAU*random01(j*37);
    float strand=TAU*random01(h+1);
    float t=s.seconds;
    float w=random01(seed+1);
    float v=random01(seed+3);
    float z=random01(seed+5);
    float bright=random01(seed+8);
    float aura=powf(bright,11.f);
    float u=TAU*(float(threadIdx.x)+w)/DUST;
    float speed=.38f+.23f*random01(h+16);
    u+=t*speed+.91f*random01(h);
    float spread=.26f+1.31f*random01(h+12);
    float jitter=(z-.5f)*(.041f+powf(v,4.f)*.69f);
    V p=ribbon(u,phi,t,j,strand,jitter,spread)*ratio;
    V front=(s.aim-s.eye).unit();
    V right=front.cross(V(0,1,0)).unit(),up=right.cross(front);
    float lens=W/s.lens;
    Drop b(p-s.eye,right,up,front,W,H,lens);
    if(b.depth<.13f || b.depth>3.7f ||
        b.x<-W*.04f || b.x>1.04f*W || b.y<-H*.076f || b.y>H*1.076f)return;
    float gateDepth=gate[min(W-1,max(0,int(b.x)))+min(H-1,max(0,int(b.y)))*W].w;
    if(b.depth>gateDepth+.16f)return;
    float du=(.0011f+.0043f*v*v+.013f*powf(w,11.f))*speed;
    V q=ribbon(u-du,phi,t,j,strand,jitter,spread)*ratio;
    Drop a(q-s.eye,right,up,front,W,H,lens);
    float flicker=.12f+.88f*sq(.5f+.5f*cosf(t*2.83f+13.f*z+23.f*w));
    float lane=.5f+.5f*sinf(u*3.1f+.19f*strand-.71f*t);
    float body=sq(.5f+.5f*cosf(2.4f*u-1.11f*t-.48f*strand));
    float size=(.00016f+.00086f*aura)*powf(ratio,.74f)*(1.12f-.53f*lane);
    float radius=size*lens/b.depth;
    float near=ease(.17f,.61f,b.depth)*ease(3.f,1.4f,b.depth);
    float circle=s.aperture*lens*fabsf(1.f/b.depth-(1.f+s.tilt*(.5f*H-b.y)/lens)/s.focus);
    circle=fminf(W*.018f,circle*(.53f+.41f*aura));
    float response=.5f+.5f*sinf(3.2f*u-.57f*t+phi+.28f*strand);
    V hot=mix(V(.99f,.29f,.038f),V(1.f,.87f,.52f),sq(flicker));
    V ice=mix(V(.027f,.24f,.46f),V(.11f,.88f,.91f),flicker);
    V firefly=mix(ice,hot,ease(.43f,.67f,response));
    float strength=(.25f+1.8f*body)*(.24f+2.6f*aura)*flicker*(.35f+.79f*lane);
    deposit(image,gate,W,H,a,b,radius,circle,strength,firefly,open*near);
}

__global__ void develop(Shot s,int W,int H,float4* gate,Cloud* image){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    if(i>=W*H)return;
    float t=s.seconds;
    float4 v=gate[i];
    Cloud a=image[i];
    V source(v.x,v.y,v.z);
    float dusk=ease(36.57f,38.24f,t)*ease(51.38f,47.41f,t);
    V light(a.r,a.g,a.b);
    float z=2.15f*dusk;
    float floor=.36f+.21f*ease(44.f,38.7f,t);
    source*=1.f-dusk*floor;
    V x=source*source;
    V q(1.f-expf(-light.x*z),1.f-expf(-light.y*z),1.f-expf(-light.z*z));
    x+=q+light*(.18f*z);
    gate[i]=make_float4(sqrtf(x.x),sqrtf(x.y),sqrtf(x.z),v.w);
}
void illuminate(Shot s,int W,int H,float4 *gate){
    if(s.style<11||s.seconds<=36.57f||s.seconds>=51.38f)return;
    static Cloud* image=nullptr;
    static size_t allocated=0;
    size_t bytes=size_t(W)*H*sizeof(Cloud);
    if(bytes>allocated){
        if(image)gpu(cudaFree(image));
        gpu(cudaMalloc(&image,bytes));allocated=bytes;
    }
    gpu(cudaMemset(image,0,bytes));
    bioluminescence<<<LAYERS*GROUPS,THREADS>>>(s,W,H,gate,image);
    gpu(cudaGetLastError());
    if(s.style>=12){
        veil<<<SHEETS*LINES,DUST>>>(s,W,H,gate,image);
        gpu(cudaGetLastError());
    }
    develop<<<(W*H+255)/256,256>>>(s,W,H,gate,image);
    gpu(cudaGetLastError());
}
