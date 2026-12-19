from gpu import *
src=root/'src/upstream'
def part(name,*ranges):
    a=(src/(name+'.rs')).read_text().splitlines(True)
    return ''.join(''.join(a[i-1:j]) for i,j in ranges)
text='''#![allow(unused_imports,dead_code)]
mod camera_profiles {
pub const RGB_TO_PRO:[[f32;3];3]=[[0.529345,0.330072,0.140583],[0.098374,0.873462,0.028164],[0.016883,0.117673,0.865444]];
pub const PRO_TO_RGB:[[f32;3];3]=[[2.034075,-0.727334,-0.306742],[-0.228813,1.231731,-0.002918],[-0.008570,-0.153286,1.161856]];
}
mod model {pub mod recipe {
pub struct Hdr;impl Hdr{pub fn is_active(&self)->bool{false}}
pub struct Recipe{pub hsl:[[f32;3];8],pub saturation:f32,pub vibrance:f32,pub hdr:Hdr}
}}
'''
text+='mod color {\n'+part('color_mod',(11,17),(40,59))+'pub mod curve {\n'+part('curve',(253,308),(379,516))+'''
pub fn lut(xs:&[f32],ys:&[f32])->Vec<f32>{
 let points:Vec<_>=xs.iter().zip(ys).map(|(a,b)|[*a/255.,*b/255.]).collect();
 let s=NaturalSpline::new(&points);
 (0..=4096).map(|i|s.evaluate(i as f32/4096.)).collect()
}
}}\n'''
for name in ['calibration','color_mixer','tone_lut']:
    text+=f'#[path="{src}/{name}.rs"] mod {name};\n'
text+='mod parametric {\n'+part('parametric',(1,19),(33,203)).replace('include_bytes!("','include_bytes!("'+str(src)+'/')+'}\n'
grade=(src/'grade_ref.rs').read_text().split('fn main()')[0].replace('fn calc(','pub fn calc(')
text+='mod grading {\n'+re.sub('include_bytes!\\("[^"]+"',f'include_bytes!("{src}/color_grade_curves.bin"',grade)+'}\n'
text+=(root/'validation/refbody.rs').read_text()
(tmp/'reference.rs').write_text(text)
sp.run([os.environ.get('RC','rustc'),'--edition=2024','-O',tmp/'reference.rs','-o',tmp/'reference'],check=True)
