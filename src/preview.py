"""Bundle the Resolve exports for offline viewing. Repack PNG IDAT losslessly."""
import os,base64,json,csv,zlib,struct
from pathlib import Path
root=Path(__file__).resolve().parents[1]
tmp=Path(os.environ['T'])/'verified'
def image(name):
 p=(tmp/(name+'.png')).read_bytes()
 acc=p[:8];chunk=bytearray();pos=8
 while pos<len(p):
    n=int.from_bytes(p[pos:pos+4],'big')
    b=p[pos:pos+n+12];pos+=n+12
    if b[4:8]==b'IDAT':chunk+=b[8:-4];continue
    if chunk:
        data=zlib.decompress(chunk)
        body=b'IDAT'+zlib.compress(data,6)
        assert zlib.decompress(body[4:])==data
        acc+=struct.pack('>I',len(body)-4)+body+struct.pack('>I',zlib.crc32(body))
        chunk=bytearray()
    acc+=b
 return 'data:image/png;base64,'+base64.b64encode(acc).decode()
labels={'all':'五节点串联','Calibration':'校准','Basic':'基本 · 八项','noHS':'基本 · 高光和阴影归零','color':'自然饱和度与饱和度','Tone Curve':'曲线','HSL Color Mixer':'HSL 混色器','picker':'定向取色','Color Grading':'颜色分级','zero':'全部默认','reset':'重置'}
rows={r['name']+r['mode']:r for r in csv.DictReader((root/'validation/verified-check.csv').open())}
entries=[dict(name=labels[k]+(' · LogC3 模式' if m=='1' else ' · 709 模式'),url=image(k+m),row=rows[k+m]) for m in '01' for k in labels if k+m in rows]
page="""<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>Resolve 实测 · Camera Raw DCTL</title>
<style>*{box-sizing:border-box}body{background:#14171b;color:#faf9f5;max-width:1280px;margin:4vh auto;padding:0 3vw;font:16px -apple-system,"PingFang SC",sans-serif}header,footer{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px}h1{font-size:clamp(22px,2.2vw,32px);letter-spacing:-.6px}select{padding:10px;background:#252c31;color:white;font-size:16px;border:1px solid #67717a;border-radius:7px}main{position:relative;margin:12px 0 0;aspect-ratio:16/9;cursor:ew-resize;touch-action:none}img{position:absolute;width:100%;display:block;pointer-events:none}#line{position:absolute;height:100%;width:2px;background:white;box-shadow:0 0 4px black}span{position:absolute;top:.7em;background:#161b21dc;padding:6px 10px;border-radius:5px;font-size:13px}input{margin:12px 0;width:100%;accent-color:#7cd8c4}footer{font-size:14px;color:#acc1c6}p{font-size:14px;color:#a0aab1;line-height:1.7}</style>
<header><h1>Camera Raw DCTL · 实测对比</h1><select id=choice aria-label="调整项目"></select></header>
<main id=stage><img id=after alt="调整后"><img id=before alt="旁路"><div id=line></div><span style="left:1em">旁路</span><span style="right:1em">调整后</span></main>
<input aria-label="拖动分界线" id=split type=range value=50 step=.1>
<footer><b id=stats></b><div>拖动画面或滑块，对照相同位置</div></footer>
<p>图片来自 Resolve 的 3840 × 2160 静帧导出。测试图本身是 709，LogC3 选项用来检查另一条运算路径，不代表实拍 LogC3 经过显示转换的效果。静帧仅用于对照效果，播放性能另用原生 4K 动态素材测量。</p>
<script>const data=DATA;
before.src=BASE;
data.forEach((x,i)=>choice.add(new Option(x.name,i)));
function show(){const x=data[+choice.value];after.src=x.url;stats.textContent='变化像素 '+(+x.row.changed).toLocaleString()+'　·　中灰绿通道 128 → '+x.row.gray50}
function move(){before.style.clipPath='inset(0 '+(100-split.value)+'% 0 0)';line.style.left=split.value+'%'}
function drag(e){let b=stage.getBoundingClientRect();split.value=(e.clientX-b.x)/b.width*100;move()}
stage.onpointerdown=e=>{stage.setPointerCapture(e.pointerId);drag(e)};stage.onpointermove=e=>{if(stage.hasPointerCapture(e.pointerId))drag(e)};
choice.onchange=show;split.oninput=move;show();move()</script></html>"""
page=page.replace('BASE;',json.dumps(image('bypass0'))+';').replace('DATA;',json.dumps(entries,ensure_ascii=False)+';')
(root/'dist/Resolve-Compare.html').write_text(page)
