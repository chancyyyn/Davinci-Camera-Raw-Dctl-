from gpu import *
import time,csv,hashlib
sys.path.append('/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules')
import DaVinciResolveScript as dr
r=dr.scriptapp('Resolve')
pm=r.GetProjectManager()
p=pm.GetCurrentProject()
tl=p.GetCurrentTimeline()
chart=sys.argv[1]=='frames'
def check():
 assert pm.GetCurrentProject().GetName()=='RM Camera Raw V2 UHD25'
 assert p.GetCurrentTimeline().GetName()==('Tone Chart' if chart else 'Basic Tone 4K25')
 assert r.GetCurrentPage()=='fusion'
def acquire():
 check()
 c=r.Fusion().GetCurrentComp()
 assert not c.IsPlaying()
 d=c.MediaOut1.Input.GetConnectedOutput().GetTool()
 nodes=[]
 for k in reversed(range(5)):
    assert d.GetInput('DCTLs')=='RM_Camera_Raw_v2/'+path(k).name
    nodes.insert(0,d)
    d=d.Source.GetConnectedOutput().GetTool()
 assert d.Name=='MediaIn1'
 return c,nodes
def fields(k):
 n={'INT':0,'FLOAT':0,'BOX':0}
 for a,t,v in controls(k):
    if '.' in a:yield 'colorPickerParam0'+dict(r='Red',g='Green',b='Blue')[a[-1]]
    else:
        yield dict(INT='sliderIntParam',FLOAT='sliderFloatParam',BOX='comboBoxParam')[t]+str(n[t])
        n[t]+=1
c,nodes=acquire()
last={}
def adjust(mode,case,reload=False):
 check()
 c.Lock()
 try:
    for k,d in enumerate(nodes):
        off=k not in case
        if last.get(k)==(off,mode,case.get(k)):continue
        d.SetAttrs({'TOOLB_PassThrough':off})
        last[k]=(off,mode,case.get(k))
        row=case.get(k,ui(k)).copy()
        row[0]=mode
        for key,v in zip(fields(k),row):
            if abs(d.GetInput(key)-v)>1e-6:d.SetInput(key,v)
        if reload and not off:d.SetInput('reloadDCTLButton',1)
        for key,v in zip(fields(k),row):
            assert abs(d.GetInput(key)-v)<1e-5,(key,v,d.GetInput(key))
        assert bool(d.GetAttrs()['TOOLB_PassThrough'])==off
 finally:c.Unlock()
mix={0:[0,22,30,-15,-27,20,40,28],1:[0,.55,22,-65,55,37,12,45,12],2:[0,-37,28,-23,32,22,58,81,1,60,5,-8,4,6,-4,6,0,-4],3:ui(3,mxOrangeH=30,mxGreenS=-40,mxBlueL=-28),4:[0,222,34,-7,30,15,5,46,22,5,0,0,0,55,-12]}
zero={k:ui(k) for k in range(5)}
picker={3:ui(3,**{'mxPick.r':.9,'mxPick.g':.44,'mxPick.b':.1,'mxTS':-85})}
cases=[('bypass',0,{}),('zero',0,zero)]
for m in range(2):
 for k in range(5):cases.append((names[k],m,{k:mix[k]}))
 cases.extend([('color',m,{1:[m,0,0,0,0,0,0,45,12]}),('noHS',m,{1:[m,.55,22,0,0,37,12,45,12]}),('all',m,mix)])
cases.extend([('picker',0,picker),('reset',0,zero)])
if sys.argv[2]=='warm':
 adjust(0,zero,True)
 time.sleep(2)
 cases=[cases[0],cases[1],('Whites',0,{1:ui(1,btWhites=60)}),('Whites',1,{1:ui(1,btWhites=60)}),*[(names[k],m,{k:mix[k]}) for k in (2,3,4) for m in (0,1)],('all',0,mix),('all',1,mix),('bypassEnd',0,{})]
def play(f):
 print('source',c.MediaIn1.Output[c.CurrentTime].Width,'effect',nodes[-1].Output[c.CurrentTime].Width,c.GetPrefs('Comp.Interactive.Proxy'),c.GetAttrs()['COMPB_Proxy'])
 wr=csv.writer(f);wr.writerow(['name','mode','seconds','frame','playing'])
 for i,(label,m,u) in enumerate(cases):
    if len(sys.argv)>3 and label not in sys.argv[3:]:continue
    adjust(m,u)
    c.CurrentTime=6
    time.sleep(.5)
    # Force the first output through compilation before measuring.
    first=nodes[-1].Output[6]
    assert first.Width==3840
    c.CurrentTime=95+(i*31)%97
    time.sleep(.6)
    start=time.perf_counter();a=[]
    try:
        c.Play(False)
        while True:
            time.sleep(.25)
            pos=c.CurrentTime
            t=time.perf_counter()-start
            wr.writerow([label,m,round(t,5),pos,c.IsPlaying()])
            if t>=2:a.append((t,pos))
            if t>=7.2:break
    finally:c.Stop()
    f.flush()
    print(label,m,a[0][1],a[-1][1],round((a[-1][1]-a[0][1])/(a[-1][0]-a[0][0]),2),flush=True)
    time.sleep(.3)
def frames(f):
 global c,nodes
 folder=tmp/sys.argv[2];folder.mkdir(exist_ok=False)
 wr=csv.writer(f);wr.writerow(['name','mode','sha256'])
 for i,(label,m,u) in enumerate(cases):
    adjust(m,u,True);time.sleep(.9)
    c.CurrentTime=32+i
    time.sleep(.85)
    assert nodes[-1].Output[32+i].Width==1920
    assert pm.SaveProject()
    assert r.OpenPage('edit')
    try:
        time.sleep(1)
        tc='01:00:02:%02d'%i
        assert tl.SetCurrentTimecode(tc)
        time.sleep(1.2)
        assert tl.GetCurrentTimecode()==tc
        img=folder/(label+str(m)+'.png')
        assert p.ExportCurrentFrameAsStill(str(img))
        sha=hashlib.sha256(img.read_bytes()).hexdigest()
        print(label,m,sha[:12],flush=True)
        wr.writerow([label,m,sha]);f.flush()
    finally:
        r.OpenPage('fusion');time.sleep(1)
        c,nodes=acquire()
try:
 with open(sys.argv[2]+'.csv','x') as f:(frames if chart else play)(f)
finally:
 adjust(0,zero)
 pm.SaveProject()
