use color::{mul,srgb_decode,srgb_encode};
use camera_profiles::{RGB_TO_PRO,PRO_TO_RGB};
fn lut(a:&[f32],x:f32)->f32{
 let f=x.clamp(0.,1.)*4096.;let i=(f as usize).min(4095);
 a[i]+(a[i+1]-a[i])*(f-i as f32)
}
fn main(){
 let read=|name|std::fs::read(name).unwrap().chunks_exact(4).map(|x|f32::from_le_bytes(x.try_into().unwrap())).collect::<Vec<_>>();
 let a=read("pixels");let pp:Vec<[f32;3]>=a.chunks_exact(3).map(|p|p.try_into().unwrap()).collect();
 let mut out:Vec<[f32;3]>=vec![];
 for row in read("settings").chunks_exact(33){
  let u=&row[1..];
  match row[0] as i32{
   0=>{let cal=calibration::Calibration::new(std::array::from_fn(|i|[u[2+2*i]/100.,u[3+2*i]/100.]),u[1]/100.);
       for &p in &pp { out.push(mul(RGB_TO_PRO,cal.apply(mul(PRO_TO_RGB,p)))); }}
   1=>{let vib=color_mixer::RawVibrance::new(u[7]/100.);
       for &p in &pp {let q=color_mixer::apply_raw_saturation(p,u[8]/100.);out.push(vib.as_ref().map_or(q,|v|v.apply(q)));}}
   2=>{
     let par=parametric::curve([u[4]/100.,u[3]/100.,u[2]/100.,u[1]/100.],[u[5]/100.,u[6]/100.,u[7]/100.]);
     let ps=match u[8] as i32{1=>[22.,56.,196.],2=>[16.,50.,202.],_=>[32.,64.,192.]};
     let master=color::curve::lut(&[0.,32.,64.,128.,192.,255.],&[u[10],ps[0],(ps[1]+u[11]).clamp(0.,255.),128.+u[12],(ps[2]+u[13]).clamp(0.,255.),255.+u[14]]);
     let channels:Vec<_>=(15..18).map(|i|color::curve::lut(&[0.,128.,255.],&[0.,128.+u[i],255.])).collect();
     for &p in &pp{
       let rgb=p.map(srgb_encode);
       let q=par.as_ref().map_or(rgb,|v|v.apply(rgb));
       let q=if u[8]!=0.||u[10..15].iter().any(|x|*x!=0.){color::curve::apply_master(q,|x|lut(&master,x),u[9]/100.)}else{q};
       out.push(std::array::from_fn(|i|srgb_decode(lut(&channels[i],q[i]))));
     }
   }
   3|5=>{
      let hsl=if row[0]==3.{std::array::from_fn(|b|std::array::from_fn(|c|u[1+b*3+c]/100.))}else{[[0.;3];8]};
      let recipe=model::recipe::Recipe{hsl, saturation:if row[0]==5.{u[8]/100.}else{0.},vibrance:if row[0]==5.{u[7]/100.}else{0.},hdr:model::recipe::Hdr};
      let mix=color_mixer::ColorMixer::for_source(&recipe,row[0]==5.).unwrap();
      for &p in &pp {out.push(mix.apply(p));}
   }
   4=>{grading::calc(&u[1..15].iter().map(|x|*x as i32).collect::<Vec<_>>(),&pp,&mut out);}
   _=>unreachable!()
  }
 }
 std::fs::write("results",out.iter().flatten().flat_map(|v|v.to_le_bytes()).collect::<Vec<_>>()).unwrap();
}
