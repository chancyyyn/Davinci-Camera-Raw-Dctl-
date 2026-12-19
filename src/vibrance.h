__CONSTANT__ float svS[]={0.0f,0.02f,0.06f,0.12f,0.20f,0.32f,0.45f,0.58f,0.70f,0.82f,0.91f,1.0f};
__CONSTANT__ float svV[]={0.0f,0.004f,0.015f,0.04f,0.08f,0.16f,0.30f,0.50f,0.75f,0.95f,1.0f};
__DEVICE__ float3 svSafe(float3 q,float3 src){
    float3 v=rmOutput(q,1);
    return make_float3(_fmaxf(v.x,_fminf(src.x,0.0f)),_fmaxf(v.y,_fminf(src.y,0.0f)),_fmaxf(v.z,_fminf(src.z,0.0f)));
}
__DEVICE__ float3 svPositive(float3 q){
    return make_float3(_fmaxf(q.x,0.0f),_fmaxf(q.y,0.0f),_fmaxf(q.z,0.0f));
}
__DEVICE__ float3 svHSV(float3 p){
    float m=btHigh(p),d=m-btLow(p),h=0.0f;
    if(d>=1e-9f){
        h=m==p.x?(p.y-p.z)/d:(m==p.y?(p.z-p.x)/d+2.0f:(p.x-p.y)/d+4.0f);
        if(h<0.0f) h+=6.0f;
    }
    return make_float3(h/6.0f,d/_fmaxf(m,1.0e-10f),m);
}
__DEVICE__ float3 svRGB(float hue,float s,float v){
    float h=(hue-_floorf(hue))*6.0f,c=v*btSat(s),x=c*(1.0f-_fabs(h-2.0f*_floorf(h*0.5f)-1.0f));
    int i=(int)h;
    float3 q=i==0?make_float3(c,x,0.0f):(i==1?make_float3(x,c,0.0f):(i==2?make_float3(0.0f,c,x):(i==3?make_float3(0.0f,x,c):(i==4?make_float3(x,0.0f,c):make_float3(c,0.0f,x)))));
    return q+btOne(v-c);
}
// 9 positions including zero. Zero is an exact identity between measured +/-25.
__DEVICE__ float svFactor(int k,int j){
    return k==4?1.0f:svRaw[(k>4?k-1:k)*9504+j]*0.000125f;
}
__DEVICE__ float svBlend(int k,float t,int j){
    float a=svFactor(k,j);
    if(t==0.0f)return a;
    float b=svFactor(k+1,j);
    if(t==1.0f)return b;
    return k<4?btMix(a,b,t):_exp2f(btMix(_log2f(_fmaxf(0.0001f,a)),_log2f(_fmaxf(0.0001f,b)),t));
}
__DEVICE__ float svClamp(float d,float limit){return _clampf(d,-limit,limit);}
__DEVICE__ float3 svScene(float3 pro,float sat,float vib){
    float3 p=svPositive(pro);
    if(sat!=0.0f){
        float y=0.2880402f*p.x+0.7118741f*p.y+0.0000857f*p.z;
        float scale=_fmaxf(1.0f,btHigh(p));
        float3 d=(p-btOne(y))*(1.0f+sat);
        pro=svPositive(btOne(y)+make_float3(svClamp(d.x,scale*0.7119598f),svClamp(d.y,scale*0.2881259f),svClamp(d.z,scale*0.9999143f)));
    }
    if(vib==0.0f)return pro;
    float3 hsv=svHSV(svPositive(pro));
    if(hsv.z<=1.0e-6f)return pro;
    int si=0,vi=0;
    while(si<10 && hsv.y>svS[si+1]) si++;
    while(vi<9 && hsv.z>svV[vi+1]) vi++;
    float ws=btSat((hsv.y-svS[si])/(svS[si+1]-svS[si]));
    float wv=btSat((hsv.z-svV[vi])/(svV[vi+1]-svV[vi]));
    float fh=hsv.x*36.0f,wh=fh-_floorf(fh);
    float f=4.0f+4.0f*vib;
    int k=f>=8.0f?7:(int)f;
    float fs=0.0f,fv=0.0f;
    for(int n=0;n<8;n++){
        int dh=n/4,ds=(n/2)%2,dv=n%2;
        float w=(dh?wh:1.0f-wh)*(ds?ws:1.0f-ws)*(dv?wv:1.0f-wv);
        int j=((((int)fh+dh)%36)*12+si+ds)*11+vi+dv;
        fs+=w*svBlend(k,f-k,j);fv+=w*svBlend(k,f-k,j+4752);
    }
    return svRGB(hsv.x,hsv.y*fs,hsv.z*fv);
}
__DEVICE__ float3 svGet(int k,int off,int j){
    if(k==4)return btOne(0.0f);
    int i=(off+(k>4?k-1:k))*3888+j;
    return make_float3(svPrint[i],svPrint[i+1296],svPrint[i+2592])*0.000125f;
}
__DEVICE__ float3 svKnot(float v,int off,int cell){
    if(v==0.0f)return btOne(0.0f);
    float f=4.0f+4.0f*v; int k=f>=8.0f?7:(int)f;
    float t=f-k;
    float3 a=svGet(k,off,cell);
    if(t==0.0f)return a;
    float3 b=svGet(k+1,off,cell);
    if(t==1.0f)return b;
    float3 d=a+(b-a)*t;
    if(off<0 || v<0.0f)d.y=_log2f(_fmaxf(0.001f,btMix(_exp2f(a.y),_exp2f(b.y),t)));
    return d;
}
__DEVICE__ float3 svShift(float3 h,float3 d){
    return svRGB(h.x+d.x,h.y*_exp2f(d.y),h.z*_exp2f(d.z));
}
__DEVICE__ float3 svRendered(float3 p,float sat,float vib){
    float3 h=svHSV(svPositive(p));
    if(h.z<=1.0e-6f)return p;
    float fh=h.x*36.0f-0.5f,fs=_clampf(_sqrtf(btSat(h.y))*6.0f-0.5f,0.0f,5.0f);
    float fv=_clampf(_powf(btSat(h.z),0.45f)*6.0f-0.5f,0.0f,5.0f);
    int hi=(int)_floorf(fh),si=(int)fs,vi=(int)fv;
    float wh=fh-hi,ws=fs-si,wv=fv-vi;
    float3 delta=btOne(0.0f),onlyV=btOne(0.0f);
    for(int n=0;n<8;n++){
        int dh=n/4,ds=(n/2)%2,dv=n%2;
        int cell=(((hi+dh+36)%36)*6+(si<5?si+ds:5))*6+(vi<5?vi+dv:5);
        float w=(dh?wh:1.0f-wh)*(ds?ws:1.0f-ws)*(dv?wv:1.0f-wv);
        float3 b=svKnot(vib,7,cell);
        delta+=(svKnot(_fmaxf(-0.75f,sat),-1,cell)+b)*w;
        onlyV+=b*w;
    }
    float3 q=svShift(h,delta);
    if(sat< -0.75f){
        float3 rgb=rmRGB(vib==0.0f?p:svShift(h,onlyV));
        float y=0.2126f*rgb.x+0.7152f*rgb.y+0.0722f*rgb.z;
        q+=(btOne(y)-q)*((-0.75f-sat)*4.0f);
    }
    return q;
}
