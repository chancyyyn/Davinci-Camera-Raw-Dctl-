import sys,os,struct,re,subprocess as sp
from pathlib import Path
root=Path(__file__).resolve().parents[1]; dest=root/'RM_Camera_Raw_v2'
import tempfile
tmp=Path(os.environ['T']) if 'T' in os.environ else Path(tempfile.mkdtemp(prefix='rm-v2-'))
names=['Calibration','Basic','Tone Curve','HSL Color Mixer','Color Grading']
def path(k):return next(dest.glob('*'+names[k]+'.dctl'))
def expand(k):
    return re.sub(r'#include "([^"]+)"',lambda m:(dest/m[1]).read_text(),path(k).read_text())
def controls(k):
    a=[]
    for q in re.findall(r'^DEFINE_UI_PARAMS\((.*)\)',path(k).read_text(),re.M):
        b=[x.strip() for x in q.split(',')]
        if 'COLOR_PICKER' in b[2]:
            a.extend([(b[0]+'.'+c,'FLOAT',float(z.rstrip('f'))) for c,z in zip('rgb',b[3:])])
        else:a.append((b[0],b[2].split('_')[-1],float(b[3])))
    return a
def ui(k,**values):
    assert set(values)<=set(n for n,_,_ in controls(k)),values
    return [values.get(n,v) for n,_,v in controls(k)]
def shader(k,slow=False):
    s=expand(k)
    s=re.sub(r'^DEFINE_UI_PARAMS.*$','',s,flags=re.M)
    s=re.sub(r'(__DEVICE__ float3 transform\([^)]*)\)',r'\1,constant float* ui)',s)
    for i,(n,t,v) in enumerate(controls(k)):
        s=re.sub(r'\b'+re.escape(n)+r'\b',f'ui[{i}]' if t=='FLOAT' else f'int(ui[{i}])',s)
    if k==1:
        s=s.replace('    int colorOn=', '''    if(ui[9]==9.0f)return svScene(src,ui[8]/100.0f,ui[7]/100.0f);
    if(ui[9]==10.0f)return svRendered(src,ui[8]/100.0f,ui[7]/100.0f);
    int colorOn=''')
        s=s.replace('if(toneOff && !colorOn) return src;', 'if(ui[9]==0.0f && toneOff && !colorOn)return src;')
        s=s.replace('    int mode=int(ui[0]);', '    if(ui[9]==1.0f){ btSensor=ui[10];btPeak=ui[10];btP99=ui[10]-1.0f;btP01=ui[11];btDark=ui[11];btBlackMin=ui[11]; } int mode=int(ui[0]);')
    if slow and k==2:s=s.replace('if(simd_min(worst)>-0.015624f)', 'if(false)')
    if slow and k==1:s=s.replace('if(t==0.0f)return a;','').replace('if(t==1.0f)return b;','')
    prefix=(root/'validation/prefix.metal').read_text()
    arg='Tex{pixels,w,0},Tex{pixels,w,1},Tex{pixels,w,2}' if k==1 else 'p.x,p.y,p.z'
    return prefix+s+'''
kernel void render(device const packed_float3* pixels [[buffer(0)]], device packed_float3* out [[buffer(1)]],constant float* ui [[buffer(2)]],uint i [[thread_position_in_grid]]){
 int w=int(ui[40]),h=int(ui[41]);float3 p=pixels[i];
 out[i]=transform(w,h,i%w,i/w,'''+arg+''',ui);
}'''
def gpu(k,img,params,slow=False):
    import numpy as np
    img=np.asarray(img,dtype='<f4')
    if img.ndim==2:img=img[None,:,:]
    h,w,_=img.shape
    img.tofile(tmp/'p')
    (tmp/'run.metal').write_text(shader(k,slow))
    (tmp/'ui').write_bytes(struct.pack('<i',42)+b''.join(struct.pack('<42f',*x,*([0.]*(40-len(x))),w,h) for x in params))
    a=sp.run([tmp/'metal','run.metal','p','ui','out'],cwd=tmp,capture_output=True,text=True)
    if a.returncode:raise ValueError((a.stdout+a.stderr)[:1450])
    data=np.fromfile(tmp/'out','<f4').reshape(len(params),h,w,3)
    assert np.isfinite(data).all(),k
    return data,[float(t) for t in re.findall(r'GPU ms ([0-9.]+)',a.stdout)]
if __name__=='__main__':
    import numpy as np
    sys.path.append('/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules')
    import DaVinciResolveScript as dr
    r=dr.scriptapp('Resolve')
    for k in range(5):
        err=r.ValidateDCTL(expand(k));print(names[k],str(err)[:490] if err else 'OK',flush=True)
        a=np.random.default_rng(7).random((4,33,3),dtype='f')
        p=ui(k);p[1]=1 if k==1 else 55
        if k==4:p[2]=20
        try:
            y,_=gpu(k,a,[ui(k),p])
            print('zero',np.max(abs(y[0]-a)),'change',np.mean(abs(y[1]-a)),flush=True)
        except Exception as e:print(str(e)[:790])
