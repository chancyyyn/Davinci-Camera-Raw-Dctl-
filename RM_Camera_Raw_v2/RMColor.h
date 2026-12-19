// RAWmakase RGB_TO_PRO and PRO_TO_RGB, Copyright (c) 2026 RAWmakase contributors.
// MIT, see LICENSE.txt. Linear Rec.709 D65 <-> linear ProPhoto D50.
// D65/D50 adaptation is already in these two matrices.
__DEVICE__ float3 rmPro(float3 q) {
    return make_float3(
        0.529345f*q.x + 0.330072f*q.y + 0.140583f*q.z,
        0.098374f*q.x + 0.873462f*q.y + 0.028164f*q.z,
        0.016883f*q.x + 0.117673f*q.y + 0.865444f*q.z);
}
__DEVICE__ float3 rmRGB(float3 q) {
    return make_float3(
        2.034075f*q.x - 0.727334f*q.y - 0.306742f*q.z,
       -0.228813f*q.x + 1.231731f*q.y - 0.002918f*q.z,
       -0.008570f*q.x - 0.153286f*q.y + 1.161856f*q.z);
}
__DEVICE__ float rmDecode(float x, int mode) {
    if (mode == 1) return x > 0.149658f ?
        (_exp10f((x-0.385537f)/0.247190f)-0.052272f)/5.555556f : (x-0.092809f)/5.367655f;
    if (mode == 2) return x > 0.02740668f ?
        _exp2f(x/0.07329248f-7.0f)-0.0075f : x/10.44426855f;
    return _copysignf(_powf(_fabs(x),2.4f),x);
}
__DEVICE__ float rmEncode(float x, int mode) {
    if (mode == 1) return x > 0.010591f ?
        0.247190f*_log10f(5.555556f*x+0.052272f)+0.385537f : 5.367655f*x+0.092809f;
    if (mode == 2) return x > 0.00262409f ?
        (_log2f(x+0.0075f)+7.0f)*0.07329248f : x*10.44426855f;
    return _copysignf(_powf(_fabs(x),1.0f/2.4f),x);
}
// AWG3 or DWG to Rec.709 via XYZ D65. Normalize published matrix rounding at white.
__DEVICE__ float3 rmInput(float3 v, int mode) {
    if (mode == 3) return v;
    float3 q = make_float3(rmDecode(v.x,mode),rmDecode(v.y,mode),rmDecode(v.z,mode));
    if (mode == 1) q = make_float3(
        1.61752428f*q.x - 0.53728615f*q.y - 0.08023814f*q.z,
       -0.07057271f*q.x + 1.33461294f*q.y - 0.26404022f*q.z,
       -0.02110204f*q.x - 0.22695355f*q.y + 1.24805559f*q.z);
    if (mode == 2) q = make_float3(
        1.89861487f*q.x - 0.79217616f*q.y - 0.10643871f*q.z,
       -0.16894879f*q.x + 1.48897576f*q.y - 0.32002697f*q.z,
       -0.12153916f*q.x - 0.31567586f*q.y + 1.43721502f*q.z);
    return rmPro(q);
}
__DEVICE__ float3 rmOutput(float3 v, int mode) {
    if (mode == 3) return v;
    float3 q = rmRGB(v);
    if (mode == 1) q = make_float3(
        0.63132070f*q.x + 0.27080047f*q.y + 0.09787883f*q.z,
        0.03681993f*q.x + 0.79303698f*q.y + 0.17014308f*q.z,
        0.01736988f*q.x + 0.14878905f*q.y + 0.83384108f*q.z);
    if (mode == 2) q = make_float3(
        0.56276746f*q.x + 0.32351658f*q.y + 0.11371595f*q.z,
        0.07775464f*q.x + 0.74957734f*q.y + 0.17266802f*q.z,
        0.06466920f*q.x + 0.19199869f*q.y + 0.74333211f*q.z);
    return make_float3(rmEncode(q.x,mode),rmEncode(q.y,mode),rmEncode(q.z,mode));
}
