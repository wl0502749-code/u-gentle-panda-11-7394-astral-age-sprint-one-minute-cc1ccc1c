#!/usr/bin/env python3
"""Astral Age Sprint — original 60s vertical 80s New Age space-magic pilot.

Every pixel and every sound is synthesized here (Pillow + NumPy + ffmpeg):
nebula skies, chrome geometry, glowing sigils, synth pads, and one hooded
traveller who opens the film and returns for the finale. Deterministic.
Run:  python3 make_video.py   ->  writes video.mp4 beside this file.
"""
import math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 720, 1280, 24, 60
SCENES = 8
HERE = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(1986)

def font(size, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for d in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/"):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def sky(top, mid, bot):
    y = np.linspace(0, 1, H)[:, None]
    img = np.zeros((H, W, 3), np.float32)
    for c in range(3):
        img[:, :, c] = np.where(y < .55,
            top[c] + (mid[c] - top[c]) * (y / .55),
            mid[c] + (bot[c] - mid[c]) * ((y - .55) / .45))
    return Image.fromarray(img.astype(np.uint8), "RGB")

def stars(d, n, ymax=H, seed=1):
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.uniform(0, W), r.uniform(0, ymax)
        s = r.choice([1, 1, 2, 2, 3]); col = r.choice(
            [(255,255,255),(190,240,255),(255,210,240),(255,240,200)])
        d.ellipse([x-s, y-s, x+s, y+s], fill=col)
        if s == 3:
            d.line([x-7, y, x+7, y], fill=col, width=1)
            d.line([x, y-7, x, y+7], fill=col, width=1)

def nebula(img, blobs):
    layer = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(layer)
    for x, y, rx, ry, col in blobs:
        d.ellipse([x-rx, y-ry, x+rx, y+ry], fill=col)
    layer = layer.filter(ImageFilter.GaussianBlur(90))
    return Image.fromarray(np.clip(np.asarray(img, np.int16) +
                                   np.asarray(layer, np.int16), 0, 255).astype(np.uint8))

def glow(d, x, y, r, col, steps=7):
    for i in range(steps, 0, -1):
        rr = r * i / steps
        d.ellipse([x-rr, y-rr, x+rr, y+rr],
                  fill=tuple(int(c * (1 - i/(steps+2))) for c in col))

def planet(d, x, y, r, c1, c2, ring=None):
    for i in range(r, 0, -4):
        d.ellipse([x-i, y-i, x+i, y+i], fill=lerp(c2, c1, i / r))
    d.arc([x-r, y-r, x+r, y+r], 100, 260, fill=(255,255,255), width=3)
    if ring:
        for k in range(3):
            rr = r * (1.45 + .16 * k)
            d.arc([x-rr, y-rr*.32, x+rr, y+rr*.32], 8, 172, fill=ring, width=5-k)
            d.arc([x-rr, y-rr*.32, x+rr, y+rr*.32], 188, 352, fill=ring, width=5-k)

def sigil(d, cx, cy, r, rot, col, width=4):
    pts = [(cx + r*math.cos(rot + i*math.pi/3), cy + r*math.sin(rot + i*math.pi/3))
           for i in range(6)]
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=col, width=width)
    d.ellipse([cx-r*.72, cy-r*.72, cx+r*.72, cy+r*.72], outline=col, width=max(2, width-1))
    for i in range(6):
        d.line([pts[i], pts[(i+2) % 6]], fill=col, width=width)
        d.ellipse([pts[i][0]-6, pts[i][1]-6, pts[i][0]+6, pts[i][1]+6], fill=(255,255,255))
    d.ellipse([cx-9, cy-9, cx+9, cy+9], fill=(255,255,255))

def chrome_poly(d, pts, light, dark):
    d.polygon(pts, fill=dark)
    cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
    inner = [(cx+(p[0]-cx)*.55, cy+(p[1]-cy)*.55) for p in pts]
    d.polygon(inner, fill=light)
    d.line(pts + [pts[0]], fill=(230,250,255), width=3)

def traveller(d, x, y, s, staff_side=1, raise_arm=0.0):
    """The hooded traveller: magenta cloak, teal hood trim, gold pendant, crystal staff.
    (x, y) is the feet point; s ~ height in px."""
    bob = 0
    cloak = [(x-.30*s, y), (x-.20*s, y-.62*s), (x-.10*s, y-.86*s),
             (x+.10*s, y-.86*s), (x+.20*s, y-.62*s), (x+.30*s, y)]
    d.polygon(cloak, fill=(38, 10, 66))
    d.polygon([(x-.30*s, y), (x-.05*s, y), (x-.02*s, y-.80*s), (x-.18*s, y-.60*s)],
              fill=(96, 22, 110))                       # lit fold
    d.polygon([(x+.30*s, y), (x+.08*s, y), (x+.05*s, y-.78*s), (x+.19*s, y-.58*s)],
              fill=(24, 6, 48))                          # shadow fold
    d.line(cloak + [cloak[0]], fill=(255, 92, 205), width=max(2, int(s*.012)))
    # sash + pendant
    d.line([x-.17*s, y-.52*s, x+.17*s, y-.40*s], fill=(0, 229, 255), width=max(3, int(s*.03)))
    px, py = x, y-.66*s
    d.polygon([(px, py-.055*s), (px+.04*s, py), (px, py+.07*s), (px-.04*s, py)],
              fill=(255, 205, 80), outline=(255,255,255))
    # pointed hood framing a starlit face
    hy = y - .90*s
    d.polygon([(x-.19*s, hy+.16*s), (x-.15*s, hy-.10*s), (x+.02*s, hy-.30*s),
               (x+.16*s, hy-.08*s), (x+.19*s, hy+.16*s)], fill=(52, 14, 84))
    d.line([(x-.19*s, hy+.16*s), (x-.15*s, hy-.10*s), (x+.02*s, hy-.30*s),
            (x+.16*s, hy-.08*s), (x+.19*s, hy+.16*s)],
           fill=(0, 229, 255), width=max(3, int(s*.022)))
    d.ellipse([x-.115*s, hy-.115*s, x+.115*s, hy+.14*s], fill=(46, 30, 92))
    d.ellipse([x-.115*s, hy-.115*s, x+.03*s, hy+.14*s], fill=(86, 58, 140))  # moonlit cheek
    for ex in (-.048, .048):                            # glowing eyes
        er = max(4, int(s*.016))
        d.ellipse([x+ex*s-er, hy-er, x+ex*s+er, hy+er], fill=(170, 252, 255))
    d.arc([x-.035*s, hy+.02*s, x+.035*s, hy+.085*s], 15, 165,
          fill=(255, 190, 230), width=max(2, int(s*.008)))   # small smile
    for sx_, sy_ in [(-.08, -.07), (.075, -.05), (0, -.095)]:  # forehead stars
        d.ellipse([x+sx_*s-3, hy+sy_*s-3, x+sx_*s+3, hy+sy_*s+3], fill=(255, 240, 190))
    d.arc([x-.13*s, hy-.13*s, x+.13*s, hy+.15*s], 200, 340, fill=(255,92,205), width=3)
    # staff with crystal
    sx = x + staff_side * .34*s
    top = y - (1.02 + .18*raise_arm)*s
    d.line([sx, y-.02*s, sx, top+.10*s], fill=(210, 225, 240), width=max(3, int(s*.018)))
    glow(d, sx, top, .11*s, (0, 180, 200))
    d.polygon([(sx, top-.13*s), (sx+.055*s, top), (sx, top+.11*s), (sx-.055*s, top)],
              fill=(150, 250, 255), outline=(255,255,255))
    # arm to staff
    d.line([x+staff_side*.14*s, y-.62*s, sx, y-.55*s-raise_arm*.25*s],
           fill=(52, 14, 84), width=max(4, int(s*.05)))

def grid_floor(d, horizon, col=(255, 60, 200)):
    d.rectangle([0, horizon, W, H], fill=(10, 2, 34))
    for i in range(14):
        y = horizon + (H-horizon) * (i/13)**2.2
        d.line([0, y, W, y], fill=col, width=2)
    for i in range(-10, 11):
        d.line([W/2 + i*36, horizon, W/2 + i*150, H], fill=col, width=2)

def mountains(d, base, col, seed=3, amp=170):
    r = random.Random(seed); pts = [(0, base)]
    x = 0
    while x < W:
        x += r.uniform(60, 130); pts.append((min(x, W), base - r.uniform(30, amp)))
    pts += [(W, base), (W, H), (0, H)]
    d.polygon(pts, fill=col)

def title(d, text, y, size, col=(255,255,255), spacing=14):
    f = font(size); widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + spacing*(len(text)-1); x = (W-total)/2
    for ch, wch in zip(text, widths):
        d.text((x+3, y+3), ch, font=f, fill=(255, 60, 200))
        d.text((x, y), ch, font=f, fill=col); x += wch + spacing

# ---------------------------------------------------------------- scenes
def scene_bases():
    bases = []
    # 1 — arrival: chrome pyramid portal under a ringed planet
    img = nebula(sky((8,2,40),(58,8,96),(16,2,48)),
                 [(150,300,300,180,(70,0,90)),(580,520,280,200,(0,60,90)),(360,180,260,140,(90,0,60))])
    d = ImageDraw.Draw(img); stars(d, 260, 900, 11)
    planet(d, 612, 345, 82, (255,190,230), (120,40,170), ring=(255,215,130))
    planet(d, 120, 430, 38, (170,250,255), (30,90,160))
    sigil(d, 360, 470, 190, .3, (0,229,255), 5)
    chrome_poly(d, [(360,300),(140,880),(580,880)], (210,240,255), (70,60,140))
    d.polygon([(360,470),(255,880),(465,880)], fill=(20,4,52))
    sigil(d, 360, 640, 78, 0, (255,205,80), 4)
    grid_floor(d, 880)
    bases.append(img)
    # 2 — crystal desert, twin moons
    img = nebula(sky((20,4,54),(120,26,110),(255,120,90)),
                 [(200,420,320,190,(90,10,70)),(560,260,260,160,(30,40,110))])
    d = ImageDraw.Draw(img); stars(d, 170, 700, 22)
    planet(d, 150, 250, 72, (255,240,210), (190,120,90))
    planet(d, 565, 360, 48, (200,255,240), (60,140,150))
    mountains(d, 900, (66,18,86), 5, 230); mountains(d, 1010, (38,8,60), 6, 150)
    for x, h, c in [(90,330,(0,229,255)),(180,210,(255,92,205)),(600,380,(150,250,255)),
                    (520,230,(255,205,80)),(660,180,(255,92,205))]:
        chrome_poly(d, [(x,1020),(x+34,1020-h),(x+68,1020)], (240,255,255), c)
    d.rectangle([0,1020,W,H], fill=(26,6,48))
    for i in range(9): d.line([0,1045+i*28,W,1030+i*28], fill=(255,140,120), width=2)
    bases.append(img)
    # 3 — bridge of light between floating chrome islands
    img = nebula(sky((2,10,48),(10,60,110),(70,10,90)),
                 [(360,360,360,220,(0,70,100)),(120,760,260,180,(80,0,90))])
    d = ImageDraw.Draw(img); stars(d, 300, H, 33)
    planet(d, 600, 200, 60, (190,255,230), (30,120,110), ring=(170,250,255))
    for x, y, s in [(120,560,150),(600,640,180),(360,330,90),(90,900,110),(640,960,120)]:
        chrome_poly(d, [(x-s,y),(x+s,y),(x,y+s*1.25)], (200,245,255), (52,70,130))
        d.ellipse([x-s*.55,y-26,x+s*.55,y+10], fill=(20,120,110))
        d.polygon([(x,y-120),(x+22,y-20),(x-22,y-20)], fill=(255,205,80))
    for i in range(26):  # light bridge
        t = i/25; x = 120 + t*480; y = 560 + t*80 + math.sin(t*math.pi)*-70
        glow(d, x, y, 16, (90,140,160)); d.ellipse([x-6,y-6,x+6,y+6], fill=(220,255,255))
    sigil(d, 360, 150, 74, .5, (255,92,205), 4)
    bases.append(img)
    # 4 — nebula temple, giant sigil
    img = nebula(sky((14,2,44),(44,6,80),(8,2,30)),
                 [(360,430,380,300,(60,0,80)),(360,430,200,180,(0,60,80))])
    d = ImageDraw.Draw(img); stars(d, 200, 800, 44)
    sigil(d, 360, 430, 265, .15, (255,205,80), 6)
    sigil(d, 360, 430, 185, .65, (0,229,255), 4)
    for x in (60, 150, 510, 600):
        d.rectangle([x,300,x+58,1120], fill=(30,16,66))
        d.rectangle([x,300,x+16,1120], fill=(120,90,190))
        d.rectangle([x-12,262,x+70,306], fill=(255,205,80))
        d.rectangle([x-12,1112,x+70,1150], fill=(255,205,80))
    d.polygon([(0,262),(360,120),(720,262)], fill=(24,8,56), outline=(0,229,255))
    d.rectangle([0,1150,W,H], fill=(16,4,40))
    for i in range(6): d.line([0,1170+i*22,W,1170+i*22], fill=(0,180,200), width=2)
    bases.append(img)
    # 5 — cosmic ocean, star whale
    img = nebula(sky((2,16,54),(8,70,120),(20,10,70)),
                 [(180,300,300,180,(0,80,110)),(560,520,280,190,(70,0,90))])
    d = ImageDraw.Draw(img); stars(d, 280, 760, 55)
    planet(d, 140, 220, 66, (255,220,250), (140,60,180), ring=(255,205,80))
    # whale silhouette arcing over the sea
    body = [(150,700),(270,540),(460,470),(620,540),(690,640),(580,630),(470,580),
            (320,610),(210,730)]
    d.polygon(body, fill=(24,64,155))
    d.polygon([(210,730),(320,640),(470,610),(580,630),(430,665),(260,720)],
              fill=(70,140,215))                                            # lit belly
    d.polygon([(670,630),(720,520),(716,680),(688,700)], fill=(24,64,155))  # fluke
    d.polygon([(390,620),(480,760),(360,710)], fill=(16,44,115))            # fin
    d.line(body+[body[0]], fill=(140,250,255), width=4)
    for i in range(40):
        x = rng.uniform(220,650); y = rng.uniform(500,640)
        d.ellipse([x-3,y-3,x+3,y+3], fill=(255,255,255))
    d.ellipse([585,558,601,574], fill=(255,255,255))
    d.rectangle([0,860,W,H], fill=(4,26,70))
    for i in range(16):
        y = 880 + i*26
        for x in range(0, W, 90):
            d.arc([x+(i%2)*45, y, x+80+(i%2)*45, y+26], 0, 180, fill=(0,229,255), width=3)
    bases.append(img)
    # 6 — spiral galaxy portal + crystal fox
    img = sky((4,2,30),(24,6,64),(8,2,36))
    d = ImageDraw.Draw(img); stars(d, 340, H, 66)
    for arm in range(3):
        for i in range(90):
            t = i/90; ang = arm*2.1 + t*4.6; r = 30 + t*300
            x = 360 + r*math.cos(ang); y = 470 + r*.82*math.sin(ang)
            s = 2 + (1-t)*7; col = [(255,190,240),(170,240,255),(255,230,170)][arm]
            d.ellipse([x-s,y-s,x+s,y+s], fill=col)
    d.ellipse([292,402,428,538], fill=(255,214,170)); d.ellipse([318,428,402,512], fill=(255,246,220))
    mountains(d, 1080, (20,6,46), 7, 190)
    d.rectangle([0,1080,W,H], fill=(12,3,32))
    sigil(d, 360, 470, 330, .2, (255,92,205), 3)
    bases.append(img)
    # 7 — celestial city at aurora dusk
    img = nebula(sky((6,20,50),(30,90,110),(90,20,90)),
                 [(200,240,340,150,(0,110,90)),(540,360,320,150,(70,0,90))])
    d = ImageDraw.Draw(img); stars(d, 220, 700, 77)
    for k, col in enumerate([(0,255,190),(0,200,255),(255,92,205)]):
        pts = [(x, 210+k*55+70*math.sin(x/150+k)) for x in range(0, W+40, 40)]
        d.line(pts, fill=col, width=16)
    planet(d, 590, 560, 52, (255,235,200), (170,110,80))
    r = random.Random(8); x = -10
    while x < W:
        bw = r.uniform(52, 96); bh = r.uniform(300, 640)
        d.rectangle([x,1150-bh,x+bw,1150], fill=(18,12,52))
        d.polygon([(x,1150-bh),(x+bw/2,1150-bh-70),(x+bw,1150-bh)], fill=(255,205,80))
        for wy in range(int(1150-bh+40), 1120, 46):
            for wx in range(int(x+12), int(x+bw-12), 26):
                if r.random() < .55:
                    d.rectangle([wx,wy,wx+11,wy+16], fill=r.choice(
                        [(255,220,140),(150,250,255),(255,170,230)]))
        x += bw + 8
    d.rectangle([0,1150,W,H], fill=(10,4,30))
    for i in range(7): d.line([70+i*95,1150,30+i*115,H], fill=(255,92,205), width=3)
    bases.append(img)
    # 8 — finale sunrise, traveller returns
    img = nebula(sky((16,4,54),(120,30,120),(255,140,80)),
                 [(360,760,380,260,(120,40,60)),(140,300,280,180,(50,0,90)),(590,380,260,170,(0,60,90))])
    d = ImageDraw.Draw(img); stars(d, 200, 640, 88)
    glow(d, 360, 820, 300, (150,80,60))
    planet(d, 360, 820, 215, (255,240,200), (240,120,90))
    sigil(d, 360, 820, 300, .1, (255,255,255), 5)
    mountains(d, 1130, (34,8,54), 9, 200)
    d.rectangle([0,1130,W,H], fill=(20,5,40))
    for i in range(8): d.line([0,1150+i*18,W,1150+i*18], fill=(255,170,110), width=2)
    bases.append(img)
    return bases

def fox(d, x, y, s):
    d.polygon([(x-.5*s,y-.28*s),(x+.1*s,y-.42*s),(x+.42*s,y-.30*s),(x+.3*s,y-.08*s),
               (x-.3*s,y-.08*s)], fill=(240,250,255))                     # body
    d.polygon([(x+.34*s,y-.34*s),(x+.62*s,y-.52*s),(x+.58*s,y-.18*s)], fill=(240,250,255))  # head
    d.polygon([(x+.40*s,y-.44*s),(x+.44*s,y-.68*s),(x+.54*s,y-.48*s)], fill=(0,229,255))    # ear
    d.polygon([(-.5*s+x,y-.30*s),(x-.95*s,y-.55*s),(x-.72*s,y-.05*s)], fill=(150,240,255))   # tail
    for lx in (-.32, .22):
        d.line([x+lx*s,y-.1*s,x+lx*s,y], fill=(240,250,255), width=max(3,int(s*.07)))
    d.ellipse([x+.5*s-4,y-.36*s-4,x+.5*s+4,y-.36*s+4], fill=(20,10,50))

# traveller placement per scene: (x0,x1,y,height,raise) across the shot
PLACES = [(360,360,1160,620,0),(150,430,1130,300,0),(150,540,545,215,0),
          (360,360,1180,430,1),(190,190,920,360,.4),(250,330,1150,380,.7),
          (150,480,1255,390,0),(360,360,1210,560,1)]

def frame(bases, idx):
    t = idx / FPS; scene = min(SCENES-1, int(t // (DUR/SCENES)))
    p = (t - scene*(DUR/SCENES)) / (DUR/SCENES)
    img = bases[scene].copy(); d = ImageDraw.Draw(img)
    # rising magic particles
    r = random.Random(1000 + scene)
    for _ in range(46):
        x0, sp, ph = r.uniform(0, W), r.uniform(40, 130), r.uniform(0, 1)
        y = H - ((ph*H + t*sp) % H); x = x0 + 26*math.sin(t*1.4 + ph*9)
        s = 2 + 3*abs(math.sin(t*2 + ph*7))
        d.ellipse([x-s,y-s,x+s,y+s], fill=r.choice([(255,255,255),(140,250,255),(255,190,240)]))
    x0, x1, y, hgt, raise_arm = PLACES[scene]
    x = x0 + (x1-x0) * (p*p*(3-2*p))
    bob = 7*math.sin(t*2.2)
    if scene == 5:
        fox(d, x+250, y+bob*.5, 215)
    traveller(d, x, y+bob, hgt, 1, raise_arm * min(1, p*2))
    if scene == 0 and p > .18:
        title(d, "ASTRAL AGE", 96, 74)
        title(d, "ONE MINUTE OF STAR MAGIC", 196, 27, (190,240,255), 6)
    if scene == 7 and p > .25:
        title(d, "ASTRAL AGE", 110, 80)
        title(d, "THE JOURNEY BEGINS", 216, 30, (255,240,210), 8)
    # gentle vignette
    return img

# ---------------------------------------------------------------- audio
def synth_audio(path):
    sr = 44100; n = sr * DUR; t = np.arange(n) / sr
    out = np.zeros(n)
    chords = [[220,261.63,329.63,493.88],[174.61,220,261.63,392],
              [196,246.94,293.66,440],[164.81,196,246.94,329.63],
              [146.83,220,293.66,440],[174.61,261.63,349.23,523.25],
              [196,293.66,392,587.33],[220,329.63,440,659.25]]
    seg = DUR / SCENES
    for i, chord in enumerate(chords):
        m = (t >= i*seg) & (t < (i+1)*seg); tt = t[m] - i*seg
        env = np.minimum(1, tt/1.6) * np.minimum(1, (seg-tt)/1.6)
        pad = sum(np.sin(2*np.pi*f*tt + .4*k) + .35*np.sin(2*np.pi*f*2*tt)
                  for k, f in enumerate(chord)) / len(chord)
        out[m] += .30 * env * pad
        out[m] += .16 * env * np.sin(2*np.pi*chord[0]/2*tt)      # bass root
    scale = [440, 523.25, 587.33, 659.25, 783.99, 880, 1046.5]
    r = random.Random(7)
    for k in range(int(DUR*2)):                                    # bell arpeggio
        start = k*.5; f = scale[(k*2 + r.randrange(3)) % len(scale)] * (2 if k % 8 == 7 else 1)
        m = (t >= start) & (t < start+1.4); tt = t[m]-start
        out[m] += .12*np.exp(-3.2*tt)*np.sin(2*np.pi*f*tt)
    out *= np.minimum(1, t/2) * np.minimum(1, (DUR-t)/2.5)
    out = np.clip(out / max(1e-9, np.max(np.abs(out))) * .82, -1, 1)
    stereo = np.stack([out, np.roll(out, 700)], 1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((stereo*32767).astype(np.int16).tobytes())

def main():
    bases = scene_bases()
    wav = os.path.join(HERE, ".soundtrack.wav"); synth_audio(wav)
    out = os.path.join(HERE, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", wav,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(FPS*DUR):
        proc.stdin.write(frame(bases, i).tobytes())
    proc.stdin.close(); proc.wait(); os.remove(wav)
    if proc.returncode: sys.exit(proc.returncode)
    print(out)

if __name__ == "__main__":
    main()
