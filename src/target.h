    // Picker is a sample in the node input encoding, not a mask.
    if(mxTH||mxTS||mxTL){
        float3 target=rmInput(make_float3(mxPick.r,mxPick.g,mxPick.b),rmSpace);
        target=make_float3(_fmaxf(target.x,0.0f),_fmaxf(target.y,0.0f),_fmaxf(target.z,0.0f));
        float v=_fmaxf(target.x,_fmaxf(target.y,target.z));
        float d=v-_fminf(target.x,_fminf(target.y,target.z));
        if(v>1e-6f && d/v>=0.02f){
            float h=v==target.x?(target.y-target.z)/d:(v==target.y?(target.z-target.x)/d+2.0f:(target.x-target.y)/d+4.0f);
            float x=rmWrap(h/6.0f)*36.0f-0.5f;
            float y=_clampf(_sqrtf(d/v)*6.0f-0.5f,0.0f,5.0f);
            float z=_clampf(_powf(_fminf(v,1.0f),0.45f)*6.0f-0.5f,0.0f,5.0f);
            int i=(int)_floorf(x),j=(int)y,k=(int)z;
            x-=i;y-=j;z-=k;
            for(int c=0;c<3;c++){
                int amount=c==0?mxTH:(c==1?mxTS:mxTL);
                if(!amount)continue;
                float peak=0.0f,weight[8];
                for(int b=0;b<8;b++){
                    float sum=0.0f;
                    for(int n=0;n<8;n++){
                        int dh=n/4,ds=(n/2)%2,dv=n%2;
                        int cell=(((i+dh+36)%36)*6+(j<5?j+ds:5))*6+(k<5?k+dv:5);
                        int index=(b*3+c)*7776+c*1296+cell;
                        float w=(dh?x:1.0f-x)*(ds?y:1.0f-y)*(dv?z:1.0f-z);
                        sum+=w*(_fabs((float)rmChart[index])+_fabs((float)rmChart[index+3888]))/8000.0f;
                    }
                    weight[b]=sum;peak=_fmaxf(peak,sum);
                }
                if(peak>=0.0001f){
                    for(int b=0;b<8;b++){
                        float w=weight[b]/peak;
                        if(w>=0.1f) sliders[3*b+c]=_clampf(sliders[3*b+c]+w*amount,-100.0f,100.0f);
                    }
                }
            }
        }
    }
