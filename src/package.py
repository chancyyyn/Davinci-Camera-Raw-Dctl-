"""Build an unsigned local package and verify extracted payload against the source."""
from pathlib import Path
from xml.etree import ElementTree as ET
import markdown,zipfile,subprocess as sp,shutil,tempfile,os
root=Path(__file__).resolve().parents[1]
out=root/'dist'
folder=root/'RM_Camera_Raw_v2'
base='Camera-Raw-DCTL-2.0.0'
out.mkdir(exist_ok=True)
pkg=out/(base+'-macOS.pkg')
zipname=out/(base+'.zip')
assert not pkg.exists() and not zipname.exists()
work=Path(tempfile.mkdtemp(prefix='rmv2-package-'))
print(work)
os.chdir(work)
def run(*cmd):sp.run(cmd,check=True)
shutil.copytree(folder,'payload/'+folder.name)
Path('resources').mkdir()
shutil.copyfile(root/'README.md','resources/README.md')
html=markdown.markdown((root/'README.md').read_text(),extensions=['tables','fenced_code'])
Path('resources/README.html').write_text("""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>body{font:14px -apple-system,"PingFang SC",sans-serif;line-height:1.6;margin:16px}h1{font-size:21px}h2{font-size:18px;margin-top:22px}code{font:12px Menlo,monospace;overflow-wrap:anywhere}table{border-collapse:collapse;font-size:13px}th,td{padding:5px;text-align:left;vertical-align:top;border:1px solid #888}</style></head><body>"""+html+'</body></html>')
run('pkgbuild','--root','payload','--identifier','com.github.chancyyyn.camera-raw.dctl.v2','--version','2.0.0','--ownership','recommended','--install-location','/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT','raw.pkg')
run('pkgutil','--expand','raw.pkg','component')
f=Path('component/PackageInfo')
f.write_text(f.read_text().replace('overwrite-permissions="true"','overwrite-permissions="false"'))
run('pkgutil','--flatten','component','Tools.pkg')
run('productbuild','--synthesize','--package','Tools.pkg','distribution.xml')
d=ET.parse('distribution.xml')
node=d.getroot()
node.insert(0,ET.Element('title'))
node[0].text='Camera Raw DCTL 2.0.0 · DaVinci Resolve Studio 21'
node.insert(1,ET.Element('readme',{'file':'README.html','mime-type':'text/html'}))
d.write('installer.xml',encoding='utf-8',xml_declaration=True)
run('productbuild','--distribution','installer.xml','--package-path','.','--resources','resources','preview.pkg')
run('pkgutil','--expand','preview.pkg','product')
shutil.copyfile('resources/README.md','product/Resources/README.md')
run('pkgutil','--flatten','product',pkg)
run('pkgutil','--expand-full',pkg,'verify')
run('diff','-qr',folder,next(Path('verify').rglob(folder.name)))
for ext in ('md','html'):
 assert Path('verify/Resources/README.'+ext).read_bytes()==Path('resources/README.'+ext).read_bytes()
with zipfile.ZipFile(zipname,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for f in [root/'README.md',*sorted(folder.glob('*'))]:
    z.write(f,f.relative_to(root))
with zipfile.ZipFile(zipname) as z:
 assert z.testzip() is None
 for n in z.namelist():assert z.read(n)==(root/n).read_bytes()
print('ZIP, pkg payload, Markdown and installer readme verified')
