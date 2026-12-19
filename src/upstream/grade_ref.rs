fn bracket(values: &[f32], v: f32) -> (usize, f32) {
    let v = v.clamp(values[0], values[values.len() - 1]);
    let j = values
        .windows(2)
        .position(|w| v <= w[1])
        .unwrap_or(values.len() - 2);
    (j, (v - values[j]) / (values[j + 1] - values[j]))
}
#[derive(Clone,Copy,PartialEq)]
pub enum Region {
    Shadows,
    Midtones,
    Highlights,
    Global,
}

impl Region {
    /// Every wheel, in the order of Lightroom's view buttons after 3-Way. This
    /// is also the order the engine grades them in, and the order of its
    /// settings for a look's split toning: rendering relies on it.
    pub const ALL: [Region; 4] = [
        Region::Shadows,
        Region::Midtones,
        Region::Highlights,
        Region::Global,
    ];
 }
pub(crate) const SAMPLES: usize = 64;
const BLENDS: [f32; 5] = [0., 0.25, 0.5, 0.75, 1.];
const BALANCES: [f32; 17] = [
    -1., -0.88, -0.75, -0.62, -0.5, -0.38, -0.25, -0.12, 0., 0.12, 0.25, 0.38, 0.5, 0.62, 0.75,
    0.88, 1.,
];
const HUES: usize = 12;
const SATURATIONS: [f32; 5] = [0., 0.25, 0.5, 0.75, 1.];
/// Luminance slider positions, 0 being no change.
const LUMINANCES: [f32; 9] = [-1., -0.75, -0.5, -0.25, 0., 0.25, 0.5, 0.75, 1.];
/// Profile terms per region; Global's third is used by Global only.
const TERMS: usize = 3;
const SHAPED_TERMS: usize = 2;

static DATA: &[u8] = include_bytes!("color_grade_curves.bin");
// Offsets in f32 values, in the order the script writes the tables.
const GRID: usize = 0;
const GRID_LEN: usize = 3 * BLENDS.len() * BALANCES.len() * SAMPLES * SHAPED_TERMS;
const GLOBAL: usize = GRID + GRID_LEN;
const COEF: usize = GLOBAL + SAMPLES * TERMS;
const COEF_LEN: usize = 4 * HUES * (SATURATIONS.len() - 1) * 3 * TERMS;
const LUM: usize = COEF + COEF_LEN;
const LEN: usize = LUM + 4 * (LUMINANCES.len() - 1) * SAMPLES;

fn value(i: usize) -> f32 {
    debug_assert_eq!(DATA.len(), LEN * 4);
    let at = 4 * i;
    f32::from_le_bytes([DATA[at], DATA[at + 1], DATA[at + 2], DATA[at + 3]])
}

/// The region's block in the measured tables: the script writes Shadows, Midtones
/// and Highlights in that order, then Global in the tables that have it.
fn table(region: Region) -> usize {
    match region {
        Region::Shadows => 0,
        Region::Midtones => 1,
        Region::Highlights => 2,
        Region::Global => 3,
    }
}

/// Where Blending and Balance put a region's tint: its profiles at every sample.
type Profiles = [[f32; TERMS]; SAMPLES];

fn profiles(region: Region, blending: f32, balance: f32) -> Profiles {
    let mut out = [[0.; TERMS]; SAMPLES];
    if region == Region::Global {
        for (k, p) in out.iter_mut().enumerate() {
            *p = std::array::from_fn(|t| value(GLOBAL + k * TERMS + t));
        }
        return out;
    }
    let (i, u) = bracket(&BLENDS, blending);
    let (j, v) = bracket(&BALANCES, balance);
    let at = |b: usize, a: usize, k: usize, t: usize| {
        let cell = ((table(region) * BLENDS.len() + b) * BALANCES.len() + a) * SAMPLES + k;
        value(GRID + cell * SHAPED_TERMS + t)
    };
    for (k, p) in out.iter_mut().enumerate() {
        for (t, slot) in p.iter_mut().enumerate().take(SHAPED_TERMS) {
            *slot = at(i, j, k, t) * (1. - u) * (1. - v)
                + at(i + 1, j, k, t) * u * (1. - v)
                + at(i, j + 1, k, t) * (1. - u) * v
                + at(i + 1, j + 1, k, t) * u * v;
        }
    }
    out
}

/// The region's per-channel coefficients for `hue` (0–1, a turn) and `saturation` (0–1).
fn coefficients(region: Region, hue: f32, saturation: f32) -> [[f32; TERMS]; 3] {
    let f = hue.rem_euclid(1.) * HUES as f32;
    let (h0, w) = ((f as usize) % HUES, f.fract());
    let (s, u) = bracket(&SATURATIONS, saturation);
    // Saturation 0 has no tint; the table starts at 25.
    let at = |h: usize, s: usize, c: usize, t: usize| match s {
        0 => 0.,
        s => {
            let i = (((table(region) * HUES + h) * (SATURATIONS.len() - 1) + s - 1) * 3 + c)
                * TERMS
                + t;
            value(COEF + i)
        }
    };
    std::array::from_fn(|c| {
        std::array::from_fn(|t| {
            let hue_at = |s| at(h0, s, c, t) * (1. - w) + at((h0 + 1) % HUES, s, c, t) * w;
            hue_at(s) * (1. - u) + hue_at(s + 1) * u
        })
    })
}

/// log2 of the measured Luminance gains at `amount` (−1 to 1), Blending 50 and Balance 0.
fn luminance_log(region: Region, amount: f32) -> [f32; SAMPLES] {
    let (j, u) = bracket(&LUMINANCES, amount);
    let table = |i: usize| -> [f32; SAMPLES] {
        match i.cmp(&4) {
            std::cmp::Ordering::Equal => [0.; SAMPLES],
            order => {
                let row = if order == std::cmp::Ordering::Less {
                    i
                } else {
                    i - 1
                };
                let at = LUM + (table(region) * (LUMINANCES.len() - 1) + row) * SAMPLES;
                std::array::from_fn(|k| value(at + k).log2())
            }
        }
    };
    let (a, b) = (table(j), table(j + 1));
    std::array::from_fn(|k| a[k] * (1. - u) + b[k] * u)
}

/// The region's first profile, scaled to peak at 1: where it sits along the channel.
fn weight(region: Region, blending: f32, balance: f32) -> [f32; SAMPLES] {
    let p = profiles(region, blending, balance);
    let peak = p
        .iter()
        .map(|t| t[0])
        .fold(0f32, |m, v| if v.abs() > m.abs() { v } else { m });
    std::array::from_fn(|k| if peak == 0. { 0. } else { p[k][0] / peak })
}

fn argmax(v: &[f32]) -> usize {
    (0..v.len()).fold(0, |m, i| if v[i] > v[m] { i } else { m })
}

/// Linear interpolation of `table` at fractional sample `at`.
fn sample(table: &[f32; SAMPLES], at: f32) -> f32 {
    let at = at.clamp(0., (SAMPLES - 1) as f32);
    let i = (at as usize).min(SAMPLES - 2);
    let t = at - i as f32;
    table[i] * (1. - t) + table[i + 1] * t
}

fn encoded(k: usize) -> f32 {
    k as f32 / (SAMPLES - 1) as f32
}

/// The Luminance gains at `amount`, Blending and Balance: Luminance keeps the strength
/// it has at the default where the region's weight is the same, on the same side of
/// the weight's peak. Darkening keeps its gain there, lifts their encoded offset.
fn luminance(region: Region, amount: f32, blending: f32, balance: f32) -> [f32; SAMPLES] {
    let log = luminance_log(region, amount);
    let default = (blending - 0.5).abs() < 1e-4 && balance.abs() < 1e-4;
    if region == Region::Global || default {
        return log.map(f32::exp2);
    }
    let (w, w0) = (weight(region, blending, balance), weight(region, 0.5, 0.));
    let (peak, peak0) = (argmax(&w), argmax(&w0));
    let at: [f32; SAMPLES] = std::array::from_fn(|k| {
        let side = if k <= peak {
            0..peak0 + 1
        } else {
            peak0..SAMPLES
        };
        let seg: Vec<usize> = side.collect();
        let near = (0..seg.len())
            .min_by(|&a, &b| {
                (w0[seg[a]] - w[k])
                    .abs()
                    .total_cmp(&(w0[seg[b]] - w[k]).abs())
            })
            .unwrap_or(0);
        for (a, b) in [(near.wrapping_sub(1), near), (near, near + 1)] {
            if a < seg.len() && b < seg.len() {
                let (lo, hi) = (w0[seg[a]], w0[seg[b]]);
                if (lo - w[k]) * (hi - w[k]) <= 0. && lo != hi {
                    let t = (w[k] - lo) / (hi - lo);
                    return seg[a] as f32 + t * (seg[b] as f32 - seg[a] as f32);
                }
            }
        }
        seg[near] as f32
    });
    if amount < 0. {
        return std::array::from_fn(|k| sample(&log, at[k]).exp2());
    }
    let offset: [f32; SAMPLES] = std::array::from_fn(|k| encoded(k) * ((log[k] / 2.2).exp2() - 1.));
    std::array::from_fn(|k| match k {
        0 => log[0].exp2(),
        k => ((encoded(k) + sample(&offset, at[k])) / encoded(k)).powf(2.2),
    })
}

type Gains = [[f32; 3]; SAMPLES];

/// The grading curves for Shadows, Midtones, Highlights and Global settings (hue,
/// saturation, luminance), or `None` when they change nothing.
fn gains(settings: [[f32; 3]; 4], blending: f32, balance: f32) -> Option<Gains> {
    if settings.iter().all(|g| g[1] == 0. && g[2] == 0.) {
        return None;
    }
    let mut lum = [1f32; SAMPLES];
    let mut tint = [[1f32; 3]; SAMPLES];
    for (region, [hue, saturation, amount]) in Region::ALL.into_iter().zip(settings) {
        if amount != 0. {
            let l = luminance(region, amount, blending, balance);
            lum.iter_mut().zip(l).for_each(|(a, b)| *a *= b);
        }
        if saturation != 0. {
            let p = profiles(region, blending, balance);
            let c = coefficients(region, hue, saturation);
            for (g, a) in tint.iter_mut().zip(p) {
                for (ch, coef) in g.iter_mut().zip(c) {
                    *ch *= 1. + a.iter().zip(coef).map(|(a, c)| a * c).sum::<f32>();
                }
            }
        }
    }
    // Luminance first, then the tint on its result.
    let tint: [[f32; SAMPLES]; 3] = std::array::from_fn(|c| std::array::from_fn(|i| tint[i][c]));
    Some(std::array::from_fn(|k| {
        let after = (encoded(k).powf(2.2) * lum[k]).clamp(0., 1.).powf(1. / 2.2);
        std::array::from_fn(|c| lum[k] * sample(&tint[c], after * (SAMPLES - 1) as f32).max(0.))
    }))
}


struct ChannelCurves { gain: Gains }
impl ChannelCurves {
    pub(crate) fn apply(&self, p: [f32; 3]) -> [f32; 3] {
        std::array::from_fn(|c| self.channel(c, p[c]))
    }
    /// Channel `c` of linear ProPhoto RGB through its curve.
    fn channel(&self, c: usize, v: f32) -> f32 {
        let at = v.clamp(0., 1.).powf(1. / 2.2) * (SAMPLES - 1) as f32;
        let i = (at as usize).min(SAMPLES - 2);
        let t = at - i as f32;
        v * (self.gain[i][c] * (1. - t) + self.gain[i + 1][c] * t)
    }

}
fn calc(s:&[i32], pixels:&[[f32;3]], out:&mut Vec<[f32;3]>) {
 let settings=std::array::from_fn(|r| [s[3*r] as f32/360.,s[3*r+1] as f32/100.,s[3*r+2] as f32/100.]);
 let curve=gains(settings,s[12] as f32/100.,s[13] as f32/100.).map(|gain| ChannelCurves{gain});
 for &p in pixels {out.push(curve.as_ref().map_or(p,|c|c.apply(p)));}
}

fn main(){
 let p=std::fs::read("pro.f32").unwrap();
 let pixels:Vec<[f32;3]>=p.chunks_exact(12).map(|row|std::array::from_fn(|i|f32::from_le_bytes(row[4*i..4*i+4].try_into().unwrap()))).collect();
 let s:Vec<_>=std::fs::read("ui.i32").unwrap().chunks_exact(4).map(|x|i32::from_le_bytes(x.try_into().unwrap())).collect();
 let mut out=Vec::new();
 for row in s[1..].chunks_exact(s[0] as usize){calc(&row[1..],&pixels,&mut out);}
 use std::io::Write;
 let mut f=std::io::BufWriter::new(std::fs::File::create("ref.f32").unwrap());
 for x in out.into_iter().flatten(){f.write_all(&x.to_le_bytes()).unwrap();}
}
