from gpu import *
import numpy as np,csv
from PIL import Image
# Encode a 709-gamut synthetic scene as AWG3 LogC3 EI800, with white chips up to 8.0.
A=np.array([[.63132070,.27080047,.09787883],[.03681993,.79303698,.17014308],[.01736988,.14878905,.83384108]])
def encode(x):
    v=x@A.T
    return np.where(v>.010591,.247190*np.log10(5.555556*np.maximum(0,v)+.052272)+.385537,5.367655*v+.092809).astype('f')
def decode(x):
    return np.where(x>.149658,(10**((x-.385537)/.24719)-.052272)/5.555556,(x-.092809)/5.367655)@np.linalg.inv(A).T
scene=np.asarray(Image.open(root/'validation/astronaut.png').convert('RGB').resize((320,180)),dtype='f')/255
scene=scene**2.4
scene[:8]=np.geomspace(1/4096,8,320)[None,:,None]
scene[8:24,:96]=np.array([[.18,.18,.18],[.7,.34,.22],[.04,.13,.47],[1.,.02,0],[0.,1.,.12],[.1,.05,1.]]).repeat(16,0)
scenes=[scene.copy() for _ in range(8)]
for i,a in enumerate(scenes[1:7]):a[64:126,80+i*28:128+i*28]=3.
mix=[[1,15,15,-10,-15,13,26,15],[1,.45,12,-50,35,20,-10,25,5],[0,-25,15,-10,18,25,50,75,1,75,2,0,2,0,-3,4,0,-4],ui(3,mxOrangeS=-30,mxBlueL=-20),[0,220,18,-5,32,7,5,47,15,0,0,0,0,57,4]]
def apply(k,x,row):return gpu(k,x,[row])[0][0]
def render(q):
    # Simple display transform for reproducibility. Not a Resolve CST.
    a=np.maximum(0,decode(q))
    return (a/(1+a))**(1/2.4)
def join(x):return np.concatenate(x,0)
log=[encode(a) for a in scenes]
for k in [0,1]:
    log=[apply(k,x,mix[k]) for x in log]
    print(names[k],np.min(log),np.max(log),'repeat',np.max(abs(log[0]-log[-1])),flush=True)
    assert np.array_equal(log[0],log[-1])
y=render(join(log))
for k in [2,3,4]:y=apply(k,y,mix[k])
y=y.reshape(8,180,320,3)
print('display min/max',y.min(),y.max(),'repeat',abs(y[0]-y[-1]).max())
print('gray mean by frame',y[:,8:24,:16].mean((1,2,3)))
print('max adjacent static gray change',abs(np.diff(y[:,8:24,:16],axis=0)).max())
assert np.array_equal(y[0],y[-1])
src=render(encode(scene))
u=ui(3,mxTS=-65)
a=gpu(3,src,[u,ui(3,**{'mxPick.r':.82,'mxPick.g':.44,'mxPick.b':.16,'mxTS':-65})])[0]
print('gray picker max',abs(a[0]-src.astype('f')).max(),'warm target skin/blue MAE',*[abs(a[1,8:24,j:j+16]-src[8:24,j:j+16]).mean() for j in (16,32)])
