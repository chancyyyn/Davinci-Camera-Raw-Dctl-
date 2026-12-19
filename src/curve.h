typedef struct {float sh;float dk;float lt;float hl;float low;float mid;float high;} TCShape;
typedef struct {float a;float b;float c;float d;float e;float f;float refine;} TCMaster;
__DEVICE__ float tcSat(float x){return _clampf(x,0.0f,1.0f);}
__DEVICE__ float tcMix(float a,float b,float t){return a+(b-a)*t;}
__DEVICE__ float tcEnc(float v){return v<=0.0031308f?12.92f*v:1.055f*_powf(v,1.0f/2.4f)-0.055f;}
__DEVICE__ float tcDec(float v){return v<=0.04045f?v/12.92f:_powf((v+0.055f)/1.055f,2.4f);}
__DEVICE__ float tcLow(float3 p){return _fminf(p.x,_fminf(p.y,p.z));}
__DEVICE__ float tcHigh(float3 p){return _fmaxf(p.x,_fmaxf(p.y,p.z));}
__DEVICE__ float3 tcGray(float x){return make_float3(x,x,x);}
__DEVICE__ float tcIdx(float v){
    return v<0.36f?(v-0.2f)/0.16f:(v<=0.64f?1.0f+(v-0.36f)/0.14f:3.0f+(v-0.64f)/0.16f);
}
__DEVICE__ float tcRow(int base,int count,int k,float col,int j){
    if(k==4)return 0.0f;
    int i=(int)col;if(i>=count-1)i=count-2;
    int p=(base+(k<4?k:k-1)*count+i)*65+j;
    return tcMix(tcTable[p],tcTable[p+65],col-i);
}
__DEVICE__ float tcAt(int base,int count,float v,float col,int j){
    if(v==0.0f)return 0.0f;
    float f=4.0f+4.0f*v;int k=f>=8.0f?7:(int)f;
    return tcMix(tcRow(base,count,k,col,j),tcRow(base,count,k+1,col,j),f-k);
}
__DEVICE__ float tcJointNode(int a,int b,int j){
    if(a==3 && b==3)return 0.0f;
    if(a==3 || b==3){
        int i=a==3?b:a;
        int index=i==0?0:(i==6?7:(i<3?i+1:i));
        return tcTable[((a==3?136:80)+index*7+3)*65+j];
    }
    return tcTable[(192+(a>3?a-1:a)*6+(b>3?b-1:b))*65+j];
}
__DEVICE__ float tcJointPos(float v){return v< -0.5f?2.0f*(v+1.0f):(v>0.5f?4.0f+2.0f*v:3.0f+4.0f*v);}
__DEVICE__ float tcMiddle(TCShape t,int j){
    float m=_clampf(t.mid*10.0f-2.0f,0.0f,6.0f);
    if(t.dk==0.0f || t.lt==0.0f)return tcAt(80,7,t.dk,m,j)+tcAt(136,7,t.lt,m,j);
    float x=tcJointPos(t.dk),y=tcJointPos(t.lt);
    int a=x>=6.0f?5:(int)x,b=y>=6.0f?5:(int)y;
    float z=tcMix(tcMix(tcJointNode(a,b,j),tcJointNode(a+1,b,j),x-a),
                  tcMix(tcJointNode(a,b+1,j),tcJointNode(a+1,b+1,j),x-a),y-b);
    if(t.mid!=0.5f){
        z+=tcAt(80,7,t.dk,m,j)-tcAt(80,7,t.dk,3.0f,j);
        z+=tcAt(136,7,t.lt,m,j)-tcAt(136,7,t.lt,3.0f,j);
    }
    return z;
}
__DEVICE__ float tcEval(TCShape t,int node){
    float w=_powf(tcDec(node/1024.0f),1.0f/2.2f);
    int upper=w>=t.mid;
    float span=upper?1.0f-t.mid:t.mid;
    float v=upper?t.hl:t.sh;
    if(v!=0.0f){
        float u=tcSat((w-(upper?t.mid:0.0f))/span)*64.0f;
        int j=u>=64.0f?63:(int)u;
        int b=upper?40:0;float c=upper?t.high:t.low;
        w+=span*tcMix(tcAt(b,5,v,c,j),tcAt(b,5,v,c,j+1),u-j);
    }
    if(t.lt!=0.0f || t.dk!=0.0f){
        w=tcSat(w);
        float x=w*64.0f;int k=x>=64.0f?63:(int)x;
        w+=tcMix(tcMiddle(t,k),tcMiddle(t,k+1),x-k);
    }
    return tcEnc(_powf(tcSat(w),2.2f));
}
// Exact 1025-node cumulative maximum, shared within full Metal SIMD groups.
// When both piecewise-linear stages are monotone, only the bracketing nodes matter.
__DEVICE__ float2 tcEndpoints(TCShape t,float lo,float hi){
    float x=lo*1024.0f,y=hi*1024.0f;
    int i=x>=1024.0f?1023:(int)x,j=y>=1024.0f?1023:(int)y;
    float a=0.0f,b=0.0f,c=0.0f,d=0.0f,carry=0.0f;
#ifdef DEVICE_IS_METAL
    int lanes=(int)simd_sum(1u);
    if(lanes==32){
        int lane=(int)simd_prefix_exclusive_sum(1u);
        float worst=0.0f;
        for(int k=lane;k<64;k+=32){
            if(t.sh!=0.0f)worst=_fminf(worst,tcAt(0,5,t.sh,t.low,k+1)-tcAt(0,5,t.sh,t.low,k));
            if(t.hl!=0.0f)worst=_fminf(worst,tcAt(40,5,t.hl,t.high,k+1)-tcAt(40,5,t.hl,t.high,k));
            if(t.lt!=0.0f || t.dk!=0.0f)worst=_fminf(worst,tcMiddle(t,k+1)-tcMiddle(t,k));
        }
        if(simd_min(worst)>-0.015624f){
            return make_float2(tcMix(tcEval(t,i),tcEval(t,i+1),x-i),tcMix(tcEval(t,j),tcEval(t,j+1),y-j));
        }
        int end=simd_max(j+1);
        for(int k=0;k<=end;k+=32){
            int h=k+lane;
            float v=tcEval(t,h>1024?1024:h);
            for(int z=1;z<32;z*=2){
                float p=simd_shuffle_up(v,(ushort)z);
                if(lane>=z)v=_fmaxf(v,p);
            }
            v=_fmaxf(carry,v);
            float u0=simd_shuffle(v,(ushort)(i&31)),u1=simd_shuffle(v,(ushort)((i+1)&31));
            float u2=simd_shuffle(v,(ushort)(j&31)),u3=simd_shuffle(v,(ushort)((j+1)&31));
            if(i/32==k/32)a=u0;if((i+1)/32==k/32)b=u1;
            if(j/32==k/32)c=u2;if((j+1)/32==k/32)d=u3;
            carry=simd_max(v);
        }
        return make_float2(tcMix(a,b,x-i),tcMix(c,d,y-j));
    }
#endif
    for(int k=0;k<=j+1;k++){
        carry=_fmaxf(carry,tcEval(t,k));
        if(k==i)a=carry;if(k==i+1)b=carry;if(k==j)c=carry;if(k==j+1)d=carry;
    }
    return make_float2(tcMix(a,b,x-i),tcMix(c,d,y-j));
}
__DEVICE__ float tcOrd(TCMaster p,int i){
    return tcSat(i/4096.0f+p.a*tcBasis[i]+p.b*tcBasis[4097+i]+p.c*tcBasis[8194+i]+p.d*tcBasis[12291+i]+p.e*tcBasis[16388+i]+p.f*tcBasis[20485+i]);
}
__DEVICE__ float tcPoint(TCMaster p,float x){
    float t=tcSat(x)*4096.0f; int i=t>=4096.0f?4095:(int)t;
    return tcMix(tcOrd(p,i),tcOrd(p,i+1),t-i);
}
__DEVICE__ float tcChannel(float x,float mid){
    if(mid==0.0f)return x;
    float f=tcSat(x)*4096.0f;int i=f>=4096.0f?4095:(int)f;
    return tcMix(tcSat(i/4096.0f+mid*tcBasis[24582+i]),tcSat((i+1)/4096.0f+mid*tcBasis[24583+i]),f-i);
}
__DEVICE__ float tcY(float3 p){return 0.30f*p.x+0.59f*p.y+0.11f*p.z;}
__DEVICE__ float3 tcMasterRGB(TCMaster t,float3 p){
    float l=tcLow(p),h=tcHigh(p),d=h-l;
    if(d<=1.0e-8f)return tcGray(tcPoint(t,l));
    float m=_clampf(p.x+p.y+p.z-l-h,l,h);
    float r=(m-l)/d,u=0.5f*r*(1.0f-r);
    float a=tcPoint(t,l+u*(h-m)),b=tcPoint(t,h-u*(m-l));
    float span=(b-a)/(1.0f-u);
    a=tcSat(a-span*u*(1.0f-r)); b=tcSat(b+span*u*r);
    float3 curved=tcGray(a)+(p-tcGray(l))*((b-a)/d);
    if(t.refine==1.0f)return curved;
    float y=tcY(make_float3(tcPoint(t,p.x),tcPoint(t,p.y),tcPoint(t,p.z)));
    float3 off=p-tcGray(tcY(p));
    float f=1.0f;
    if(tcHigh(off)>1.0e-6f)f=_fminf(f,(1.0f-y)/tcHigh(off));
    if(tcLow(off)<-1.0e-6f)f=_fminf(f,y/(-tcLow(off)));
    float3 kept=tcGray(y)+off*_fmaxf(f,0.0f);
    return kept+(curved-kept)*t.refine;
}
__DEVICE__ float3 transform(int p_Width,int p_Height,int p_X,int p_Y,float p_R,float p_G,float p_B){
    float3 src=make_float3(p_R,p_G,p_B);
    int param=tcHighlights||tcLights||tcDarks||tcShadows;
    int master=tcPreset||tcPt0||tcPt1||tcPt2||tcPt3||tcPt4;
    if(!(param||master||tcRed||tcGreen||tcBlue))return src;
    float3 p=rmInput(src,rmSpace);
    // Relative ray for superwhite and residual for negative channels.
    float scale=_fmaxf(1.0f,tcHigh(p));
    float3 n=make_float3(_fminf(p.x,0.0f),_fminf(p.y,0.0f),_fminf(p.z,0.0f));
    p=(p-n)*(1.0f/scale);
    p=make_float3(tcEnc(tcSat(p.x)),tcEnc(tcSat(p.y)),tcEnc(tcSat(p.z)));
    if(param){
        TCShape t;
        t.sh=tcShadows/100.0f;t.dk=tcDarks/100.0f;t.lt=tcLights/100.0f;t.hl=tcHighlights/100.0f;
        t.mid=tcSplit1/100.0f;
        t.low=_clampf(tcIdx(_fminf(t.mid-0.01f,tcSplit0/100.0f)/t.mid),0.0f,4.0f);
        t.high=_clampf(tcIdx((_fmaxf(t.mid+0.01f,tcSplit2/100.0f)-t.mid)/(1.0f-t.mid)),0.0f,4.0f);
        float l=tcSat(tcLow(p)),h=tcSat(tcHigh(p));
        float2 ends=tcEndpoints(t,l,h);
        p=h-l>1.0e-8f?tcGray(ends.x)+(p-tcGray(l))*((ends.y-ends.x)/(h-l)):tcGray(ends.x);
    }
    if(master){
        TCMaster t;t.a=tcPt0;t.d=tcPt2;t.f=tcPt4;t.refine=tcRefine/100.0f;
        t.b=tcPreset==1?-10.0f:(tcPreset==2?-16.0f:0.0f);
        t.c=_clampf(tcPt1+(tcPreset==1?-8.0f:(tcPreset==2?-14.0f:0.0f)),-64.0f,191.0f);
        t.e=_clampf(tcPt3+(tcPreset==1?4.0f:(tcPreset==2?10.0f:0.0f)),-192.0f,63.0f);
        p=tcMasterRGB(t,p);
    }
    return rmOutput(make_float3(tcDec(tcChannel(p.x,tcRed)),tcDec(tcChannel(p.y,tcGreen)),tcDec(tcChannel(p.z,tcBlue)))*scale+n,rmSpace);
}
