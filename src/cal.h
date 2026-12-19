// Each measured row is represented by its R-G and B-G coefficients.
__DEVICE__ float3 ccAt(int row,int which){
    if(row<0) return make_float3(0.0f,0.0f,0.0f);
    int i=row*6+which;
    return make_float3(ccMat[i],ccMat[i+1],ccMat[i+2]);
}
__DEVICE__ float3 transform(int p_Width,int p_Height,int p_X,int p_Y,float p_R,float p_G,float p_B){
    float3 src=make_float3(p_R,p_G,p_B);
    if(!(ccTint||cc0||cc1||cc2||cc3||cc4||cc5))return src;
    int values[6];values[0]=cc0;values[1]=cc1;values[2]=cc2;values[3]=cc3;values[4]=cc4;values[5]=cc5;
    float3 a=make_float3(0.0f,0.0f,0.0f),b=a;
    for(int n=0;n<6;n++){
        int v=values[n];if(v==0)continue;
        int k=n*4;
        int i=v<-50?k:(v<0?k+1:(v<=50?-1:k+2));
        int j=v<-50?k+1:(v<0?-1:(v<=50?k+2:k+3));
        float t=(v+(v<-50?100:(v<0?50:(v<=50?0:-50))))/50.0f;
        a+=ccAt(i,0)*(1.0f-t)+ccAt(j,0)*t;
        b+=ccAt(i,3)*(1.0f-t)+ccAt(j,3)*t;
    }
    float3 p=rmRGB(rmInput(src,rmSpace));
    if(ccTint==0 && p_R==p_G && p_G==p_B)return src;
    float3 q=p+a*(p.x-p.y)+b*(p.z-p.y);
    if(ccTint!=0){
        float y=_fmaxf(0.0f,0.2126f*q.x+0.7152f*q.y+0.0722f*q.z);
        float3 dir=ccTint>0?make_float3(0.116f,-0.189f,-0.002f):make_float3(-0.331f,0.029f,-0.152f);
        q+=dir*(_fabs(ccTint/100.0f)*y*_exp2f(-8.656170245f*y));
    }
    float3 outRGB=rmOutput(rmPro(q),rmSpace);
    if(rmSpace==1)outRGB=make_float3(_fmaxf(outRGB.x,_fminf(src.x,0.0f)),_fmaxf(outRGB.y,_fminf(src.y,0.0f)),_fmaxf(outRGB.z,_fminf(src.z,0.0f)));
    return outRGB;
}
