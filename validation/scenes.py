from gpu import *
import math
import json,numpy as np,csv
tests=json.loads((root/'validation/reference/scene-probes.json').read_text())['cases']
Y=np.array([.2880402,.7118741,.0000857])
def unpack(n):
    data=(root/'validation/reference'/f'scene{n}.dng').read_bytes()
    a,b=struct.unpack_from('<ii',data,514)
    mosaic=np.frombuffer(data[628:],'<u2').reshape(256,384)/65535*2**(a/b)
    y,x=np.indices(mosaic.shape)
    def conv(p):
        p=np.pad(p,1,'reflect')
        return sum(p[j:j+256,i:i+384]*(2-(i%2==0))*(2-(j%2==0)) for j in range(3) for i in range(3))
    def channel(mask):
        mask=mask.astype(float)
        return np.where(mask,mosaic,conv(mask*mosaic)/conv(mask))
    return np.stack([channel(m) for m in [(x%2+y%2)==0,(x%2+y%2)==1,(x%2+y%2)==2]],2),a/b
def blocks(img):
    return (img@Y).reshape(16,16,24,16).mean((1,3)).ravel()
def enc(x):return np.clip(x,0,1)**(1/1.8)
def errors(a,b,a0,b0):
    select=(np.minimum.reduce([a,b,a0,b0])>1/4096)&(np.maximum(b,b0)<.9)
    d=abs(enc(a)-enc(b))
    ev=abs(np.log2(a[select]/a0[select])-np.log2(b[select]/b0[select]))
    return [d.mean(),d.max(),ev.mean(),int(select.sum())]
data=json.load(open('reference/scene-probes.json'))
vals=[];ranges={};params=[];cases=[]
for name,probe in data['probes'].items():
    if 'values' not in probe:continue
    v=probe['values']; base=probe['baseline_exposure']
    ranges[name]=slice(len(vals),len(vals)+len(v))
    vals.extend([(round(y*65535/2**base)*2**base/65535,)*3 for y in v])
for name,case in tests.items():
    if case['probe'] not in ranges or 'mask' in name:continue
    probe=data['probes'][case['probe']]
    base=probe['baseline_exposure']
    minimum=math.log2(min(probe['background'],min(probe['values'])))
    e,w,b=[float(case['settings'].get(k+'2012',0)) for k in ['Exposure','Whites','Blacks']]
    for tag,extra in [('DNG',[1,base,minimum]),('fixed',[2])]:
        cases.append((name,e,w,b,case,tag))
        params.append([2,e,0,0,0,w,b,0,0,*extra])
stats={}
with open('scene-v2.csv','w') as f:
 wr=csv.writer(f);wr.writerow('case EV whites blacks method MAE max'.split())
 for (name,e,w,b,case,tag),out in zip(cases,gpu(1,vals,params)[0][:,0]):
    v=out[ranges[case['probe']]].mean(axis=1)
    d=abs(enc(v)-enc(case['camera_raw']))
    wr.writerow([name,e,w,b,tag,d.mean(),d.max()])
    if not w and not b:stats.setdefault((tag,e),[]).extend(d)
for key,a in stats.items():print(key,len(a),np.mean(a),max(a))
with open('scene-HS.csv','w') as f:
 wr=csv.writer(f);wr.writerow('scene control mae max effect_EV count'.split())
 for n in (1,3,4):
    p,_=unpack(n)
    params=[[2,0,0,h,s,0,0,0,0,2] for h,s in [(0,0),(0,100),(0,-50),(-100,0),(50,0)]]
    y=gpu(1,p,params)[0]
    def target(k):return np.array(tests[f'scene{n}/'+k]['camera_raw'])
    for i,k in enumerate(['S+100','S-50','H-100','H+50']):
        wr.writerow([n,k,*errors(blocks(y[i+1]),target(k),blocks(y[0]),target('default'))])
