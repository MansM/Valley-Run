"""Makes the YouTube thumbnails of the second film from the pictures of game/test/thumbnail_valley.txt and thumbnail.txt:   <venv python> tools/thumbnail.py
-> renders/check game/thumbnail ....jpg (1920 x 1080, less than 2 MB, as YouTube wants them), with the word and without, and build/thumb_small.png: how they look in a list on a phone"""
import glob, os, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = R+'/game/Saved/Test/'; W, H = 1920, 1080
VIEWS = {'thumbnail_valley/exposure': ('valley', (0, 0, 1, 1), '550 MPH'), 'thumbnail/g3': ('tanker and F-16', (.035, 0, 1, .965), 'CONTACT'), 'thumbnail/f3': ('F-16 from the front', (.055, .0, 1., .945), 'CONTACT')}          # picture, or folder with partial pictures -> name, part of it that is used, word. The jet does 245 m/s = 548 mph there
def font(size):
    try: f = ImageFont.truetype('bahnschrift.ttf', size); f.set_variation_by_name('Bold Condensed'); return f          # comes with Windows
    except OSError: return ImageFont.truetype(R+'/film/fonts/DejaVuSansCondensed-Bold.ttf', round(size*.86))
def exposure(folder):
    """joins the partial pictures of one exposure, in linear light"""
    F = sorted(glob.glob(folder+'/*.png')); s = 0.
    with ThreadPoolExecutor(6) as E:
        for v in E.map(lambda f: (np.asarray(Image.open(f).convert('RGB'), np.float32)/255)**2.2, F): s = s+v
    print(len(F), 'partial pictures'); return Image.fromarray((np.clip(s/len(F), 0, 1)**(1/2.2)*255+.5).astype(np.uint8))
def picture(name, part):
    m = exposure(T+name) if os.path.isdir(T+name) else Image.open(T+name+'.png').convert('RGB'); w, h = m.size; m = m.crop(tuple(round(v) for v in (part[0]*w, part[1]*h, part[2]*w, part[3]*h))).resize((W, H), Image.LANCZOS)
    m = ImageEnhance.Brightness(m).enhance(1.06); m = ImageEnhance.Contrast(m).enhance(1.10); m = ImageEnhance.Color(m).enhance(1.12); return m.filter(ImageFilter.UnsharpMask(1.2, 28, 2))
def word(m, text, size=330):
    f = font(size); l, t, r, b = f.getbbox(text); x, y = 84-l, H-78-b; s = Image.new('L', m.size, 0); ImageDraw.Draw(s).text((x+4, y+8), text, 255, f); s = s.filter(ImageFilter.GaussianBlur(20)).point(lambda v: min(255, int(v*.9)))
    m = Image.composite(Image.new('RGB', m.size, (6, 10, 18)), m, s); d = ImageDraw.Draw(m); d.text((x, y), text, (255, 255, 255), f); return m
def save(m, name):
    p = f'{R}/renders/check game/{name}.jpg'
    for q in range(95, 60, -3):
        m.save(p, quality=q, subsampling=0, optimize=True)
        if os.path.getsize(p) < 1.95e6: break
    print(p, m.size, f'{os.path.getsize(p)/1e6:.2f} MB'); return m
if __name__ == '__main__':
    L = []
    for k, (name, part, text) in VIEWS.items():
        if not os.path.exists(T+k) and not os.path.exists(T+k+'.png'): print('missing:', k); continue
        m = picture(k, part); L += [save(word(m, text), f'thumbnail, {name}, with text'), save(m, f'thumbnail, {name}, no text')]
    S = Image.new('RGB', (20+345*len(L), 354), (15, 15, 15)); d = ImageDraw.Draw(S); f = ImageFont.truetype(R+'/film/fonts/DejaVuSans-Bold.ttf', 15)
    for i, m in enumerate(L):
        for y, (w, h) in ((20, (320, 180)), (240, (168, 94))): x = 20+i*345; S.paste(m.resize((w, h), Image.LANCZOS), (x, y)); d.rounded_rectangle((x+w-46, y+h-26, x+w-6, y+h-6), 4, (0, 0, 0)); d.text((x+w-41, y+h-25), '2:18', (255, 255, 255), f)
    S.save(R+'/build/thumb_small.png')
