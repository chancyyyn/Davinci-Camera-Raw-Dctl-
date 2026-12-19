from gpu import *
import numpy as np, runpy,csv
rng=np.random.default_rng(420)
pixels=rng.random((4096,3),dtype='f')
P=np.array([[.529345,.330072,.140583],[.098374,.873462,.028164],[.016883,.117673,.865444]],dtype='f')
pro=pixels@P.T
def ref(tag,img,rows):
    img.astype('<f4').tofile(tmp/'pixels')
    np.array([[tag,*row,*([0]*(32-len(row)))] for row in rows],'<f4').tofile(tmp/'settings')
    sp.run([tmp/'reference'],cwd=tmp,check=True)
    return np.fromfile(tmp/'results','<f4').reshape(len(rows),-1,3)
def error(key,out,y):
    e=np.abs(out-y)
    print(key,len(e),'mean p99 max',*(format(v,'.6g') for v in (e.mean(),np.percentile(e,99),e.max())),np.unravel_index(e.argmax(),e.shape)[0],flush=True)
def settings(tag):
    s=lambda n:list(rng.integers(-100,101,n))
    if tag==0:return [[3]+s(7) for i in range(32)]
    if tag in (1,5):return [ui(1,btSaturation=a,btVibrance=b) for a,b in [(0,-100),(0,100),(0,-87),(100,0),(-100,0),(-42,65),(62,-35)]+[s(2) for i in range(18)]]
    if tag==2:
        return [[3,*s(4),*sorted(rng.choice(np.arange(8,94),3,False)),i%3,rng.integers(0,101),10,-14,27,-4,-8,7,12,-4] for i in range(24)]+[[3,*s(4)]+ui(2)[5:] for i in range(32)]+[ui(2,rmSpace=3,tcPreset=1),ui(2,rmSpace=3,tcPreset=2)]
    if tag==3:return [[0]+s(24)+ui(3)[25:] for i in range(24)]
    if tag==4:return [[3]+sum([[int(rng.integers(360)),int(rng.integers(101)),*s(1)] for j in range(4)],[])+[int(rng.integers(101)),*s(1)] for i in range(24)]
for tag in range(6):
    rows=settings(tag)
    rec=tag in (3,5)
    refout=ref(tag,pixels if rec else pro,rows)
    k=1 if tag==5 else tag
    data=pixels**(1/2.4) if rec else pro
    out=gpu(k,data,[u+[9] for u in rows] if tag==1 else rows)[0][:,0]
    if rec:out=np.sign(out)*abs(out)**2.4
    error(['cal','sceneSV','curve','HSL','grade','renderedSV'][tag],out,refout)
    if tag==2:
        error('preset',out[-2:],refout[-2:])
        error('parametric',out[24:-2],refout[24:-2])
        error('curve-fast',out,gpu(k,data,rows,True)[0][:,0])
    if tag==1:error('SV-fast',out,gpu(k,data,[u+[9] for u in rows],True)[0][:,0])
edge=rng.uniform(-.05,1.2,(64,64,3)).astype('f')
edge[:8]=np.linspace(-.05,1.2,512).reshape((8,64,1))
for k in range(5):
    rows=[ui(k),[1]+ui(k)[1:]]
    for m in range(2):
        for sign in (-1,1):
            row=settings(k)[0]
            if k==1:row=[m,5*sign]+[sign*100]*7
            if k==2:row[1:5]=[sign*100]*4
            row[0]=m
            rows.append(row)
    y=gpu(k,edge,rows)[0]
    assert np.array_equal(y[0],edge) and np.array_equal(y[1],edge)
    print('bounds',names[k],y.min(),y.max())
