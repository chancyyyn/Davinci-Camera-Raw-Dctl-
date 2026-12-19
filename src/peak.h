// Search all 64 samples of the interpolated profile. Ties go to the first index.
__DEVICE__ float2 rmPeak(RMGrid g, int r) {
#ifdef DEVICE_IS_METAL
    if(simd_sum(1u)==32u){
        int lane=(int)simd_prefix_exclusive_sum(1u);
        float a=rmProfile(g,r,lane,0),b=rmProfile(g,r,lane+32,0);
        int i=(_fabs(b)>_fabs(a))?lane+32:lane;
        float v=(i==lane)?a:b;
        float m=simd_max(_fabs(v));
        int best=simd_min(_fabs(v)==m?i:64);
        return make_float2(rmProfile(g,r,best<64?best:0,0),(float)best);
    }
#endif
    float2 peak=make_float2(0.0f,0.0f);
    for(int i=0;i<64;i++){
        float v=rmProfile(g,r,i,0);
        if(_fabs(v)>_fabs(peak.x))peak=make_float2(v,(float)i);
    }
    return peak;
}
