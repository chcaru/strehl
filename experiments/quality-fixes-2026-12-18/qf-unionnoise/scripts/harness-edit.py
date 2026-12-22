p=r'C:/strehl-scratch/impl/qf-unionnoise/harness/crates/strehl-core/src/pyramid-lifted-arm-plant.rs'
s=open(p,encoding='utf-8',newline='').read()
a="let mut m = BandMerge::new(w, h, 12, MergeConfig::default())\r\n" if '\r\n' in s else "let mut m = BandMerge::new(w, h, 12, MergeConfig::default())\n"
assert s.count(a)==1
nl='\r\n' if '\r\n' in s else '\n'
s=s.replace(a,"let env = |k: &str, d: f32| std::env::var(k).map(|v| v.parse().unwrap()).unwrap_or(d);"+nl+"let base = MergeConfig::default();"+nl+
"let cfg = MergeConfig { exponent: env(\"PLANT_EXPONENT\", base.exponent), sharpen_per_octave: env(\"PLANT_SHARPEN\", base.sharpen_per_octave), gate: env(\"PLANT_GATE\", base.gate), ..base };"+nl+
"let mut m = BandMerge::new(w, h, 12, cfg)"+nl)
b='vd.join(format!("out-s{r}-{name}.f32"))'
assert s.count(b)==1
s=s.replace(b,'vd.join(format!("out-s{r}-{name}{}.f32", std::env::var("PLANT_SUFFIX").unwrap_or_default()))')
open(p,'w',encoding='utf-8',newline='').write(s)
