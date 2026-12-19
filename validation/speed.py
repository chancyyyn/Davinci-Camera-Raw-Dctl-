from gpu import *
from PIL import Image
import numpy as np
src=np.asarray(Image.open(root/'validation/astronaut.png').convert('RGB').resize((3840,2160)),dtype='f')/255
def bench(k,values,compare=False):
    u=ui(k,**values)
    print(names[k],values,flush=True)
    a,t=gpu(k,src,[u]*3)
    print('ms',np.round(t,3),'repeat max',np.max(abs(a[2]-a[0])),flush=True)
    if compare:
        b,t=gpu(k,src,[u]*3,slow=True)
        delta=abs(b[-1]-a[-1])
        print('full ms',np.round(t,3),'mean/max',delta.mean(),delta.max(),flush=True)
bench(2,dict(tcShadows=36,tcDarks=-16,tcLights=20,tcHighlights=-32,tcPreset=1),True)
bench(2,dict(tcShadows=100,tcDarks=-100,tcLights=100,tcHighlights=-100,tcSplit0=10,tcSplit1=26),True)
for m in (0,1):
    bench(1,dict(btMode=m,btVibrance=50,btSaturation=25),True)
    bench(1,dict(btMode=m,btWhites=50))
    bench(1,dict(btMode=m,btEv=.55,btContrast=22,btHighlights=-65,btShadows=55,btWhites=37,btBlacks=12,btVibrance=45,btSaturation=12))
bench(0,dict(cc0=53,ccTint=-30,cc5=-30))
bench(3,{'mxPick.r':.9,'mxPick.g':.44,'mxPick.b':.1,'mxTS':-85})
bench(4,dict(hiH=50,hiS=35,shH=210,shS=32))
