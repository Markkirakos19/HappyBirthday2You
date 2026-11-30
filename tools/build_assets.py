"""Rebuilds the flower assets (about an hour) from render_rose.py.  usage: python tools/build_assets.py   (needs: pip install bpy pillow)"""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'assets')
FRAMES, FRAME, FINAL = 80, 1080, 1600
tmp = tempfile.mkdtemp()
def render(*a):
    subprocess.run([sys.executable, os.path.join(HERE, 'render_rose.py'), tmp, *map(str, a)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def save(src, dst, q=84):
    Image.open(os.path.join(tmp, src)).save(os.path.join(OUT, dst), 'WEBP', quality=q, method=6)
# bloom: one transparent image per frame, plus a sharper final frame
os.makedirs(os.path.join(OUT, 'bloom'), exist_ok=True)
def frame(i):
    t = i / (FRAMES - 1)
    render('head', t, FRAME, 24)
    save(f'head_{int(round(t*1000)):04d}.png', f'bloom/{i:03d}.webp', 84)
    print('frame', i, flush=True)
with ThreadPoolExecutor(2) as pool:
    list(pool.map(frame, range(FRAMES)))
render('head', 1.0, FINAL, 96); save('head_1000.png', 'rose.webp', 88)
render('leaf', 900, 64); save('leaf.png', 'leaf.webp', 88)
render('stem', 1600, 48); save('stem.png', 'stem.webp', 88)
render('petals', 220, 32)
for n in 'abcd': save(f'petal_{n}.png', f'petal-{n}.webp')
print('done')
