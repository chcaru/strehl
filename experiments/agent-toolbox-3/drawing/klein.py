"""The outside model as one arm: FLUX.2 klein 4B (Apache-2.0, revision e7b7dc27f91deacad38e78976d1f2b499d76a294), offline, crops only.

    <venv python> klein.py            reads W/trial-in.png, trial-mask.png, torn-in.png, torn-mask.png; writes W/klein-<place>-<seed>.png"""
import os
import time

os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', DIFFUSERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', USE_HUB_KERNELS='NO', DO_NOT_TRACK='1')
import psutil                                                                                       # noqa: E402
import torch                                                                                        # noqa: E402
from diffusers import Flux2KleinInpaintPipeline                                                     # noqa: E402
from PIL import Image                                                                               # noqa: E402

W = 'G:/strehl-work/tb3-drawing/'
t = time.time()
pipe = Flux2KleinInpaintPipeline.from_pretrained(W + 'models/klein', torch_dtype=torch.bfloat16, use_safetensors=True, local_files_only=True)
pipe.to('cuda')
print('loaded in %.0f s' % (time.time() - t), flush=True)
text = 'extreme macro photograph of a transparent dragonfly wing on black, fine raised veins dividing the membrane into small cells, tiny scratches and dust, the veins continue unbroken'
for place in ('trial', 'torn'):
    im, m = Image.open(W + place + '-in.png').convert('RGB'), Image.open(W + place + '-mask.png').convert('L')
    for seed in (1, 2, 3):
        torch.cuda.reset_peak_memory_stats()
        t = time.time()
        o = pipe(prompt=text, image=im, mask_image=m, height=768, width=768, strength=1.0, num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator('cpu').manual_seed(seed)).images[0]
        torch.cuda.synchronize()
        print(place, seed, '%.1f s' % (time.time() - t), 'peak card %.1f GB' % (torch.cuda.max_memory_allocated() / 2 ** 30), flush=True)
        o.save(W + 'klein-%s-%d.png' % (place, seed))
print('peak of this process %.1f GB' % (psutil.Process().memory_info().peak_wset / 2 ** 30))
