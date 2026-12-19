#include <metal_stdlib>
using namespace metal;
#define DEVICE_IS_METAL 1
struct Tex {device const packed_float3* data;int w;int c;};
#define __TEXTURE__ Tex
inline float _tex2D(Tex t,int x,int y){return float3(t.data[y*t.w+x])[t.c];}
#define __DEVICE__ inline
#define __CONSTANT__ constant
#define make_float2 float2
#define make_float3 float3
#define _fabs abs
#define _sqrtf sqrt
#define _powf pow
#define _exp10f exp10
#define _log10f log10
#define _exp2f exp2
#define _log2f log2
#define _fminf min
#define _fmaxf max
#define _floorf floor
#define _clampf clamp
#define _copysignf copysign
