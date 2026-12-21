#!/usr/bin/env python3
"""Render template/kartun-reel.html menjadi MP4 1080x1920 30fps (audio hening).
Pakai: python3 render_kartun.py <reel.html> <out.mp4> [--frames 0,5,12]  (--frames = hanya simpan JPEG frame tsb)
Font @fontsource dicari di ./node_modules/@fontsource (jalankan: npm i @fontsource/fredoka @fontsource/amiri).
"""
import sys, os, subprocess, pathlib
from playwright.sync_api import sync_playwright

src, out = sys.argv[1], sys.argv[2]
frames_only = None
if '--frames' in sys.argv:
    frames_only = [float(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
fontdir = pathlib.Path(os.environ.get('FONTDIR', 'node_modules/@fontsource')).resolve()
html = pathlib.Path(src).read_text().replace('FONTDIR', 'file://' + str(fontdir))
tmp = pathlib.Path(out).with_suffix('.render.html').resolve()
tmp.write_text(html)
FPS = 30
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--allow-file-access-from-files'])
    pg = b.new_page(viewport={'width': 1080, 'height': 1920})
    pg.goto('file://' + str(tmp))
    pg.evaluate('document.fonts.ready')
    st = pg.evaluate("[...document.fonts].map(f=>f.family+':'+f.weight+':'+f.status)")
    pg.evaluate("Promise.all([...document.fonts].map(f=>f.load()))")
    st = pg.evaluate("[...document.fonts].map(f=>f.family+':'+f.weight+':'+f.status)")
    print('fonts', st)
    if any(not s.endswith('loaded') for s in st):
        sys.exit('FONT GAGAL DIMUAT')
    dur = pg.evaluate('window.REEL.durasi')
    if frames_only is not None:
        for t in frames_only:
            pg.evaluate(f'setT({t})')
            pg.screenshot(path=f'{out}-t{t:g}.jpg', type='jpeg', quality=88)
        b.close(); sys.exit(0)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-i', '-',
                           '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-shortest',
                           '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        pg.evaluate(f'setT({i / FPS})')
        ff.stdin.write(pg.screenshot(type='jpeg', quality=92))
    ff.stdin.close(); ff.wait()
    b.close()
tmp.unlink()
print('OK', out, dur, 'detik')
