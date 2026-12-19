from gpu import *
import csv,json,numpy as np,metrics
chart=json.load(open("synthetic-d65.json"))['cases']
cases=json.load(open("cases.json"))['cases']
groups=np.array([p['group'] for p in json.load(open("layout.json"))['patches']])
mask=groups!='wide'
assert mask.sum()==344
def lab(rgb):
    return metrics.lab(np.clip(rgb,0,1)@metrics.SRGB_TO_PRO.T)
def lin(name):
    x=np.array(chart[name],float)/65535
    return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def params(grade):
    if not grade:
        return [kind+'Adjustment'+band for band in 'Red Orange Yellow Green Aqua Blue Purple Magenta'.split()
                for kind in ('Hue','Saturation','Luminance')]
    return ['SplitToningShadowHue','SplitToningShadowSaturation','ColorGradeShadowLum',
            'ColorGradeMidtoneHue','ColorGradeMidtoneSat','ColorGradeMidtoneLum',
            'SplitToningHighlightHue','SplitToningHighlightSaturation','ColorGradeHighlightLum',
            'ColorGradeGlobalHue','ColorGradeGlobalSat','ColorGradeGlobalLum',
            'ColorGradeBlending','SplitToningBalance']

with open('acr.csv','w') as f:
 w=csv.writer(f)
 w.writerow('module case mean_DE00 p95 max skin gray unchanged'.split())
 for i,keys in enumerate(['ShadowTint RedHue RedSaturation GreenHue GreenSaturation BlueHue BlueSaturation'.split(),['Vibrance','Saturation'],'ParametricHighlights ParametricLights ParametricDarks ParametricShadows ParametricShadowSplit ParametricMidtoneSplit ParametricHighlightSplit'.split(),params(False),params(True)]):
    rows={}
    for case in cases:
        k=case['name'];s=case.get('settings',{})
        if k.startswith(('look-','rgb-table-','cube-')) or k not in chart or not s or not set(s).issubset(keys):continue
        row=ui(i)
        offset=7 if i==1 else 1
        for j,a in enumerate(keys):
            if a in s:row[offset+j]=int(s[a])
        if i==4 and all(a.startswith('SplitToning') for a in s):row[-2]=100
        rows[k]=row
    if not rows:continue
    src=lin('default')
    out=gpu(i,src**(1/2.4),list(rows.values()))[0][:,0]
    scores={}
    for k,y in zip(rows,out):
        truth=lab(lin(k))
        err=metrics.de00(lab(np.maximum(y.astype(float),0)**2.4),truth)
        off=metrics.de00(lab(src),truth)[mask].mean()
        e=err[mask]
        scores[k]=(e.mean(),off)
        w.writerow([names[i],k]+[f'{x:.6f}' for x in (e.mean(),np.percentile(e,95),e.max(),err[groups=='skin'].mean(),err[groups=='ramp'].mean(),off)])
    a=np.array(list(scores.values()))
    print(names[i],len(a),'mean, median, worst',a[:,0].mean(),np.median(a[:,0]),max(scores.items(),key=lambda t:t[1][0]),'improved',sum(a[:,0]<a[:,1]),'baseline mean',a[:,1].mean())
