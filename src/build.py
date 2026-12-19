"""Build only the local v2 suite, using the pinned RAWmakase data in upstream/."""
from pathlib import Path
import re,struct
src=Path(__file__).resolve().parent
up=src/'upstream'
out=src.parent/'RM_Camera_Raw_v2'
mit='// RAWmakase aad871d0, Copyright (c) 2026 RAWmakase contributors. MIT, see LICENSE.txt.\n'
mode=(src/'grading.in').read_text().splitlines()[2]+'\n'
def ui(k,title,d=0,l=-100,r=100):
    return f'DEFINE_UI_PARAMS({k}, {title}, DCTLUI_SLIDER_INT, {d}, {l}, {r}, 1)\n'
def data(name,seq,kind='float'):
    def fmt(x):
        if kind=='int':return str(x)
        t=format(x,'.9g')
        return t+('' if '.' in t or 'e' in t else '.0')+'f'
    return '__CONSTANT__ '+kind+' '+name+'[]={\n'+',\n'.join(','.join(map(fmt,seq[n:n+12])) for n in range(0,len(seq),12))+'\n};\n'
def unpack(name,k):
    return [v[0] for v in struct.iter_unpack('<'+k,(up/(name+'.bin')).read_bytes())]
def put(name,s):
    (out/(name+'.dctl')).write_text(s)
# Require the seven versioned, precomputed headers packaged with this suite.
for name in ['RMBasicData.h','RMLocalData.h','RMGuide.h','RMPeaks.h','RMColor.h','RMMixerData.h','RMGradeData.h']:
    assert (out/name).is_file(),name
cals=(up/'calibration.rs').read_text().split('const MEASURED:')[1].split('const IDENTITY')[0]
nums=[float(x) for x in re.findall(r'-?\d+\.\d+',cals)]
assert len(nums)==144
cal=mit+mode+ui('ccTint','Shadows Tint')
for k,label in enumerate(['Red','Green','Blue']):
    for j,t in enumerate(['Hue','Saturation']):
        cal+=ui('cc'+str(k*2+j),label+' Primary '+t)
put('RM Camera Raw Calibration',cal+'#include "RMColor.h"\n'+data('ccMat',nums)+(src/'cal.h').read_text())
if (src/'vibrance.h').exists():
    r=unpack('raw_vibrance','H'); v=unpack('rendered_sat_vib','h')
    assert len(r)==8*2*36*12*11 and len(v)==15*3*1296
    (out/'RMVibrance.h').write_text(mit+data('svRaw',r,'int')+data('svPrint',v,'int'))
    s=(src/'basic.in').read_text()
    s=s.replace('#include "RMColor.h"', ''.join('DEFINE_UI_PARAMS(bt'+n+', '+n+', DCTLUI_SLIDER_FLOAT, 0.0, -100.0, 100.0, 1.0)\n' for n in ('Vibrance','Saturation'))+'#include "RMColor.h"')
    idx=s.index('__DEVICE__ float3 transform')
    s=s[:idx]+'#include "RMVibrance.h"\n'+(src/'vibrance.h').read_text()+s[idx:]
    s=s.replace('    if(btEv==','    int colorOn=btVibrance!=0.0f || btSaturation!=0.0f;\n    int toneOff=btEv==').replace('btBlacks==0.0f) return src;','btBlacks==0.0f;\n    if(toneOff && !colorOn) return src;\n    float vib=btVibrance/100.0f,sat=btSaturation/100.0f;')
    s=s.replace('    if(rendered) p=btScene(p);','''    if(toneOff && mode==0) return rmOutput(svRendered(p,sat,vib),mode);
    if(toneOff && mode==1) return svSafe(svScene(p,sat,vib),src);
    if(rendered) p=btScene(p);''')
    s=s.replace('    q=btS5(q,btContrast/100.0f,btPivot);','''    if(mode==2 && colorOn) q=svScene(q,sat,vib);
    if(mode!=1 || !colorOn) q=btS5(q,btContrast/100.0f,btPivot);
    if(rendered && colorOn) q=svRendered(q,sat,vib);''')
    s=s.replace('        // Negative out-of-gamut','''        // Color operates in relative scene light. Return to the neutral
        // tone domain only if contrast is also requested.
        if(colorOn){
            q=svScene(q,sat,vib);
            if(btContrast!=0.0f){
                float peak2=btHigh(q);
                float scale2=_fmaxf(1.0f,peak2*0.25f);
                q=btWhite(q*(1.0f/scale2),base,0.0f,0);
                q=btBlacksRGB(q,base,0.0f,0);
                q=btS5(q,btContrast/100.0f,btPivot);
                q=btBlacksRGB(btClip(q),base,0.0f,1);
                q=btWhite(btClip(q),base,0.0f,1)*scale2;
            }
        }
        // Negative out-of-gamut''')
    put('RM Camera Raw Basic',s)
def spline(xs,ys):
    # Natural cubic basis evaluated at the original CurveLut's 4097 positions.
    n=len(xs);m=[0.]*n;u=[0.]*n
    for i in range(1,n-1):
        l=xs[i]-xs[i-1];r=xs[i+1]-xs[i]
        d=2*(l+r)-l*u[i-1];u[i]=r/d
        m[i]=(6*((ys[i+1]-ys[i])/r-(ys[i]-ys[i-1])/l)-l*m[i-1])/d
    for i in range(n-2,0,-1):m[i]-=u[i]*m[i+1]
    y=[];i=0
    for j in range(4097):
        v=j*255/4096
        while i<n-2 and v>xs[i+1]:i+=1
        l=xs[i+1]-xs[i];b=(v-xs[i])/l;a=1-b
        y.append((a*ys[i]+b*ys[i+1]+((a**3-a)*m[i]+(b**3-b)*m[i+1])*l*l/6)/255)
    return y
if (src/'curve.h').exists():
    param=unpack('parametric','f');assert len(param)==228*65
    # Six fixed master ordinates, so both built-in curves use the exact original points.
    basis=sum([spline([0,32,64,128,192,255],[int(i==j) for j in range(6)]) for i in range(6)],[])
    basis+=spline([0,128,255],[0,1,0])
    (out/'RMCurveData.h').write_text(mit+data('tcTable',param)+data('tcBasis',basis))
    s=mit+mode
    for k in ['Highlights','Lights','Darks','Shadows']:s+=ui('tc'+k,k)
    for i,n,d,l,h in [(0,'Shadow Split',25,1,97),(1,'Midtone Split',50,2,98),(2,'Highlight Split',75,3,99)]:
        s+=ui('tcSplit'+str(i),n,d,l,h)
    s+='DEFINE_UI_PARAMS(tcPreset, Point Curve, DCTLUI_COMBO_BOX, 0, { TCLinear, TCMedium, TCStrong }, { Linear, Medium Contrast, Strong Contrast })\n'
    s+=ui('tcRefine','Refine Saturation',100,0,100)
    for i,name in enumerate(['Black','Low','Mid','High','White']):
        s+=ui('tcPt'+str(i),'RGB '+name,0,[0,-64,-128,-192,-255][i],[255,191,127,63,0][i])
    for n in ('Red','Green','Blue'):s+=ui('tc'+n,n+' Mid',0,-128,127)
    put('RM Camera Raw Tone Curve',s+'#include "RMColor.h"\n#include "RMCurveData.h"\n'+(src/'curve.h').read_text())
s=(src/'mixer.in').read_text()
controls='DEFINE_UI_PARAMS(mxPick, Target Color, DCTLUI_COLOR_PICKER, 0.5f, 0.5f, 0.5f)\n'
controls+=''.join(ui('mxT'+n[0],'Target '+n) for n in ['Hue','Saturation','Luminance'])
s=s.replace('#include "RMColor.h"',controls+'#include "RMColor.h"').replace('int sliders[24]','float sliders[24]').replace('    int active=0;', (src/'target.h').read_text()+'    int active=0;')
put('RM HSL Color Mixer',s)
g=(src/'grading.in').read_text()
g=g[:g.index('// Inclusive search')]+(src/'peak.h').read_text()+g[g.index('__DEVICE__ float rmMatch'):]
g=g[:g.index('    int bucket =')]+g[g.index('    float best ='):]
g=g.replace('i=bounds/64; i<=bounds%64','i=lo; i<=hi')
put('RM Color Grading',g)
# Do not amplify negative AWG3 channels through the linear branch of LogC3.
for name in ['RM Color Grading','RM HSL Color Mixer','RM Camera Raw Tone Curve']:
    file=out/(name+'.dctl')
    s=file.read_text()
    pos=s.rindex('return rmOutput(')
    end=s.index(';',pos)
    put(name,s[:pos]+'float3 rgbOut='+s[pos+7:end]+""";
    if(rmSpace==1)rgbOut=make_float3(_fmaxf(rgbOut.x,_fminf(src.x,0.0f)),_fmaxf(rgbOut.y,_fminf(src.y,0.0f)),_fmaxf(rgbOut.z,_fminf(src.z,0.0f)));
    return rgbOut"""+s[end:])
