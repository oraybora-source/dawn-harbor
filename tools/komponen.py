"""Pustaka komponen rework — setiap komponen MENGGAMBAR dan MENGEMBALIKAN
record aktual (bbox dari koordinat yang digambar, support_y, zone, meta)
untuk validator. Cahaya fajar satu arah: matahari rendah kanan-atas,
bayangan jatuh ke kiri-bawah konsisten di semua komponen."""
import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

SS = 1  # kanvas 2400px sudah besar; kurva organik menjaga tepi

def _font(sz, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else \
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    try: return ImageFont.truetype(p, int(sz*SS))
    except Exception: return ImageFont.load_default()

def shade(c, f):
    return tuple(max(0, min(255, int(v*f))) for v in c[:3])
def mix(a, b, t):
    return tuple(int(a[i]*(1-t)+b[i]*t) for i in range(3))

class Ctx:
    def __init__(self, w, h, seed=1):
        self.W, self.H = w, h
        self.img = Image.new("RGB", (w*SS, h*SS), (0,0,0))
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.rng = random.Random(seed)
        self.records = []          # record aktual dari komponen
    def rec(self, name, kind, bbox, support_y=None, zone=None, meta=None):
        r = dict(name=name, kind=kind, bbox=tuple(round(v) for v in bbox),
                 support_y=support_y, zone=zone, meta=meta or {})
        self.records.append(r); return r
    # ---- primitif internal pustaka (builder dilarang memakai ini) ----
    def P(self, pts): return [(x*SS, y*SS) for x, y in pts]
    def poly(self, pts, fill, outline=None, width=1):
        self.d.polygon(self.P(pts), fill=fill,
                       outline=outline, width=int(width*SS) if outline else 1)
    def ell(self, box, fill, outline=None, width=1):
        box=(min(box[0],box[2]),min(box[1],box[3]),max(box[0],box[2]),max(box[1],box[3]))
        self.d.ellipse([v*SS for v in box], fill=fill, outline=outline,
                       width=int(width*SS) if outline else 1)
    def line(self, pts, fill, width=2):
        self.d.line(self.P(pts), fill=fill, width=max(1, int(width*SS)),
                    joint="curve")
    def rect(self, box, fill, outline=None, width=1):
        self.d.rectangle([v*SS for v in box], fill=fill, outline=outline,
                         width=int(width*SS) if outline else 1)
    def text(self, xy, s, size, fill, bold=False, anchor="mm"):
        self.d.text((xy[0]*SS, xy[1]*SS), s, font=_font(size, bold),
                    fill=fill, anchor=anchor)
    def layer(self):
        im = Image.new("RGBA", self.img.size, (0,0,0,0))
        return im, ImageDraw.Draw(im, "RGBA")
    def composite(self, im, blur=0):
        if blur: im = im.filter(ImageFilter.GaussianBlur(blur*SS))
        bb = im.getchannel("A").getbbox()
        if bb:
            pad = int(blur*SS*3)+2
            bb = (max(0,bb[0]-pad), max(0,bb[1]-pad),
                  min(self.img.width,bb[2]+pad), min(self.img.height,bb[3]+pad))
            region = Image.alpha_composite(
                self.img.crop(bb).convert("RGBA"), im.crop(bb)).convert("RGB")
            self.img.paste(region, bb[:2])
        self.d = ImageDraw.Draw(self.img, "RGBA")
    def finish(self):
        return self.img.resize((self.W, self.H), Image.LANCZOS)

def curve(pts, n=40):
    """Catmull-Rom sampling untuk siluet organik."""
    if len(pts) < 3: return pts
    p = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(len(p)-3):
        for j in range(n//(len(p)-3)+1):
            t = j/(n//(len(p)-3)+1)
            out.append(tuple(0.5*((2*p[i+1][k]) + (-p[i][k]+p[i+2][k])*t +
                (2*p[i][k]-5*p[i+1][k]+4*p[i+2][k]-p[i+3][k])*t*t +
                (-p[i][k]+3*p[i+1][k]-3*p[i+2][k]+p[i+3][k])*t**3) for k in (0,1)))
    out.append(pts[-1]); return out

def blob(ctx, cx, cy, rx, ry, fill, seed=0, wob=0.16, n=14):
    r = random.Random(seed); pts = []
    for i in range(n):
        a = 2*math.pi*i/n; w = 1 + r.uniform(-wob, wob)
        pts.append((cx+rx*w*math.cos(a), cy+ry*w*math.sin(a)))
    ctx.poly(curve(pts+pts[:2], 90), fill)

def brush(ctx, box, base, seed=0, n=260, alpha=26, horizontal=True):
    """Sapuan kuas painterly di dalam box: dab bervariasi terang-gelap."""
    r = random.Random(seed); im, d = ctx.layer()
    x0,y0,x1,y1 = [v*SS for v in box]
    for _ in range(n):
        x, y = r.uniform(x0,x1), r.uniform(y0,y1)
        ln = r.uniform(14,60)*SS; th = r.uniform(3,9)*SS
        f = r.uniform(0.82,1.16); c = shade(base,f)+(r.randint(10,alpha),)
        if horizontal: d.line([(x,y),(x+ln,y+r.uniform(-3,3)*SS)], fill=c, width=int(th))
        else: d.line([(x,y),(x+r.uniform(-3,3)*SS,y+ln)], fill=c, width=int(th))
    # clip ke box
    mask = Image.new("L", ctx.img.size, 0)
    ImageDraw.Draw(mask).rectangle([x0,y0,x1,y1], fill=255)
    im.putalpha(Image.composite(im.getchannel("A"), Image.new("L", ctx.img.size,0), mask))
    ctx.composite(im)

def cast_shadow(ctx, pts, dx=-70, dy=16, alpha=88):
    """Bayangan jatuh satu arah fajar: ke kiri, sedikit turun."""
    im, d = ctx.layer()
    d.polygon(ctx.P([(x+dx, y+dy) for x,y in pts]), fill=(28,26,52,alpha))
    ctx.composite(im, blur=5)

def contact_shadow(ctx, cx, cy, rx, ry=10, alpha=120):
    im, d = ctx.layer()
    d.ellipse([(cx-rx)*SS,(cy-ry)*SS,(cx+rx)*SS,(cy+ry)*SS], fill=(24,22,44,alpha))
    ctx.composite(im, blur=4)

def light_pool(ctx, cx, cy, rx, ry, color=(255,196,110), alpha=120):
    im, d = ctx.layer()
    for i in range(14,0,-1):
        t = i/14
        d.ellipse([(cx-rx*t)*SS,(cy-ry*t)*SS,(cx+rx*t)*SS,(cy+ry*t)*SS],
                  fill=color+(int(alpha*(1-t)*0.55)+6,))
    ctx.composite(im, blur=10)

def glow(ctx, cx, cy, r, color=(255,205,120), alpha=150):
    im, d = ctx.layer()
    for i in range(16,0,-1):
        t=i/16; rr=r*t
        d.ellipse([(cx-rr)*SS,(cy-rr)*SS,(cx+rr)*SS,(cy+rr)*SS],
                  fill=color+(int(alpha*(1-t)**1.6)+4,))
    ctx.composite(im, blur=12)

# ================= LINGKUNGAN =================
def sky_dawn(ctx, horizon, sun_x):
    """Fajar konsisten: tanpa bintang, matahari rendah kanan, awan bertepi cahaya."""
    top, mid, low = (58,72,132), (205,126,126), (255,194,122)
    arr = np.zeros((ctx.H*SS, ctx.W*SS, 3), dtype=np.uint8)
    for y in range(ctx.H*SS):
        t = min(1.0, y/(horizon*SS))
        c = mix(top, mid, t*1.6) if t < 0.62 else mix(mid, low, (t-0.62)/0.38)
        arr[y,:,:] = c
    ctx.img.paste(Image.fromarray(arr), (0,0))
    ctx.d = ImageDraw.Draw(ctx.img, "RGBA")
    glow(ctx, sun_x, horizon-30, 560, (255,190,105), 190)
    for ang in (-24,-14,-6,4,13,23):
        a=math.radians(180+ang); ctx.line([(sun_x,horizon-30),(sun_x+math.cos(a)*1050,horizon-30+math.sin(a)*1050)],(255,205,140,42),34)
    ctx.ell((sun_x-52, horizon-82, sun_x+52, horizon+22), (255,224,160))
    r = random.Random(7)
    for (cx,cy,w,h,seed) in [(420,170,620,78,1),(1180,112,720,86,2),(1900,196,600,72,3),(760,306,520,58,4),(1560,338,470,52,5),(210,390,430,50,6),(2050,390,520,56,7),(980,430,420,44,8)]:
        blob(ctx, cx, cy+10, w/2, h/2, (150,116,140,205), seed=seed, wob=0.22)
        blob(ctx, cx-14, cy-6, w/2.15, h/2.2, (216,170,168,225), seed=seed+9, wob=0.22)
        # tepi bawah awan menangkap cahaya fajar
        blob(ctx, cx+30, cy+h*0.30, w/2.6, h*0.22, (250,196,150,190), seed=seed+20, wob=0.25)
    # burung jauh kecil (siluet, bukan diff)
    for (x,y,s) in [(980,300,20),(1040,262,16),(900,352,14),(1760,300,18),(1840,258,14),(250,300,15)]:
        ctx.line(curve([(x-s,y),(x-s*0.4,y-s*0.5),(x,y),(x+s*0.4,y-s*0.5),(x+s,y)],24),
                 (60,58,92), 3)
    return ctx.rec("sky","sky",(0,0,ctx.W,horizon),zone="sky",
                   meta={"horizon_y":horizon,"sun_x":sun_x})

def hills(ctx, horizon):
    pts = [(0,horizon),(0,horizon-70),(300,horizon-128),(620,horizon-88),
           (940,horizon-150),(1260,horizon-96),(1560,horizon-70),(2400,horizon-46),
           (2400,horizon)]
    ctx.poly(curve(pts,120), (96,104,150))
    pts2 = [(0,horizon),(0,horizon-34),(420,horizon-72),(900,horizon-40),
            (1400,horizon-66),(2400,horizon-26),(2400,horizon)]
    ctx.poly(curve(pts2,120), (74,88,132))
    brush(ctx,(0,horizon-160,2400,horizon),(96,104,150),seed=31,n=320,alpha=28)
    r=random.Random(41)
    for x in range(40,2380,74):
        h=r.uniform(42,96); ctx.poly([(x,horizon-18),(x+24,horizon-18-h),(x+48,horizon-18)],(58,76,112,190))
        ctx.rect((x+20,horizon-24,x+28,horizon-8),(54,62,92,190))
    for x,y,w,h in [(1540,horizon-92,74,58),(1645,horizon-78,58,46),(1810,horizon-88,66,54)]:
        ctx.rect((x,y,x+w,horizon-18),(82,88,126,205)); ctx.poly([(x-8,y),(x+w/2,y-34),(x+w+8,y)],(64,66,104,215))
        ctx.rect((x+w*0.38,y+16,x+w*0.62,y+34),(255,205,130,220))
    return ctx.rec("hills","hills",(0,horizon-160,2400,horizon),zone="sky")

def water(ctx, horizon, seed=5):
    top, bot = (52,110,150), (22,62,104)
    arr = np.zeros(((ctx.H-horizon)*SS, ctx.W*SS, 3), dtype=np.uint8)
    for y in range(arr.shape[0]):
        arr[y,:,:] = mix(top, bot, y/arr.shape[0])
    ctx.img.paste(Image.fromarray(arr), (0, horizon*SS))
    ctx.d = ImageDraw.Draw(ctx.img, "RGBA")
    r = random.Random(seed)
    for _ in range(620):
        y = r.uniform(horizon+16, ctx.H-14); x = r.uniform(0, ctx.W)
        ln = r.uniform(26, 150)*(0.5+(y-horizon)/650)
        f = r.uniform(0.75,1.5)
        ctx.line([(x,y),(x+ln,y+r.uniform(-2,2))],
                 shade((90,150,190),f)+(r.randint(40,110),), r.uniform(2,4.5))
    return ctx.rec("water","water",(0,horizon,ctx.W,ctx.H),zone="water",
                   meta={"horizon_y":horizon})

def reflection_column(ctx, name, cx, y0, length, width, color, alpha=170, seed=0):
    """Kolom pantulan sejajar tepat di bawah sumber cahaya."""
    r = random.Random(seed); im, d = ctx.layer()
    y = y0
    while y < y0+length:
        t = (y-y0)/length
        w = width*(0.55+0.75*t)*r.uniform(0.6,1.15)
        off = r.uniform(-9,9)*(0.4+t)
        a = int(alpha*(1-t*0.75)*r.uniform(0.55,1.0))
        d.line([((cx+off-w/2)*SS,y*SS),((cx+off+w/2)*SS,y*SS)],
               fill=color+(a,), width=int(r.uniform(3,7)*SS))
        y += r.uniform(9,20)
    ctx.composite(im, blur=2)
    return ctx.rec(name,"reflection",(cx-width,y0,cx+width,y0+length),
                   zone="water",meta={"source_x":cx})

# ================= QUAY / JALAN =================
def quay(ctx, x1, top, bottom, seed=6):
    # dinding quay bervolume: permukaan jalan + muka dinding + bibir batu
    ctx.rect((0,top,x1,bottom-46),(168,152,138))
    brush(ctx,(0,top,x1,bottom-46),(168,152,138),seed=seed,n=420,alpha=30)
    r = random.Random(seed)
    y = top+8
    while y < bottom-56:  # cobble tak beraturan, ukuran membesar ke depan
        t = (y-top)/max(1,(bottom-46-top)); h = 15+22*t; x = -r.uniform(0,30)
        while x < x1:
            w = r.uniform(46,86)*(0.7+0.6*t)
            f = r.uniform(0.82,1.14)
            ctx.ell((x,y,x+w,y+h), shade((176,160,144),f), outline=(110,98,88,120), width=2)
            ctx.line([(x+8,y+5),(x+w*0.55,y+4)], shade((210,196,176),f)+(150,), 3)
            x += w+r.uniform(3,9)
        y += h*0.82
    # bayangan jalan di kaki bangunan: pita gelap memisah fasad dari jalan
    im,d=ctx.layer()
    d.rectangle([0,top*SS,x1*SS,(top+58)*SS],fill=(38,36,62,72))
    ctx.composite(im,blur=5)
    ctx.rect((0,bottom-46,x1,bottom),(82,86,102))            # muka dinding quay
    brush(ctx,(0,bottom-46,x1,bottom),(82,86,102),seed=seed+1,n=200,alpha=26)
    ctx.rect((0,bottom-46,x1,bottom-40),(58,60,78))          # garis bayangan bibir
    for x in range(30,int(x1),118):                          # blok batu dinding
        ctx.line([(x+r.uniform(-8,8),bottom-44),(x+r.uniform(-8,8),bottom-4)],
                  (72,72,86,170),3)
    ctx.rect((0,bottom-52,x1,bottom-42),(196,182,162))       # bibir terang
    ctx.rect((0,bottom-42,x1,bottom-36),(70,68,84,160))      # bayangan bibir
    # tiang pancang + garis air: quay terbaca benda di atas laut, bukan menyatu
    for x in range(46,int(x1),150):
        ctx.rect((x,bottom-40,x+16,bottom+26),(74,58,46))
        ctx.rect((x,bottom-40,x+5,bottom+26),(104,84,62))
    im,d=ctx.layer()
    d.rectangle([0,bottom*SS,x1*SS,(bottom+30)*SS],fill=(16,40,66,96))
    ctx.composite(im,blur=4)
    r2=random.Random(seed+7)
    for x in range(8,int(x1)-30,54):                          # buih garis air
        ln=r2.uniform(22,44)
        ctx.line([(x,bottom+7+r2.uniform(-2,3)),(x+ln,bottom+7+r2.uniform(-2,3))],
                 (214,236,242,190),4)
    # lumut + noda air di dinding
    for _ in range(46):
        x=r.uniform(0,x1); blob(ctx,x,r.uniform(bottom-40,bottom-6),r.uniform(14,44),
             r.uniform(5,12),(66,96,84,90),seed=r.randint(0,999),wob=0.4)
    return ctx.rec("quay","quay",(0,top,x1,bottom),support_y=bottom,zone="street")

# ================= BANGUNAN =================
def window_unit(ctx, x, y, w, h, lit=True, seed=0, plant=None, curtain=True):
    r = random.Random(seed)
    # ceruk kedalaman: bayangan dalam atas+kiri, kusen, ambang menonjol
    ctx.rect((x-7,y-7,x+w+7,y+h+7),(86,72,66))
    ctx.rect((x-7,y-7,x+w+7,y+3),(52,44,44))                 # bayangan lis atas
    ctx.rect((x,y,x+w,y+h),(255,196,104) if lit else (58,74,104))
    if lit:
        brush(ctx,(x,y,x+w,y+h),(255,205,120),seed=seed,n=70,alpha=40)
        glow(ctx,x+w/2,y+h/2,w*0.85,(255,190,100),70)
    else:
        ctx.poly([(x+6,y+h),(x+w*0.45,y),(x+w*0.72,y),(x+w*0.3,y+h)],(150,180,215,110))
    if curtain:
        for sgn in (0,1):
            cx = x+ (4 if sgn==0 else w-4)
            pts=[(cx,y+2),(cx+(16 if sgn==0 else -16),y+8),
                 (cx+(11 if sgn==0 else -11),y+h*0.55),(cx+(17 if sgn==0 else -17),y+h-4),(cx,y+h-2)]
            ctx.poly(curve(pts,30),(238,226,204) if lit else (196,200,214))
            ctx.line(curve(pts,30)[::6],(170,156,138,140),2)
    ctx.line([(x+w/2,y),(x+w/2,y+h)],(92,74,62),6)
    ctx.line([(x,y+h*0.42),(x+w,y+h*0.42)],(92,74,62),5)
    ctx.rect((x-7,y-7,x+w+7,y+h+7),None,outline=(96,78,66),width=5)
    # ambang menonjol + bayangan jatuh di bawahnya
    ctx.poly([(x-12,y+h+7),(x+w+12,y+h+7),(x+w+4,y+h+19),(x-4,y+h+19)],(214,198,176))
    im,d = ctx.layer()
    d.polygon(ctx.P([(x-4,y+h+19),(x+w+4,y+h+19),(x+w-16,y+h+44),(x-26,y+h+44)]),
              fill=(40,36,60,86)); ctx.composite(im,blur=4)
    if plant: window_plant(ctx,x+w/2,y+h+4,w*0.9,plant,seed+3)
    return (x-12,y-7,x+w+12,y+h+46)

def window_plant(ctx, cx, cy, w, kind, seed=0):
    r = random.Random(seed)
    ctx.poly([(cx-w/2,cy),(cx+w/2,cy),(cx+w/2-7,cy+24),(cx-w/2+7,cy+24)],(166,92,64))
    ctx.rect((cx-w/2-3,cy-5,cx+w/2+3,cy+3),(190,108,76))
    if kind=="flowers":
        for _ in range(26):
            a=r.uniform(-1.2,1.2); ln=r.uniform(16,42)
            ex,ey=cx+math.sin(a)*w*0.42,cy-8-ln*math.cos(a*0.6)
            ctx.line(curve([(cx,cy-2),(cx+math.sin(a)*w*0.25,cy-ln*0.6),(ex,ey)],16),(62,110,66),3)
            blob(ctx,ex,ey,r.uniform(6,11),r.uniform(5,9),(74,128,74),seed=r.randint(0,999),wob=0.35)
        for _ in range(15):
            x=cx+r.uniform(-w*0.42,w*0.42); y=cy-r.uniform(16,50)
            for k in range(5):
                a=2*math.pi*k/5
                ctx.ell((x+7*math.cos(a)-6,y+7*math.sin(a)-6,x+7*math.cos(a)+6,y+7*math.sin(a)+6),
                        (232,112,128))
            ctx.ell((x-4,y-4,x+4,y+4),(250,214,110))
    elif kind=="herb":
        for _ in range(34):
            a=r.uniform(-0.9,0.9); ln=r.uniform(26,64)
            ctx.line(curve([(cx+r.uniform(-w*0.3,w*0.3),cy-2),
                            (cx+math.sin(a)*w*0.3,cy-ln*0.6),
                            (cx+math.sin(a)*w*0.46,cy-ln)],16),
                     shade((76,138,78),r.uniform(0.75,1.25)),4)
    else:  # trailing: sulur menjuntai beda bentuk
        for i in range(9):
            x=cx-w/2+ (i+0.5)*w/9; ln=r.uniform(38,96)
            pts=[(x,cy),(x+r.uniform(-14,14),cy+ln*0.5),(x+r.uniform(-20,20),cy+ln)]
            ctx.line(curve(pts,24),(70,124,72),3)
            for t in (0.3,0.55,0.8,1.0):
                blob(ctx,pts[0][0]+r.uniform(-12,12),cy+ln*t,9,7,(84,142,80),
                     seed=r.randint(0,999),wob=0.4)
        for _ in range(12):
            blob(ctx,cx+r.uniform(-w/2,w/2),cy-r.uniform(4,26),10,8,(88,148,84),
                 seed=r.randint(0,999),wob=0.4)

def awning(ctx, x, y, w, color, seed=0):
    """Awning berlipat: bidang miring bergelombang + bayangan ke bawah."""
    r=random.Random(seed); depth=58; drop=54
    # bayangan jatuh awning ke fasad/jendela bawah (ke kiri-bawah)
    im,d=ctx.layer()
    d.polygon(ctx.P([(x-46,y+drop+66),(x+w-30,y+drop+52),(x+w-8,y+drop+118),(x-70,y+drop+132)]),
              fill=(38,34,62,96)); ctx.composite(im,blur=6)
    n=9; sw=w/n
    for i in range(n):
        x0=x+i*sw; c = color if i%2==0 else (246,238,224)
        # tiap lipatan: terang di punggung, gelap di lembah
        ctx.poly([(x0,y),(x0+sw,y),(x0+sw-6,y+drop),(x0-6,y+drop)],shade(c,0.92))
        ctx.poly([(x0+sw*0.52,y+2),(x0+sw,y),(x0+sw-6,y+drop),(x0+sw*0.52-4,y+drop)],shade(c,0.72))
        ctx.line([(x0+sw*0.3,y+3),(x0+sw*0.3-5,y+drop-2)],shade(c,1.14)+(190,),5)
        # scallop tepi bawah
        ctx.ell((x0-6,y+drop-13,x0+sw-6,y+drop+13),shade(c,0.84))
    ctx.line([(x-6,y+drop),(x+w-6,y+drop)],shade(color,0.6),4)
    # penopang besi miring
    for sx in (x+16,x+w-22):
        ctx.line([(sx,y+drop-4),(sx-4,y+drop+44)],(70,66,72),5)
    return (x-70,y,x+w,y+drop+132)

def building(ctx, name, x, base, w, h, wall, roof_c, seed=0, windows=(),
             door_x=None, door_color=(90,70,60), sign=None, awning_spec=None,
             brick=False, depth=86):
    r=random.Random(seed); top=base-h
    # bayangan jatuh bangunan ke jalan (kiri-bawah, arah fajar sama)
    im,d=ctx.layer()
    d.polygon(ctx.P([(x-170,base+64),(x+w+depth-30,base+44),(x+w+depth,base+6),(x-40,base+10)]),
              fill=(34,32,58,84)); ctx.composite(im,blur=7)
    # dinding samping (kedalaman ke kanan-belakang) cahaya beda nyata: dingin gelap
    side=shade(mix(wall,(86,96,140),0.42),0.66)
    ctx.poly([(x+w,top),(x+w+depth,top-52),(x+w+depth,base-52),(x+w,base)],side)
    brush(ctx,(x+w,top-52,x+w+depth,base),side,seed=seed+1,n=170,alpha=30)
    # jendela kecil dinding samping (volume terbaca)
    window_unit(ctx,x+w+depth*0.34,top+h*0.30,34,54,lit=(seed%2==0),seed=seed+40,curtain=False)
    # fasad depan hangat kena fajar
    ctx.rect((x,top,x+w,base),wall)
    brush(ctx,(x,top,x+w,base),wall,seed=seed+2,n=900,alpha=34)
    ctx.line([(x+w-3,top+8),(x+w-3,base-8)],(255,214,160,190),7)
    ctx.line([(x+3,top+8),(x+3,base-8)],(70,66,92,130),6)
    # gradasi cahaya fasad: kanan terang, kiri teduh
    im,d=ctx.layer()
    for i in range(24):
        t=i/24; xx=x+w*t
        d.rectangle([xx*SS,top*SS,(xx+w/24)*SS,base*SS],
                    fill=(255,190,120,int(46*t)) if t>0.5 else (52,54,96,int(52*(0.5-t)*2)))
    ctx.composite(im)
    if brick:
        y=top+16
        while y<base-10:
            ctx.line([(x+6,y+r.uniform(-2,2)),(x+w-6,y+r.uniform(-2,2))],(150,116,102,110),3)
            xx=x+r.uniform(0,50)
            while xx<x+w-20:
                ctx.line([(xx,y),(xx+r.uniform(-3,3),y+24)],(150,116,102,90),3)
                xx+=r.uniform(64,104)
            y+=27
    # celah gelap tepi kiri: bangunan terpisah dari tetangganya, bukan menyatu
    ctx.rect((x,top,x+11,base),(46,44,68,150))
    ctx.rect((x+w-8,top,x+w,base),(255,216,168,120))
    # plint batu tinggi berblok + garis kontak gelap di kaki dinding
    ctx.rect((x,base-54,x+w,base),(116,104,96))
    brush(ctx,(x,base-54,x+w,base),(116,104,96),seed=seed+3,n=140,alpha=34)
    for bx in range(int(x)+26,int(x+w)-10,64):
        ctx.line([(bx,base-52),(bx+r.uniform(-3,3),base-3)],(74,66,62,170),3)
    ctx.rect((x,base-54,x+w,base-47),(188,172,152))
    ctx.rect((x,base-5,x+w,base),(40,38,56,190))
    # trotoar batu di depan fasad: alas rumah di atas jalan, jauh dari laut
    ctx.poly([(x-30,base+52),(x+w+depth+16,base+34),(x+w+depth,base-52),(x,base)],
             (172,156,138))
    brush(ctx,(x-30,base-52,x+w+depth+16,base+52),(172,156,138),seed=seed+4,n=200,alpha=26)
    for bx in range(int(x)-6,int(x+w+depth)-8,72):
        ctx.line([(bx,base+46),(bx+14,base-6)],(116,102,90,150),3)
    ctx.line([(x-30,base+52),(x+w+depth+16,base+34)],(84,76,70),7)   # curb gelap
    ctx.line([(x-30,base+45),(x+w+depth+16,base+27)],(222,206,182,200),4)
    # atap: bidang depan + bidang samping + lis berbayang + genteng bervariasi
    rh=h*0.34; ridge_y=top-rh
    ctx.poly([(x+w,top),(x+w+depth,top-52),(x+w/2+depth*0.55,ridge_y-40),(x+w/2,ridge_y)],
             shade(roof_c,0.62))                                     # atap samping gelap
    ctx.poly([(x-26,top+6),(x+w+26,top+6),(x+w/2,ridge_y)],roof_c)  # atap depan
    # genteng: baris offset, tiap keping jitter terang-gelap (bukan stempel)
    rows=7
    for i in range(rows):
        t0=i/rows; t1=(i+1)/rows
        y0=ridge_y+(top+6-ridge_y)*t0; y1=ridge_y+(top+6-ridge_y)*t1
        lx0=x+w/2-(w/2+26)*t0; rx0=x+w/2+(w/2+26)*t0
        lx1=x+w/2-(w/2+26)*t1; rx1=x+w/2+(w/2+26)*t1
        tw=44; off=(i%2)*tw/2
        xx=lx1+off
        while xx<rx1-8:
            f=r.uniform(0.74,1.22)
            ctx.poly([(xx,y1),(min(xx+tw,rx1),y1),(min(xx+tw-6,rx0),y0+4),(xx+6,y0+4)],
                     shade(roof_c,f))
            ctx.line([(xx,y1),(min(xx+tw,rx1),y1)],shade(roof_c,0.55)+(170,),3)
            xx+=tw+r.uniform(-3,3)
    ctx.line([(x+w/2,ridge_y),(x+w/2+depth*0.55,ridge_y-40)],shade(roof_c,1.25),9)  # bubungan terang
    ctx.line([(x-26,top+6),(x+w/2,ridge_y)],shade(roof_c,0.6),6)
    ctx.line([(x+w+26,top+6),(x+w/2,ridge_y)],shade(roof_c,1.3),6)   # tepi kena cahaya
    # lis atap tebal + bayangan lis ke fasad
    ctx.poly([(x-26,top+6),(x+w+26,top+6),(x+w+18,top+22),(x-18,top+22)],shade(roof_c,0.58))
    im,d=ctx.layer()
    d.polygon(ctx.P([(x-18,top+22),(x+w+18,top+22),(x+w-30,top+74),(x-66,top+74)]),
              fill=(40,36,64,104)); ctx.composite(im,blur=5)
    # cerobong bervolume + asap tipis (tanda kehidupan)
    chx=x+w*0.72
    ctx.poly([(chx,ridge_y+34),(chx+44,ridge_y+34),(chx+44,ridge_y-58),(chx,ridge_y-58)],(168,104,84))
    ctx.poly([(chx+44,ridge_y+34),(chx+62,ridge_y+22),(chx+62,ridge_y-70),(chx+44,ridge_y-58)],
             (122,76,66))
    ctx.rect((chx-6,ridge_y-70,chx+68,ridge_y-56),(196,150,124))
    for i in range(5):
        blob(ctx,chx+30+i*26,ridge_y-92-i*30,26+i*13,15+i*7,(232,224,228,86-i*13),
             seed=seed+60+i,wob=0.35)
    if sign:
        # papan nama: lebar dari UKURAN TEKS NYATA + padding, di tengah fasad,
        # di bawah bayangan lis — teks tidak pernah kepotong tepi papan/fasad
        sx,sy,txt,sz=sign
        tw=ctx.d.textlength(txt,font=_font(sz,True))/SS
        bw,bh=tw+44,sz+20
        bx=x+(w-bw)/2; by=top+max(sy,30)
        ctx.poly([(bx-6,by+bh),(bx+bw+6,by+bh),(bx+bw,by+bh+10),(bx,by+bh+10)],
                 (40,38,58,120))
        ctx.rect((bx,by,bx+bw,by+bh),(44,66,84))
        ctx.rect((bx,by,bx+bw,by+bh),None,outline=(214,182,120),width=3)
        for px in (bx+16,bx+bw-16):  # paku papan
            ctx.ell((px-4,by+bh/2-4,px+4,by+bh/2+4),(214,182,120))
        ctx.text((bx+bw/2,by+bh/2+1),txt,sz,(246,232,200),bold=True)
    for wd in windows:
        window_unit(ctx,x+wd["dx"],top+wd["dy"],wd.get("w",74),wd.get("h",104),
                    lit=wd.get("lit",True),seed=seed+wd["dx"],plant=wd.get("plant"))
    if awning_spec:
        a=awning_spec
        bb=awning(ctx,x+a["dx"],top+a["dy"],a["w"],a["color"],seed=seed+9)
        ctx.rec(name+"-awning","awning",bb,zone="street")
    if door_x is not None:
        dx=x+door_x; dw,dh=76,148
        ctx.rect((dx-9,base-dh-9,dx+dw+9,base),(92,78,68))          # kusen ceruk
        ctx.rect((dx,base-dh,dx+dw,base),door_color)
        brush(ctx,(dx,base-dh,dx+dw,base),door_color,seed=seed+5,n=90,alpha=30)
        for i in range(4):
            ctx.line([(dx+10+i*18,base-dh+6),(dx+10+i*18,base-6)],shade(door_color,0.66),3)
        ctx.rect((dx+12,base-dh+18,dx+dw-12,base-dh+66),None,outline=shade(door_color,0.6),width=4)
        ctx.ell((dx+dw-20,base-80,dx+dw-6,base-66),(232,196,110))
        # undakan batu + keset + pot di pintu
        ctx.poly([(dx-16,base),(dx+dw+16,base),(dx+dw+30,base+16),(dx-30,base+16)],(178,164,148))
        ctx.rec(name+"-door","door",(dx,base-dh,dx+dw,base),support_y=base,zone="street",
                meta={"street_y":base})
    return ctx.rec(name,"building",(x-26,ridge_y-70,x+w+depth,base+58),
                   support_y=base,zone="street",meta={"ground_y":base})

# ================= PROPS =================
def crate(ctx,name,cx,base,w=150,h=92,seed=0,tilt=0,fish=False,ice=True,zone="street"):
    r=random.Random(seed)
    contact_shadow(ctx,cx,base+6,w*0.62,12)
    cast_shadow(ctx,[(cx-w/2,base-h),(cx+w/2,base-h),(cx+w/2,base),(cx-w/2,base)],
                dx=-w*0.42,dy=12,alpha=70)
    a=math.radians(tilt); ca,sa=math.cos(a),math.sin(a)
    def T(px,py):
        dx,dy=px-cx,py-base
        return (cx+dx*ca-dy*sa, base+dx*sa+dy*ca)
    depth=w*0.30
    # sisi kanan gelap + muka depan + bibir atas (volume)
    ctx.poly([T(cx+w/2,base-h),T(cx+w/2+depth,base-h-depth*0.42),
              T(cx+w/2+depth,base-depth*0.42),T(cx+w/2,base)],(128,92,58))
    ctx.poly([T(cx-w/2,base-h),T(cx+w/2,base-h),T(cx+w/2,base),T(cx-w/2,base)],(178,132,82))
    brush(ctx,(cx-w/2,base-h,cx+w/2,base),(178,132,82),seed=seed,n=150,alpha=30)
    for i in range(4):
        y=base-h+ (i+0.5)*h/4
        ctx.line([T(cx-w/2+5,y),T(cx+w/2-5,y)],(120,84,50,170),4)
    for sx in (-w/2+8,-w/6,w/6,w/2-8):
        ctx.line([T(cx+sx,base-h+4),T(cx+sx,base-4)],(140,100,60,150),7)
    # rongga dalam gelap (latar bersih untuk ikan)
    ctx.poly([T(cx-w/2,base-h),T(cx-w/2+depth*0.7,base-h-depth*0.42),
              T(cx+w/2+depth,base-h-depth*0.42),T(cx+w/2,base-h)],(74,64,58))
    if ice:
        for _ in range(30):
            x=cx+r.uniform(-w*0.44,w*0.5); y=base-h-r.uniform(0,depth*0.34)
            blob(ctx,x,y,r.uniform(9,20),r.uniform(5,10),
                 shade((226,240,248),r.uniform(0.85,1.05)),seed=r.randint(0,999),wob=0.4)
    fish_bbox=None
    if fish:
        fish_bbox=fish_in_crate(ctx,cx+depth*0.2,base-h-depth*0.16,w*0.64,seed+2)
    ctx.line([T(cx-w/2,base-h),T(cx+w/2,base-h)],(214,168,110),8)
    rec=ctx.rec(name,"crate",(cx-w/2-30,base-h-depth*0.6,cx+w/2+depth,base+14),
                support_y=base,zone=zone,meta={"w":w})
    if fish_bbox:
        ctx.rec(name+"-fish","fish",fish_bbox,support_y=base-h,zone=zone,
                meta={"crate_w":w})
    return rec

def fish_in_crate(ctx,cx,cy,w,seed=0):
    """Ikan oranye besar terbaca: badan, ekor, sirip, mata, sisik."""
    r=random.Random(seed); h=w*0.34
    body=curve([(cx-w/2,cy),(cx-w*0.28,cy-h*0.62),(cx+w*0.12,cy-h*0.66),
                (cx+w*0.38,cy-h*0.28),(cx+w*0.44,cy),(cx+w*0.36,cy+h*0.4),
                (cx-w*0.05,cy+h*0.58),(cx-w*0.36,cy+h*0.34)],70)
    ctx.poly(body,(240,122,52))
    brush(ctx,(cx-w/2,cy-h,cx+w/2,cy+h),(240,122,52),seed=seed,n=110,alpha=34)
    ctx.poly(curve([(cx-w*0.44,cy),(cx-w*0.66,cy-h*0.66),(cx-w*0.60,cy),
                    (cx-w*0.66,cy+h*0.66)],36),(214,92,44))          # ekor
    ctx.poly(curve([(cx-w*0.05,cy-h*0.55),(cx+w*0.08,cy-h*1.02),
                    (cx+w*0.24,cy-h*0.5)],30),(250,160,74))          # sirip atas
    ctx.poly(curve([(cx+w*0.02,cy+h*0.3),(cx+w*0.16,cy+h*0.78),
                    (cx+w*0.26,cy+h*0.28)],30),(250,160,74))
    ctx.poly(curve([(cx-w*0.3,cy+h*0.28),(cx+w*0.3,cy+h*0.34),(cx+w*0.4,cy+h*0.1),
                    (cx-w*0.2,cy+h*0.02)],40),(255,196,128,190))     # perut terang
    for i in range(6):                                                # sisik lengkung
        x=cx-w*0.28+i*w*0.11
        ctx.line(curve([(x,cy-h*0.42),(x+w*0.05,cy),(x,cy+h*0.42)],20),
                 (196,80,38,150),3)
    ctx.line(curve([(cx+w*0.28,cy-h*0.44),(cx+w*0.36,cy),(cx+w*0.28,cy+h*0.44)],24),
             (196,80,38),4)                                           # insang
    ctx.ell((cx+w*0.33,cy-h*0.30,cx+w*0.33+17,cy-h*0.30+17),(255,250,240))
    ctx.ell((cx+w*0.33+5,cy-h*0.30+5,cx+w*0.33+13,cy-h*0.30+13),(30,26,30))
    ctx.line(curve([(cx+w*0.44,cy+h*0.06),(cx+w*0.38,cy+h*0.2)],12),(170,64,34),4)
    return (cx-w*0.68,cy-h*1.05,cx+w*0.46,cy+h*0.85)

def barrel(ctx,name,cx,base,w=92,h=128,seed=0,zone="dock"):
    r=random.Random(seed)
    contact_shadow(ctx,cx,base+5,w*0.66,11)
    cast_shadow(ctx,[(cx-w/2,base-h),(cx+w/2,base-h),(cx+w/2,base),(cx-w/2,base)],
                dx=-w*0.5,dy=12,alpha=72)
    pts=[]
    for i in range(13):
        t=i/12; y=base-h+t*h; bulge=1+0.13*math.sin(math.pi*t)
        pts.append((cx-w/2*bulge,y))
    for i in range(12,-1,-1):
        t=i/12; y=base-h+t*h; bulge=1+0.13*math.sin(math.pi*t)
        pts.append((cx+w/2*bulge,y))
    ctx.poly(curve(pts,90),(146,104,66))
    brush(ctx,(cx-w/2,base-h,cx+w/2,base),(146,104,66),seed=seed,n=130,alpha=32)
    for i in range(-2,3):  # papan vertikal melengkung ikut bulge
        x=cx+i*w*0.19
        ctx.line(curve([(x,base-h+4),(x+i*4,base-h/2),(x,base-4)],24),(104,72,44,160),3)
    # cahaya kanan, teduh kiri (volume silinder)
    im,d=ctx.layer()
    d.rectangle([(cx+w*0.16)*SS,(base-h)*SS,(cx+w*0.56)*SS,base*SS],fill=(255,196,130,52))
    d.rectangle([(cx-w*0.56)*SS,(base-h)*SS,(cx-w*0.18)*SS,base*SS],fill=(40,38,70,66))
    ctx.composite(im,blur=8)
    for t in (0.10,0.5,0.9):
        y=base-h+t*h; bulge=1+0.13*math.sin(math.pi*t)
        ctx.line(curve([(cx-w/2*bulge,y),(cx,y+7),(cx+w/2*bulge,y)],24),(74,72,84),7)
    ctx.ell((cx-w/2,base-h-13,cx+w/2,base-h+13),(188,146,98))
    ctx.ell((cx-w/2,base-h-13,cx+w/2,base-h+13),None,outline=(110,78,48),width=4)
    ctx.line([(cx-w*0.32,base-h-8),(cx+w*0.3,base-h+8)],(140,100,62,150),3)
    return ctx.rec(name,"barrel",(cx-w*0.62,base-h-14,cx+w*0.62,base+10),
                   support_y=base,zone=zone)

def bollard(ctx,name,cx,base,seed=0):
    contact_shadow(ctx,cx,base+4,44,9)
    cast_shadow(ctx,[(cx-22,base-74),(cx+22,base-74),(cx+26,base),(cx-26,base)],
                dx=-58,dy=10,alpha=76)
    ctx.poly([(cx-24,base),(cx-19,base-62),(cx+19,base-62),(cx+24,base)],(58,66,84))
    ctx.ell((cx-27,base-84,cx+27,base-54),(74,84,104))
    ctx.line([(cx+10,base-78),(cx+14,base-8)],(190,205,225,170),6)
    # tali tambat melilit
    for i in range(3):
        ctx.line(curve([(cx-24,base-52+i*11),(cx,base-44+i*11),(cx+24,base-52+i*11)],24),
                 (196,168,120),6)
    return ctx.rec(name,"bollard",(cx-30,base-86,cx+30,base+8),support_y=base,zone="dock")

def rope_coil(ctx,cx,base,r=52,seed=0):
    contact_shadow(ctx,cx,base+4,r*1.05,10)
    for i,rr in enumerate((r,r*0.78,r*0.55,r*0.34)):
        ctx.ell((cx-rr,base-rr*0.42-i*7,cx+rr,base+rr*0.42-i*7),None,
                outline=shade((196,168,120),0.85+0.1*i),width=9)
    ctx.line(curve([(cx+r*0.7,base-6),(cx+r*1.5,base+8),(cx+r*2.2,base-2)],30),
             (196,168,120),8)
    return ctx.rec("rope-coil","prop",(cx-r,base-r*0.6,cx+r*2.3,base+14),
                   support_y=base,zone="dock")

def net_drape(ctx,x,y,w,h,seed=0):
    """Jaring nelayan tergantung: grid tali melengkung + pelampung gabus."""
    r=random.Random(seed)
    ctx.line([(x-10,y),(x+w+10,y-8)],(120,96,70),7)
    for i in range(11):
        t=i/10; sag=math.sin(math.pi*t)*26
        ctx.line(curve([(x+t*w,y),(x+t*w+r.uniform(-8,8),y+h*0.55+sag*0.5),
                        (x+t*w+r.uniform(-14,14),y+h+sag)],30),(210,200,180,190),2.5)
    for j in range(7):
        t=j/6
        ctx.line(curve([(x,y+t*h),(x+w*0.5,y+t*h+24),(x+w,y+t*h-6)],36),
                 (210,200,180,170),2.5)
    for i in range(7):
        t=i/6; ctx.ell((x+t*w-9,y-14+math.sin(math.pi*t)*8,x+t*w+9,y+4+math.sin(math.pi*t)*8),
                       (226,150,92))
    return ctx.rec("net","prop",(x-12,y-16,x+w+12,y+h+30),zone="dock")

def street_lamp(ctx,name,cx,base,h=250,seed=0,zone="street"):
    cast_shadow(ctx,[(cx-8,base-h),(cx+8,base-h),(cx+10,base),(cx-10,base)],
                dx=-h*0.42,dy=14,alpha=80)
    contact_shadow(ctx,cx,base+4,40,9)
    light_pool(ctx,cx,base+8,190,42,alpha=130)
    glow(ctx,cx,base-h+26,120,alpha=150)
    ctx.poly([(cx-17,base),(cx-8,base-44),(cx+8,base-44),(cx+17,base)],(52,60,78))
    ctx.line([(cx,base-40),(cx,base-h+52)],(52,60,78),11)
    ctx.line([(cx+4,base-40),(cx+4,base-h+52)],(170,185,210,150),3)
    # lentera kaca menyala + tutup
    ctx.poly([(cx-27,base-h+52),(cx+27,base-h+52),(cx+19,base-h+2),(cx-19,base-h+2)],
             (255,214,130))
    brush(ctx,(cx-24,base-h+4,cx+24,base-h+50),(255,214,130),seed=seed,n=36,alpha=44)
    ctx.poly([(cx-34,base-h+4),(cx+34,base-h+4),(cx,base-h-34)],(44,52,70))
    ctx.ell((cx-6,base-h-46,cx+6,base-h-32),(44,52,70))
    ctx.line([(cx,base-h+2),(cx,base-h+52)],(70,64,60),4)
    return ctx.rec(name,"lamp",(cx-36,base-h-46,cx+36,base+10),support_y=base,zone=zone,
                   meta={"light_x":cx,"light_y":base-h+26})

def bush(ctx,name,cx,base,w=150,h=92,seed=0,flowers=None):
    r=random.Random(seed)
    contact_shadow(ctx,cx,base+4,w*0.55,10)
    cast_shadow(ctx,[(cx-w/2,base-h),(cx+w/2,base-h),(cx+w/2,base),(cx-w/2,base)],
                dx=-w*0.4,dy=10,alpha=64)
    for i in range(30):
        a=r.uniform(0,2*math.pi); rr=r.uniform(0.15,1.0)
        x=cx+math.cos(a)*w/2*rr; y=base-h/2+math.sin(a)*h/2*rr
        f=0.7+0.55*((x-(cx-w/2))/w)          # kanan kena cahaya
        blob(ctx,x,y,r.uniform(20,42),r.uniform(15,30),
             shade((74,128,76),f*r.uniform(0.85,1.15)),seed=r.randint(0,999),wob=0.32)
    for _ in range(60):  # daun kecil
        x=cx+r.uniform(-w/2,w/2); y=base-r.uniform(4,h)
        ctx.line([(x,y),(x+r.uniform(6,15),y-r.uniform(4,11))],
                 shade((110,168,96),r.uniform(0.8,1.3)),3.5)
    if flowers:
        for _ in range(20):
            x=cx+r.uniform(-w*0.44,w*0.44); y=base-r.uniform(10,h*0.92)
            for k in range(5):
                a=2*math.pi*k/5
                ctx.ell((x+6*math.cos(a)-5,y+6*math.sin(a)-5,x+6*math.cos(a)+5,y+6*math.sin(a)+5),
                        flowers)
            ctx.ell((x-3,y-3,x+3,y+3),(252,220,120))
    return ctx.rec(name,"bush",(cx-w/2-8,base-h-8,cx+w/2+8,base+8),support_y=base,zone="street")

def grass_tuft(ctx,cx,base,seed=0,scale=1.0):
    r=random.Random(seed)
    for _ in range(26):
        a=r.uniform(-0.85,0.85); ln=r.uniform(30,72)*scale
        ctx.line(curve([(cx+r.uniform(-16,16)*scale,base),
                        (cx+math.sin(a)*ln*0.5,base-ln*0.65),
                        (cx+math.sin(a)*ln,base-ln)],18),
                 shade((92,152,92),r.uniform(0.75,1.3)),3.5*scale)
    return ctx.rec("grass","grass",(cx-50*scale,base-76*scale,cx+50*scale,base),zone="street")

def laundry_line(ctx,x0,y0,x1,y1,seed=0):
    """Jemuran antar bangunan: tanda kehidupan, kain berlipat tertiup angin."""
    r=random.Random(seed)
    ctx.line(curve([(x0,y0),((x0+x1)/2,(y0+y1)/2+36),(x1,y1)],40),(70,66,78),3.5)
    cols=[(238,232,220),(120,170,205),(232,140,120),(246,214,140),(150,200,170)]
    n=6
    for i in range(n):
        t=(i+0.7)/(n+0.4); x=x0+(x1-x0)*t; y=y0+(y1-y0)*t+math.sin(math.pi*t)*34
        w=r.uniform(52,74); h=r.uniform(58,88); c=cols[i%len(cols)]
        sway=r.uniform(6,18)
        pts=[(x-w/2,y),(x+w/2,y),(x+w/2+sway,y+h),(x-w/2+sway*0.4,y+h*0.94)]
        ctx.poly(curve(pts,36),c)
        for k in range(3):
            ctx.line(curve([(x-w/2+(k+1)*w/4,y+4),(x-w/2+(k+1)*w/4+sway*0.7,y+h*0.9)],16),
                     shade(c,0.78)+(150,),4)
        ctx.line([(x-w/2,y),(x+w/2,y)],shade(c,1.12),5)
    return ctx.rec("laundry","prop",(x0,y0-6,x1,y1+130),zone="street")

def market_stall(ctx,name,cx,base,seed=0):
    """Kios pasar: meja, tenda garis, peti sayur/buah berwarna (keramaian)."""
    r=random.Random(seed); w=300
    cast_shadow(ctx,[(cx-w/2,base-210),(cx+w/2,base-210),(cx+w/2,base),(cx-w/2,base)],
                dx=-120,dy=16,alpha=70)
    contact_shadow(ctx,cx,base+6,w*0.58,13)
    for sx in (-w/2+14,w/2-14):
        ctx.line([(cx+sx,base),(cx+sx,base-196)],(110,82,56),10)
    # tenda berlipat
    for i in range(8):
        x0=cx-w/2-24+i*(w+48)/8; c=(64,140,132) if i%2==0 else (246,238,220)
        ctx.poly([(x0,base-196),(x0+(w+48)/8,base-196),(x0+(w+48)/8-8,base-238),(x0-8,base-238)],
                 shade(c,0.9))
        ctx.poly([(x0+(w+48)/16,base-196),(x0+(w+48)/8,base-196),
                  (x0+(w+48)/8-8,base-238),(x0+(w+48)/16-6,base-238)],shade(c,0.7))
        ctx.ell((x0-8,base-208,x0+(w+48)/8-8,base-184),shade(c,0.84))
    # meja + taplak
    ctx.poly([(cx-w/2,base-96),(cx+w/2,base-96),(cx+w/2-16,base),(cx-w/2+16,base)],(150,104,68))
    brush(ctx,(cx-w/2,base-96,cx+w/2,base),(150,104,68),seed=seed,n=150,alpha=30)
    ctx.poly([(cx-w/2,base-96),(cx+w/2,base-96),(cx+w/2-8,base-58),(cx-w/2+8,base-58)],
             (238,230,214))
    # tumpukan hasil bumi
    piles=[((232,96,72),-w*0.32),((246,178,72),-w*0.10),((110,178,92),w*0.13),
           ((150,96,170),w*0.34)]
    for c,dx in piles:
        for row in range(3):
            for k in range(4-row):
                x=cx+dx+(k-(3-row)/2)*30; y=base-104-row*24
                ctx.ell((x-16,y-15,x+16,y+15),shade(c,r.uniform(0.85,1.12)))
                ctx.line([(x-8,y-10),(x-2,y-13)],(255,255,255,150),4)
    crate(ctx,name+"-crate",cx-w*0.34,base+2,w=104,h=64,seed=seed+4,ice=False)
    barrel(ctx,name+"-barrel",cx+w*0.40,base+2,w=72,h=102,seed=seed+5,zone="street")
    return ctx.rec(name,"stall",(cx-w/2-26,base-242,cx+w/2+26,base+12),
                   support_y=base,zone="street")

def cart(ctx,name,cx,base,seed=0,load="crates"):
    """Gerobak dorong beroda dengan muatan."""
    cast_shadow(ctx,[(cx-110,base-120),(cx+120,base-120),(cx+120,base),(cx-110,base)],
                dx=-90,dy=12,alpha=70)
    contact_shadow(ctx,cx,base+5,140,12)
    ctx.poly([(cx-118,base-118),(cx+118,base-118),(cx+96,base-52),(cx-96,base-52)],(150,104,66))
    brush(ctx,(cx-118,base-118,cx+118,base-52),(150,104,66),seed=seed,n=120,alpha=30)
    for i in range(5):
        x=cx-100+i*50; ctx.line([(x,base-114),(x-8,base-56)],(112,78,48,160),5)
    if load=="crates":
        crate(ctx,name+"-c1",cx-48,base-112,w=118,h=74,seed=seed+2,ice=False)
        crate(ctx,name+"-c2",cx+58,base-108,w=104,h=66,seed=seed+3,ice=True)
    else:
        for i in range(4):
            blob(ctx,cx-70+i*46,base-128,34,24,(226,204,168),seed=seed+i,wob=0.25)
    for wx in (cx-72,cx+72):
        ctx.ell((wx-34,base-68,wx+34,base),None,outline=(84,64,48),width=10)
        ctx.ell((wx-9,base-43,wx+9,base-25),(120,92,62))
        for k in range(6):
            a=math.pi*k/3
            ctx.line([(wx,base-34),(wx+30*math.cos(a),base-34+30*math.sin(a))],(120,92,62),5)
    ctx.line([(cx+112,base-104),(cx+176,base-76)],(110,82,56),9)   # pegangan
    ctx.line([(cx-112,base-104),(cx-168,base-80)],(110,82,56),9)
    return ctx.rec(name,"cart",(cx-172,base-196,cx+180,base+10),support_y=base,zone="street")

# ================= DERMAGA / PERAHU / MERCUSUAR =================
def dock(ctx, pts, seed=81):
    """Dermaga perspektif: papan bervariasi, ketebalan tepi, tiang penopang
    + brace silang masuk air, peristiwa latar depan diisi builder."""
    r=random.Random(seed)
    (fl,fr,br,bl)=pts  # depan-kiri, depan-kanan, belakang-kanan, belakang-kiri
    # tiang penopang di bawah tepi depan+kiri (sebelum permukaan)
    for t in (0.06,0.3,0.55,0.8,0.97):
        x=fl[0]+(fr[0]-fl[0])*t; y=fl[1]+(fr[1]-fl[1])*t
        ctx.poly([(x-17,y-6),(x+17,y-6),(x+13,y+118),(x-13,y+118)],(84,62,46))
        ctx.line([(x+8,y),(x+6,y+112)],(150,118,84,150),5)
        ctx.ell((x-46,y+104,x+46,y+130),None,outline=(220,238,248,150),width=4)
    for t in (0.25,0.55,0.85):
        x=bl[0]+(fl[0]-bl[0])*t; y=bl[1]+(fl[1]-bl[1])*t
        ctx.poly([(x-15,y-4),(x+15,y-4),(x+11,y+104),(x-11,y+104)],(78,58,44))
        ctx.ell((x-40,y+92,x+40,y+116),None,outline=(220,238,248,130),width=4)
    # brace silang antar tiang depan
    for t0,t1 in ((0.06,0.3),(0.3,0.55),(0.55,0.8)):
        x0=fl[0]+(fr[0]-fl[0])*t0; x1=fl[0]+(fr[0]-fl[0])*t1
        ctx.line([(x0,fl[1]+96),(x1,fl[1]+16)],(96,72,50),11)
        ctx.line([(x0,fl[1]+16),(x1,fl[1]+96)],(86,64,46),11)
    # ketebalan tepi depan + kiri (muka gelap)
    ctx.poly([fl,fr,(fr[0],fr[1]+40),(fl[0],fl[1]+40)],(104,76,52))
    ctx.poly([bl,fl,(fl[0],fl[1]+40),(bl[0],bl[1]+40)],(92,68,48))
    for t in [i/16 for i in range(17)]:
        x=fl[0]+(fr[0]-fl[0])*t
        ctx.line([(x,fl[1]+3),(x,fl[1]+38)],(72,52,36,170),4)
    # permukaan papan: jalur memanjang perspektif, tone per papan bervariasi
    n=13
    for i in range(n):
        t0,t1=i/n,(i+1)/n
        p=[(bl[0]+(br[0]-bl[0])*t0, bl[1]+(br[1]-bl[1])*t0),
           (bl[0]+(br[0]-bl[0])*t1, bl[1]+(br[1]-bl[1])*t1),
           (fl[0]+(fr[0]-fl[0])*t1, fl[1]+(fr[1]-fl[1])*t1),
           (fl[0]+(fr[0]-fl[0])*t0, fl[1]+(fr[1]-fl[1])*t0)]
        f=r.uniform(0.82,1.16)
        ctx.poly(p,shade((172,132,92),f))
        # serat kayu + sambungan papan acak
        for _ in range(7):
            tt=r.uniform(t0+0.01,t1-0.01); s0=r.uniform(0.05,0.8)
            x0=bl[0]+(br[0]-bl[0])*tt+(fl[0]-bl[0])*s0
            y0=bl[1]+(br[1]-bl[1])*tt+(fl[1]-bl[1])*s0
            x1=x0+(fl[0]-bl[0])*r.uniform(0.08,0.2); y1=y0+(fl[1]-bl[1])*r.uniform(0.08,0.2)
            ctx.line([(x0,y0),(x1,y1)],shade((140,104,70),f)+(130,),3)
        s=r.uniform(0.25,0.8)
        ctx.line([(p[0][0]+(p[3][0]-p[0][0])*s,p[0][1]+(p[3][1]-p[0][1])*s),
                  (p[1][0]+(p[2][0]-p[1][0])*s,p[1][1]+(p[2][1]-p[1][1])*s)],
                 (110,82,56,190),4)
    for i in range(n+1):  # celah antar papan
        t=i/n
        ctx.line([(bl[0]+(br[0]-bl[0])*t,bl[1]+(br[1]-bl[1])*t),
                  (fl[0]+(fr[0]-fl[0])*t,fl[1]+(fr[1]-fl[1])*t)],(104,78,54,200),4)
    # genangan cahaya fajar di papan + noda basah
    light_pool(ctx,(bl[0]+br[0])/2+180,(bl[1]+fl[1])/2,430,150,alpha=56)
    for _ in range(14):
        x=r.uniform(bl[0]+60,br[0]-40); y=r.uniform(bl[1]+30,fl[1]-30)
        blob(ctx,x,y,r.uniform(30,90),r.uniform(8,20),(96,76,60,70),
             seed=r.randint(0,999),wob=0.4)
    return ctx.rec("dock","dock",(bl[0]-20,bl[1]-6,fr[0],fr[1]+160),
                   support_y=bl[1],zone="dock")

def boat(ctx,name,cx,waterline,length=520,seed=73,flag=True,hull=(188,74,58),
         sail=True,zone="water"):
    r=random.Random(seed); L=length; deck=waterline-L*0.20
    # pantulan lambung bergelombang
    im,d=ctx.layer()
    for i in range(16):
        y=waterline+14+i*11; w=L*0.44*(1-i*0.028)
        off=math.sin(i*1.3)*16
        d.line([((cx-w+off)*SS,y*SS),((cx+w+off)*SS,y*SS)],
               fill=hull+(int(120*(1-i/17)),),width=int(7*SS))
    ctx.composite(im,blur=3)
    # lambung bervolume: sisi teduh, garis air, papan, haluan naik
    hull_pts=curve([(cx-L/2,deck-16),(cx-L*0.30,waterline+6),(cx,waterline+22),
                    (cx+L*0.34,waterline+2),(cx+L/2,deck-34),(cx+L*0.40,deck+8),
                    (cx-L*0.36,deck+10)],80)
    ctx.poly(hull_pts,hull)
    brush(ctx,(cx-L/2,deck-30,cx+L/2,waterline+22),hull,seed=seed,n=200,alpha=30)
    ctx.poly(curve([(cx-L/2,deck-16),(cx-L*0.3,waterline+6),(cx,waterline+22),
                    (cx+L*0.1,waterline+14),(cx-L*0.1,deck+6),(cx-L*0.36,deck+8)],60),
             shade(hull,0.68))                                   # sisi kiri teduh
    ctx.line(curve([(cx-L*0.44,deck+22),(cx,deck+40),(cx+L*0.44,deck+6)],40),
             (246,238,222),10)                                   # garis lambung
    for i in range(3):
        y=deck+34+i*26
        ctx.line(curve([(cx-L*0.40,y),(cx,y+16),(cx+L*0.42,y-14)],40),
                 shade(hull,0.62)+(150,),4)
    ctx.poly([(cx-L*0.40,deck+12),(cx+L*0.42,deck-2),(cx+L*0.36,deck-22),
              (cx-L*0.34,deck-8)],(196,156,108))                 # dek kayu
    # kabin kecil + jendela menyala + peti di dek
    ctx.poly([(cx-L*0.30,deck-6),(cx-L*0.30,deck-84),(cx-L*0.06,deck-92),
              (cx-L*0.06,deck-12)],(240,228,206))
    ctx.poly([(cx-L*0.33,deck-84),(cx-L*0.03,deck-94),(cx-L*0.08,deck-116),
              (cx-L*0.28,deck-108)],(96,110,128))
    window_unit(ctx,cx-L*0.24,deck-72,44,48,lit=True,seed=seed+4,curtain=False)
    crate(ctx,name+"-crate",cx+L*0.22,deck-8,w=92,h=56,seed=seed+6,ice=False,zone="water")
    barrel(ctx,name+"-barrel",cx+L*0.36,deck-4,w=56,h=78,seed=seed+7,zone="water")
    # tiang + layar berlekuk angin + tali-temali
    mast_x=cx+L*0.02; mast_top=deck-L*0.78
    ctx.line([(mast_x,deck-10),(mast_x,mast_top)],(110,82,56),10)
    if sail:
        sail_pts=curve([(mast_x+8,mast_top+16),(mast_x+L*0.34,mast_top+L*0.30),
                        (mast_x+L*0.40,deck-L*0.30),(mast_x+10,deck-L*0.24)],60)
        ctx.poly(sail_pts,(248,240,226))
        brush(ctx,(mast_x,mast_top,mast_x+L*0.42,deck-L*0.2),(248,240,226),
              seed=seed+8,n=140,alpha=24)
        for t in (0.25,0.5,0.75):  # jahitan + lekuk bayangan layar
            ctx.line(curve([(mast_x+10,mast_top+L*0.78*t),
                            (mast_x+L*0.30,mast_top+L*0.78*t+L*0.05),
                            (mast_x+L*0.40-L*0.06*t,deck-L*0.30+L*0.06*t)],30),
                     (206,190,166,170),4)
        ctx.poly(curve([(mast_x+8,mast_top+16),(mast_x+L*0.20,mast_top+L*0.28),
                        (mast_x+10,deck-L*0.24)],40),(226,212,190,160))
        ctx.line([(mast_x,deck-L*0.22),(mast_x+L*0.42,deck-L*0.28)],(110,82,56),8)
        # layar depan kecil
        ctx.poly(curve([(mast_x-8,mast_top+40),(mast_x-L*0.34,deck-L*0.34),
                        (mast_x-10,deck-L*0.26)],44),(240,230,212))
    for tx,ty in [(cx-L*0.46,deck-14),(cx+L*0.47,deck-30)]:
        ctx.line([(mast_x,mast_top+8),(tx,ty)],(80,74,80,200),3.5)
    flag_bbox=None
    if flag:
        fx,fy=mast_x,mast_top
        pts=curve([(fx,fy),(fx+104,fy+12),(fx+156,fy+42),(fx+90,fy+54),(fx,fy+64)],40)
        ctx.poly(pts,(216,52,48))
        ctx.poly(curve([(fx,fy+32),(fx+84,fy+36),(fx+90,fy+54),(fx,fy+64)],30),(178,38,40))
        ctx.line([(fx,fy),(fx,fy+64)],(90,70,54),6)
        flag_bbox=(fx-4,fy-4,fx+160,fy+68)
    # gelombang haluan + riak
    for i in range(4):
        ctx.line(curve([(cx-L*0.52-i*22,waterline+16+i*13),(cx-L*0.2,waterline+26+i*13),
                        (cx+L*0.3,waterline+18+i*13),(cx+L*0.56+i*20,waterline+8+i*13)],50),
                 (226,242,250,190-i*36),4)
    rec=ctx.rec(name,"boat",(cx-L/2-30,mast_top-6,cx+L/2+30,waterline+60),
                support_y=waterline,zone=zone,
                meta={"waterline_y":waterline})
    if flag_bbox:
        ctx.rec(name+"-flag","flag",flag_bbox,zone="water")
    return rec

def small_boat(ctx,name,cx,waterline,length=210,seed=0,hull=(74,128,140)):
    """Perahu latar kecil dengan nelayan siluet bekerja (keramaian background)."""
    L=length; deck=waterline-L*0.16
    ctx.poly(curve([(cx-L/2,deck),(cx-L*0.28,waterline+8),(cx+L*0.3,waterline+6),
                    (cx+L/2,deck-12),(cx+L*0.36,deck+8),(cx-L*0.34,deck+8)],50),hull)
    ctx.line(curve([(cx-L*0.42,deck+14),(cx,deck+26),(cx+L*0.42,deck+2)],30),
             (240,232,214),6)
    ctx.line([(cx,deck),(cx,deck-L*0.62)],(100,78,56),6)
    ctx.poly(curve([(cx+5,deck-L*0.60),(cx+L*0.30,deck-L*0.26),(cx+6,deck-L*0.14)],36),
             (242,234,218))
    # nelayan kecil menarik jaring
    ctx.ell((cx-L*0.30,deck-58,cx-L*0.30+30,deck-28),(226,172,132))
    ctx.poly(curve([(cx-L*0.31,deck-30),(cx-L*0.16,deck-44),(cx-L*0.13,deck+4),
                    (cx-L*0.30,deck+6)],30),(196,120,72))
    ctx.line(curve([(cx-L*0.18,deck-38),(cx-L*0.02,deck-22),(cx+L*0.08,deck+16)],24),
             (196,120,72),11)
    for i in range(3):
        ctx.line(curve([(cx-L*0.5-i*14,waterline+12+i*10),(cx,waterline+20+i*10),
                        (cx+L*0.52+i*14,waterline+8+i*10)],36),(222,240,248,150-i*40),3.5)
    return ctx.rec(name,"boat",(cx-L/2,deck-L*0.66,cx+L/2,waterline+44),
                   support_y=waterline,zone="water",meta={"waterline_y":waterline})

def lighthouse(ctx,name,cx,base,h=760,lit=True,beam_to=None,seed=93):
    """Mercusuar bervolume: menara meruncing berpita, galeri, ruang lampu,
    berkas berakibat (padam = berkas+jendela+pantulan ikut padam di builder)."""
    r=random.Random(seed); top=base-h; w_bot=h*0.30; w_top=h*0.185
    # batu karang penopang + ombak pecah
    for i in range(9):
        x=cx+r.uniform(-w_bot*0.95,w_bot*0.95); y=base+r.uniform(-6,42)
        blob(ctx,x,y,r.uniform(44,96),r.uniform(24,48),
             shade((104,106,122),r.uniform(0.75,1.2)),seed=r.randint(0,999),wob=0.3)
    for i in range(4):
        ctx.line(curve([(cx-w_bot-70-i*26,base+44+i*16),(cx,base+62+i*16),
                        (cx+w_bot+80+i*26,base+40+i*16)],44),
                 (230,244,250,200-i*42),5)
    contact_shadow(ctx,cx-h*0.10,base+30,w_bot*0.95,26,alpha=90)
    # badan menara: pita merah-putih mengikuti runcing, teduh kiri terang kanan
    bands=5; lamp_h=h*0.16; body_top=top+lamp_h+44
    for i in range(bands):
        t0,t1=i/bands,(i+1)/bands
        y0=body_top+(base-body_top)*t0; y1=body_top+(base-body_top)*t1
        wa=w_top+(w_bot-w_top)*t0; wb=w_top+(w_bot-w_top)*t1
        c=(206,64,54) if i%2==0 else (246,240,230)
        ctx.poly([(cx-wa/2,y0),(cx+wa/2,y0),(cx+wb/2,y1),(cx-wb/2,y1)],c)
        brush(ctx,(cx-wb/2,y0,cx+wb/2,y1),c,seed=seed+i,n=120,alpha=24)
        im,d=ctx.layer()
        d.polygon(ctx.P([(cx-wa/2,y0),(cx-wa*0.12,y0),(cx-wb*0.12,y1),(cx-wb/2,y1)]),
                  fill=(46,48,88,74))
        d.polygon(ctx.P([(cx+wa*0.22,y0),(cx+wa/2,y0),(cx+wb/2,y1),(cx+wb*0.22,y1)]),
                  fill=(255,196,130,58))
        ctx.composite(im,blur=6)
        ctx.line([(cx-wb/2,y1),(cx+wb/2,y1)],shade(c,0.62)+(170,),5)
    # jendela menara kecil berbingkai (ikut padam bersama lampu)
    for t in (0.34,0.66):
        y=body_top+(base-body_top)*t; w=w_top+(w_bot-w_top)*t
        ctx.ell((cx-24,y-34,cx+24,y+34),(92,78,68))
        ctx.ell((cx-17,y-27,cx+17,y+27),(255,206,120) if lit else (52,62,92))
        ctx.line([(cx,y-27),(cx,y+27)],(92,78,68),4)
    # pintu pangkal + undakan
    ctx.poly(curve([(cx-30,base),(cx-30,base-78),(cx,base-104),(cx+30,base-78),
                    (cx+30,base)],36),(84,64,58))
    ctx.ell((cx+12,base-52,cx+24,base-40),(232,196,110))
    # galeri: lantai menonjol, pagar, bayangan ke badan
    gy=body_top-6
    ctx.poly([(cx-w_top*0.78,gy),(cx+w_top*0.78,gy),(cx+w_top*0.66,gy+26),
              (cx-w_top*0.66,gy+26)],(66,70,92))
    im,d=ctx.layer()
    d.polygon(ctx.P([(cx-w_top*0.66,gy+26),(cx+w_top*0.66,gy+26),
                     (cx+w_top*0.4,gy+86),(cx-w_top*0.8,gy+86)]),fill=(40,38,66,92))
    ctx.composite(im,blur=5)
    for i in range(13):
        x=cx-w_top*0.72+i*(w_top*1.44/12)
        ctx.line([(x,gy-46),(x,gy)],(52,56,76),5)
    ctx.line([(cx-w_top*0.76,gy-46),(cx+w_top*0.76,gy-46)],(52,56,76),7)
    # ruang lampu
    lw=w_top*0.92; ly1=gy-46; ly0=ly1-lamp_h
    if lit:
        glow(ctx,cx,(ly0+ly1)/2,lamp_h*1.5,alpha=190)
    ctx.rect((cx-lw/2,ly0,cx+lw/2,ly1),(255,216,132) if lit else (58,70,102))
    if lit:
        brush(ctx,(cx-lw/2,ly0,cx+lw/2,ly1),(255,216,132),seed=seed+9,n=80,alpha=42)
        ctx.ell((cx-26,(ly0+ly1)/2-30,cx+26,(ly0+ly1)/2+30),(255,244,200))
        for k in range(3):
            ctx.line(curve([(cx-lw/2+8,ly0+18+k*30),(cx,ly0+8+k*30),
                            (cx+lw/2-8,ly0+18+k*30)],24),(240,180,92,200),5)
    else:
        ctx.poly([(cx-lw/2+8,ly1),(cx-lw*0.1,ly0),(cx+lw*0.16,ly0),(cx-lw*0.24,ly1)],
                 (150,182,218,110))
    for i in range(5):
        x=cx-lw/2+i*lw/4; ctx.line([(x,ly0),(x,ly1)],(52,56,76),7)
    ctx.rect((cx-lw/2,ly0,cx+lw/2,ly1),None,outline=(52,56,76),width=8)
    # atap kerucut + bola penangkal
    ctx.poly([(cx-lw*0.68,ly0),(cx+lw*0.68,ly0),(cx,ly0-lamp_h*0.72)],(52,62,88))
    ctx.poly([(cx,ly0-lamp_h*0.72),(cx+lw*0.68,ly0),(cx+lw*0.2,ly0)],(78,92,122))
    ctx.line([(cx,ly0-lamp_h*0.72),(cx,ly0-lamp_h*0.72-34)],(52,56,76),5)
    ctx.ell((cx-10,ly0-lamp_h*0.72-52,cx+10,ly0-lamp_h*0.72-32),(216,64,54))
    beam_bbox=None
    if lit and beam_to:
        bx,by=beam_to; cy=(ly0+ly1)/2
        im,d=ctx.layer()
        for i,(spread,a) in enumerate(((150,42),(104,66),(58,96))):
            d.polygon(ctx.P([(cx-lw/2,cy-14),(bx,by-spread),(bx,by+spread),(cx-lw/2,cy+14)]),
                      fill=(255,222,150,a))
        ctx.composite(im,blur=14)
        beam_bbox=(bx,by-165,cx,max(cy,by)+165)
        ctx.rec(name+"-beam","beam",beam_bbox,zone="sky")
    ctx.rec(name+"-lamp","lamp",(cx-lw/2-8,ly0-8,cx+lw/2+8,ly1+8),zone="sky",
            meta={"light_x":cx,"light_y":(ly0+ly1)//2})
    return ctx.rec(name,"lighthouse",(cx-w_bot-90,ly0-lamp_h-56,cx+w_bot+90,base+70),
                   support_y=base,zone="dock",meta={"ground_y":base})

# ================= KARAKTER =================
def _limb(ctx,p0,p1,w0,w1,color,seed=0):
    """Anggota tubuh meruncing dengan sendi bulat + teduh sisi kiri."""
    dx,dy=p1[0]-p0[0],p1[1]-p0[1]; ln=math.hypot(dx,dy) or 1
    nx,ny=-dy/ln,dx/ln
    pts=[(p0[0]+nx*w0/2,p0[1]+ny*w0/2),(p1[0]+nx*w1/2,p1[1]+ny*w1/2),
         (p1[0]-nx*w1/2,p1[1]-ny*w1/2),(p0[0]-nx*w0/2,p0[1]-ny*w0/2)]
    ctx.poly(curve(pts,36),color)
    ctx.ell((p0[0]-w0/2,p0[1]-w0/2,p0[0]+w0/2,p0[1]+w0/2),color)
    ctx.ell((p1[0]-w1/2,p1[1]-w1/2,p1[0]+w1/2,p1[1]+w1/2),color)
    # highlight sisi kanan (arah cahaya) + teduh kiri
    ctx.line([(p0[0]+nx*w0*0.28,p0[1]+ny*w0*0.28),(p1[0]+nx*w1*0.28,p1[1]+ny*w1*0.28)],
             shade(color,1.22)+(170,),max(3,w0*0.20))
    ctx.line([(p0[0]-nx*w0*0.32,p0[1]-ny*w0*0.32),(p1[0]-nx*w1*0.32,p1[1]-ny*w1*0.32)],
             shade(color,0.72)+(170,),max(3,w0*0.22))

def _hand_grip(ctx,pt,angle_deg,skin,scale=1.0):
    """Tangan menggenggam: telapak + 4 jari melilit benda + ibu jari.
    angle = arah benda yang dipegang (derajat)."""
    a=math.radians(angle_deg); ux,uy=math.cos(a),math.sin(a); nx,ny=-uy,ux
    s=scale
    # telapak di belakang benda
    ctx.ell((pt[0]-17*s,pt[1]-15*s,pt[0]+17*s,pt[1]+15*s),shade(skin,0.94))
    # empat jari melilit melintasi benda, ruas terlihat
    for i in range(4):
        off=(i-1.5)*9.5*s
        bx,by=pt[0]+ux*off,pt[1]+uy*off
        pts=[(bx+nx*13*s,by+ny*13*s),(bx+nx*4*s+ux*3*s,by+ny*4*s+uy*3*s),
             (bx-nx*8*s+ux*2*s,by-ny*8*s+uy*2*s),(bx-nx*14*s,by-ny*14*s)]
        ctx.line(curve(pts,24),shade(skin,1.04-0.05*i),8.5*s)
        ctx.line(curve(pts,24)[4:9],shade(skin,0.74)+(180,),2.2*s)   # garis ruas
        ctx.ell((pts[-1][0]-4.5*s,pts[-1][1]-4.5*s,pts[-1][0]+4.5*s,pts[-1][1]+4.5*s),
                shade(skin,1.08))                                    # ujung jari
    # ibu jari menyilang di depan
    pts=[(pt[0]-ux*15*s+nx*10*s,pt[1]-uy*15*s+ny*10*s),
         (pt[0]-ux*2*s-nx*2*s,pt[1]-uy*2*s-ny*2*s),
         (pt[0]+ux*13*s-nx*9*s,pt[1]+uy*13*s-ny*9*s)]
    ctx.line(curve(pts,24),shade(skin,1.10),9*s)
    ctx.ell((pts[-1][0]-5*s,pts[-1][1]-5*s,pts[-1][0]+5*s,pts[-1][1]+5*s),shade(skin,1.14))

def _hand_open(ctx,pt,skin,scale=1.0,facing=1):
    s=scale
    ctx.ell((pt[0]-14*s,pt[1]-12*s,pt[0]+14*s,pt[1]+12*s),skin)
    for i in range(4):
        a=math.radians(-30+i*22)*facing
        ex=pt[0]+math.cos(a)*24*s*facing; ey=pt[1]+math.sin(a)*24*s+6*s
        ctx.line(curve([pt,((pt[0]+ex)/2,pt[1]+4*s),(ex,ey)],16),shade(skin,1.05),7*s)
    ctx.line(curve([pt,(pt[0]+8*s*facing,pt[1]-12*s),(pt[0]+18*s*facing,pt[1]-14*s)],16),
             shade(skin,1.1),7.5*s)

def _head(ctx,cx,cy,r,facing,skin,hair,hair_style=None,beard=None,hat=None,
          nose=1.0,chin=1.0,look=(0.5,0.1),seed=0,old=False):
    f=facing
    # tengkorak profil: dahi-hidung-bibir-dagu-rahang berbeda per orang
    pts=[(cx-f*r*0.82,cy-r*0.55),(cx-f*r*0.55,cy-r*0.98),(cx+f*r*0.30,cy-r*1.02),
         (cx+f*r*0.78,cy-r*0.62),(cx+f*r*0.84,cy-r*0.18),
         (cx+f*r*(0.84+0.30*nose),cy+r*0.10),          # hidung
         (cx+f*r*0.80,cy+r*0.30),(cx+f*r*0.86,cy+r*0.44),  # bibir
         (cx+f*r*0.72*chin,cy+r*0.78),                # dagu
         (cx+f*r*0.30,cy+r*0.98),(cx-f*r*0.35,cy+r*0.92),
         (cx-f*r*0.80,cy+r*0.45)]
    ctx.poly(curve(pts,80),skin)
    brush(ctx,(cx-r,cy-r,cx+r,cy+r),skin,seed=seed,n=50,alpha=22)
    # teduh belakang kepala, terang wajah menghadap fajar
    im,d=ctx.layer()
    d.ellipse([(cx-r)*SS,(cy-r)*SS,(cx+r*0.1)*SS,(cy+r)*SS],fill=(90,70,90,52))
    ctx.composite(im,blur=6)
    # telinga + detail dalam
    ctx.ell((cx-f*r*0.28-9,cy-2,cx-f*r*0.28+9,cy+22),shade(skin,0.92))
    ctx.line(curve([(cx-f*r*0.28-3,cy+4),(cx-f*r*0.28+3,cy+10),(cx-f*r*0.28-2,cy+16)],14),
             shade(skin,0.68),2.5)
    # mata: putih, iris mengikuti look, kelopak, alis
    ex,ey=cx+f*r*0.42,cy-r*0.10
    ctx.ell((ex-8,ey-5,ex+8,ey+5),(252,248,242))
    ctx.ell((ex+look[0]*4*f-3.5,ey+look[1]*3-3.5,ex+look[0]*4*f+3.5,ey+look[1]*3+3.5),(52,40,34))
    ctx.ell((ex+look[0]*6*f-1,ey-4,ex+look[0]*6*f+3,ey), (255,255,255))
    ctx.line(curve([(ex-12,ey-5),(ex,ey-10),(ex+12,ey-4)],16),shade(skin,0.6),3)
    ctx.line(curve([(ex-14,ey-20),(ex+2,ey-26 if not old else ey-18),(ex+15,ey-19)],16),
             shade(hair,0.9) if not old else (226,222,216),6)
    # hidung bayangan + mulut + pipi
    ctx.line(curve([(cx+f*r*0.82,cy+r*0.16),(cx+f*r*0.72,cy+r*0.30)],10),shade(skin,0.7),3)
    ctx.line(curve([(cx+f*r*0.66,cy+r*0.52),(cx+f*r*0.84,cy+r*0.50)],10),
             (150,84,74),3.5)
    blob(ctx,cx+f*r*0.38,cy+r*0.34,r*0.30,r*0.20,(232,140,116,86),seed=seed+2,wob=0.3)
    if old:
        for i in range(3):
            ctx.line(curve([(cx+f*r*0.1,cy-r*(0.52-i*0.13)),(cx+f*r*0.62,cy-r*(0.56-i*0.13))],14),
                     shade(skin,0.78)+(150,),2.5)
    if beard:
        pts=[(cx+f*r*0.86,cy+r*0.34),(cx+f*r*0.98,cy+r*0.95),(cx+f*r*0.55,cy+r*1.72),
             (cx+f*r*0.05,cy+r*1.86),(cx-f*r*0.42,cy+r*1.30),(cx-f*r*0.30,cy+r*0.55),
             (cx+f*r*0.30,cy+r*0.62)]
        ctx.poly(curve(pts,60),beard)
        rr=random.Random(seed+5)
        for _ in range(46):
            x=cx+rr.uniform(-r*0.3,r*0.8); y=cy+rr.uniform(r*0.6,r*1.5)
            ctx.line(curve([(x,y),(x+rr.uniform(-6,10),y+rr.uniform(16,40))],10),
                     shade(beard,rr.uniform(0.78,1.08))+(170,),3)
        ctx.line(curve([(cx+f*r*0.62,cy+r*0.52),(cx+f*r*0.86,cy+r*0.50)],10),
                 (150,84,74),4)  # mulut tetap terlihat di janggut
    if hair_style=="bun":
        ctx.poly(curve([(cx-f*r*0.92,cy-r*0.2),(cx-f*r*0.8,cy-r*0.95),(cx-f*r*0.1,cy-r*1.14),
                        (cx+f*r*0.62,cy-r*0.92),(cx+f*r*0.80,cy-r*0.55),
                        (cx+f*r*0.34,cy-r*0.72),(cx-f*r*0.3,cy-r*0.66),
                        (cx-f*r*0.62,cy-r*0.1),(cx-f*r*0.55,cy+r*0.55),
                        (cx-f*r*0.9,cy+r*0.5)],70),hair)
        ctx.ell((cx-f*r*1.18,cy-r*0.98,cx-f*r*0.52,cy-r*0.34),hair)   # sanggul
        ctx.line(curve([(cx-f*r*1.05,cy-r*0.85),(cx-f*r*0.8,cy-r*0.55)],12),
                 shade(hair,1.5)+(170,),4)
        for i in range(5):
            ctx.line(curve([(cx-f*r*0.7+i*8,cy-r*0.95),(cx-f*r*0.2+i*10,cy-r*0.72)],14),
                     shade(hair,1.45)+(130,),3)
    elif hair_style=="curly":
        rr=random.Random(seed+7)
        for i in range(22):
            a=math.pi*(0.05+0.95*i/21)
            x=cx+math.cos(a)*r*0.82*f; y=cy-r*0.28-math.sin(a)*r*0.78
            blob(ctx,x,y,r*0.34,r*0.30,shade(hair,rr.uniform(0.85,1.25)),
                 seed=rr.randint(0,999),wob=0.3)
    elif hair_style=="long":
        ctx.poly(curve([(cx-f*r*0.95,cy-r*0.3),(cx-f*r*0.75,cy-r*1.05),(cx+r*0.3,cy-r*1.12),
                        (cx+f*r*0.78,cy-r*0.7),(cx+f*r*0.5,cy-r*0.78),
                        (cx-f*r*0.25,cy-r*0.7),(cx-f*r*0.55,cy+r*0.4),
                        (cx-f*r*0.85,cy+r*1.7),(cx-f*r*1.15,cy+r*0.6)],70),hair)
        for i in range(6):
            ctx.line(curve([(cx-f*r*(0.55+i*0.07),cy-r*0.8),
                            (cx-f*r*(0.7+i*0.07),cy+r*0.9)],20),
                     shade(hair,1.4)+(120,),3)
    elif hair_style=="short":
        ctx.poly(curve([(cx-f*r*0.9,cy-r*0.25),(cx-f*r*0.7,cy-r*1.0),(cx+f*r*0.35,cy-r*1.08),
                        (cx+f*r*0.82,cy-r*0.6),(cx+f*r*0.45,cy-r*0.78),
                        (cx-f*r*0.3,cy-r*0.72),(cx-f*r*0.62,cy-r*0.05)],60),hair)
    if hat=="cap":
        ctx.poly(curve([(cx-r*0.95,cy-r*0.52),(cx-r*0.6,cy-r*1.12),(cx+r*0.55,cy-r*1.14),
                        (cx+r*0.95,cy-r*0.52)],44),(52,72,104))
        ctx.poly([(cx+f*r*0.55,cy-r*0.58),(cx+f*r*1.65,cy-r*0.40),
                  (cx+f*r*1.6,cy-r*0.24),(cx+f*r*0.55,cy-r*0.34)],(42,58,88))  # lidah topi
        ctx.line(curve([(cx-r*0.8,cy-r*0.62),(cx,cy-r*0.78),(cx+r*0.8,cy-r*0.62)],24),
                 (120,150,190,170),4)
    elif hat=="beanie":
        ctx.poly(curve([(cx-r*0.98,cy-r*0.34),(cx-r*0.85,cy-r*1.05),(cx,cy-r*1.30),
                        (cx+r*0.85,cy-r*1.05),(cx+r*0.98,cy-r*0.34)],50),(176,74,60))
        ctx.rect((cx-r*1.0,cy-r*0.52,cx+r*1.0,cy-r*0.26),(150,58,48))
        for i in range(9):
            x=cx-r*0.9+i*r*0.225
            ctx.line([(x,cy-r*0.5),(x,cy-r*0.28)],(120,44,38,170),3.5)
        ctx.ell((cx-13,cy-r*1.48,cx+13,cy-r*1.22),(246,232,214))
    elif hat=="straw":
        ctx.ell((cx-r*1.55,cy-r*0.72,cx+r*1.55,cy-r*0.18),(232,196,128))
        ctx.poly(curve([(cx-r*0.85,cy-r*0.5),(cx-r*0.55,cy-r*1.15),(cx+r*0.55,cy-r*1.15),
                        (cx+r*0.85,cy-r*0.5)],40),(240,210,144))
        ctx.line(curve([(cx-r*0.85,cy-r*0.52),(cx,cy-r*0.36),(cx+r*0.85,cy-r*0.52)],24),
                 (188,92,72),9)

# pose: sendi dalam satuan H relatif (x dari poros, y dari tanah ke atas)
POSES = {
 "fishing": dict(lean=-0.10, hip=(0,0.52), sho=(-0.10,0.80),
   arm_n=[(-0.10,0.80),(-0.24,0.64),(-0.40,0.56)], arm_f=[(-0.06,0.79),(-0.16,0.62),(-0.30,0.52)],
   leg_n=[(0.02,0.52),(0.10,0.27),(0.13,0.02)], leg_f=[(-0.03,0.52),(-0.14,0.28),(-0.20,0.02)],
   grip_n=-38, grip_f=-38),
 "hauling": dict(lean=-0.15, hip=(0,0.50), sho=(-0.15,0.76),
   arm_n=[(-0.15,0.76),(0.10,0.70),(0.38,0.64)], arm_f=[(-0.18,0.75),(0.02,0.63),(0.26,0.57)],
   leg_n=[(0.02,0.50),(-0.10,0.26),(-0.24,0.02)], leg_f=[(-0.03,0.50),(0.10,0.24),(0.06,0.02)],
   grip_n=24, grip_f=24),
 "carrying": dict(lean=0.03, hip=(0,0.53), sho=(0.03,0.81),
   arm_n=[(0.03,0.81),(0.10,0.62),(0.16,0.47)], arm_f=[(-0.01,0.80),(-0.10,0.64),(-0.06,0.48)],
   leg_n=[(0.02,0.53),(0.09,0.27),(0.05,0.02)], leg_f=[(-0.03,0.53),(-0.09,0.28),(-0.14,0.02)],
   grip_n=88, grip_f=None),
 "pointing": dict(lean=0.05, hip=(0,0.50), sho=(0.05,0.78),
   arm_n=[(0.05,0.78),(0.24,0.80),(0.42,0.86)], arm_f=[(0.01,0.77),(-0.08,0.60),(-0.04,0.46)],
   leg_n=[(0.02,0.50),(0.08,0.25),(0.10,0.02)], leg_f=[(-0.03,0.50),(-0.08,0.26),(-0.12,0.02)],
   grip_n=None, grip_f=88),
 "keeper": dict(lean=0.10, hip=(0,0.50), sho=(0.10,0.74),
   arm_n=[(0.10,0.74),(0.20,0.56),(0.30,0.44)], arm_f=[(0.06,0.73),(-0.04,0.58),(0.0,0.44)],
   leg_n=[(0.02,0.50),(0.06,0.25),(0.08,0.02)], leg_f=[(-0.03,0.50),(-0.07,0.26),(-0.10,0.02)],
   grip_n=90, grip_f=None),
 "pushing": dict(lean=0.20, hip=(0,0.51), sho=(0.20,0.77),
   arm_n=[(0.20,0.77),(0.38,0.70),(0.54,0.66)], arm_f=[(0.16,0.76),(0.32,0.64),(0.46,0.58)],
   leg_n=[(0.02,0.51),(-0.12,0.27),(-0.26,0.02)], leg_f=[(-0.03,0.51),(0.12,0.25),(0.16,0.02)],
   grip_n=80, grip_f=80),
 "sweeping": dict(lean=0.24, hip=(0,0.52), sho=(0.24,0.74),
   arm_n=[(0.24,0.74),(0.36,0.56),(0.44,0.40)], arm_f=[(0.20,0.73),(0.26,0.54),(0.30,0.36)],
   leg_n=[(0.02,0.52),(0.07,0.26),(0.09,0.02)], leg_f=[(-0.03,0.52),(-0.09,0.27),(-0.13,0.02)],
   grip_n=55, grip_f=55),
 "mending": dict(lean=0.18, hip=(0,0.52), sho=(0.18,0.76),
   arm_n=[(0.18,0.76),(0.34,0.62),(0.46,0.52)], arm_f=[(0.14,0.75),(0.26,0.58),(0.34,0.46)],
   leg_n=[(0.02,0.52),(0.08,0.26),(0.10,0.02)], leg_f=[(-0.03,0.52),(-0.08,0.27),(-0.12,0.02)],
   grip_n=40, grip_f=40),
 "walking": dict(lean=0.06, hip=(0,0.52), sho=(0.06,0.80),
   arm_n=[(0.06,0.80),(0.14,0.63),(0.10,0.48)], arm_f=[(0.02,0.79),(-0.08,0.64),(-0.14,0.50)],
   leg_n=[(0.02,0.52),(0.16,0.28),(0.22,0.02)], leg_f=[(-0.03,0.52),(-0.12,0.30),(-0.20,0.06)],
   grip_n=None, grip_f=None),
}

def person(ctx,name,x,base,H=300,pose="walking",facing=1,seed=0,skin=(226,168,128),
           hair=(52,36,28),hair_style="short",hat=None,beard=None,top=(90,120,160),
           bottom=(80,84,96),build=1.0,belly=0.0,skirt=False,head_r=0.088,
           nose=1.0,chin=1.0,look=(0.5,0.1),old=False,zone="street",child=False,
           apron=None):
    """Manusia beranatomi per orang: proporsi/pose/siluet dari parameter,
    siku+pergelangan+jari menggenggam, berat badan di bayangan kontak."""
    P=POSES[pose]; f=facing
    def J(pt): return (x+f*pt[0]*H, base-pt[1]*H)
    hip,sho=J(P["hip"]),J(P["sho"])
    # bayangan: kontak pekat di kaki + jatuh panjang ke kiri (fajar rendah)
    contact_shadow(ctx,x,base+6,H*0.20,11)
    cast_shadow(ctx,[(x-H*0.13,base-H*0.86),(x+H*0.13,base-H*0.86),
                     (x+H*0.16,base),(x-H*0.16,base)],dx=-H*0.52,dy=H*0.05,alpha=66)
    arm_w=H*0.066*build; leg_w=H*0.076*build
    # kaki jauh (lebih gelap)
    lf=[J(p) for p in P["leg_f"]]
    if not skirt:
        _limb(ctx,lf[0],lf[1],leg_w,leg_w*0.78,shade(bottom,0.78))
        _limb(ctx,lf[1],lf[2],leg_w*0.78,leg_w*0.52,shade(bottom,0.74))
    # lengan jauh
    af=[J(p) for p in P["arm_f"]]
    _limb(ctx,af[0],af[1],arm_w,arm_w*0.8,shade(top,0.76))
    _limb(ctx,af[1],af[2],arm_w*0.8,arm_w*0.62,shade(skin,0.88))
    # torso: bahu-pinggang-pinggul bervolume, perut opsional, lipatan kain
    sw=H*0.115*build; hw=H*0.098*build
    waist=(hip[0]+(sho[0]-hip[0])*0.42, hip[1]+(sho[1]-hip[1])*0.42)
    torso=[(sho[0]-f*sw,sho[1]+H*0.02),(sho[0]+f*sw*0.92,sho[1]-H*0.015),
           (waist[0]+f*(hw*0.92+belly*H),waist[1]),
           (hip[0]+f*hw,hip[1]+H*0.03),(hip[0]-f*hw,hip[1]+H*0.03),
           (waist[0]-f*hw*0.95,waist[1])]
    ctx.poly(curve(torso,60),top)
    brush(ctx,(x-H*0.16,sho[1]-H*0.04,x+H*0.16,hip[1]+H*0.05),top,seed=seed,n=220,alpha=38)
    ctx.line(curve([(sho[0]+f*sw*0.92,sho[1]),(waist[0]+f*(hw*0.92+belly*H),waist[1]),(hip[0]+f*hw,hip[1]+H*0.03)],24),(255,214,160,175),5)
    im,d=ctx.layer()   # teduh kiri / terang kanan torso
    d.polygon(ctx.P([(sho[0]-f*sw,sho[1]),(sho[0]-f*sw*0.25,sho[1]),
                     (hip[0]-f*hw*0.3,hip[1]+H*0.03),(hip[0]-f*hw,hip[1]+H*0.03)]),
              fill=(40,42,78,72))
    d.polygon(ctx.P([(sho[0]+f*sw*0.45,sho[1]),(sho[0]+f*sw*0.92,sho[1]),
                     (hip[0]+f*hw,hip[1]+H*0.03),(hip[0]+f*hw*0.5,hip[1]+H*0.03)]),
              fill=(255,198,132,54))
    ctx.composite(im,blur=5)
    for i in range(4):  # lipatan kain mengikuti gerak
        t=0.2+i*0.2
        ctx.line(curve([(sho[0]+f*sw*(t-0.5),sho[1]+H*0.05),
                        (waist[0]+f*hw*(t-0.55),waist[1]),
                        (hip[0]+f*hw*(t-0.5),hip[1]+H*0.02)],20),
                 shade(top,0.74)+(140,),3.5)
    ctx.line([(hip[0]-f*hw,hip[1]+H*0.015),(hip[0]+f*hw,hip[1]+H*0.015)],
             shade(bottom,0.7),H*0.028)                       # ikat pinggang
    if apron:
        ctx.poly(curve([(sho[0]+f*sw*0.55,sho[1]+H*0.06),(waist[0]+f*hw*0.95,waist[1]),
                        (hip[0]+f*hw*1.05,hip[1]+H*0.20),(hip[0]-f*hw*0.4,hip[1]+H*0.20),
                        (waist[0]-f*hw*0.5,waist[1])],44),apron)
    if skirt:
        hem_y=base-H*0.16
        pts=[(hip[0]-f*hw*1.05,hip[1]),(hip[0]+f*hw*1.05,hip[1]),
             (hip[0]+f*hw*1.85,hem_y),(hip[0]+f*hw*0.7,hem_y+H*0.035),
             (hip[0]-f*hw*0.5,hem_y-H*0.01),(hip[0]-f*hw*1.8,hem_y+H*0.03)]
        ctx.poly(curve(pts,60),bottom)
        brush(ctx,(hip[0]-hw*2,hip[1],hip[0]+hw*2,hem_y+14),bottom,seed=seed+3,n=100,alpha=26)
        for i in range(6):
            t=i/5
            ctx.line(curve([(hip[0]+f*hw*(t*2-1),hip[1]+6),
                            (hip[0]+f*hw*(t*3.4-1.7),hem_y)],20),
                     shade(bottom,0.72 if i%2 else 1.16)+(150,),4)
        ln=[J(p) for p in P["leg_n"]]
        _limb(ctx,(ln[1][0],hem_y+6),ln[2],leg_w*0.62,leg_w*0.48,skin)  # betis
        _limb(ctx,(lf[1][0],hem_y+10),lf[2],leg_w*0.58,leg_w*0.46,shade(skin,0.9))
    else:
        ln=[J(p) for p in P["leg_n"]]
        _limb(ctx,ln[0],ln[1],leg_w,leg_w*0.78,bottom)
        _limb(ctx,ln[1],ln[2],leg_w*0.78,leg_w*0.52,shade(bottom,0.94))
        ctx.line([ln[0],ln[1],ln[2]],shade(bottom,1.22)+(130,),3)   # lipatan celana
    # sepatu: sol, tumit, ujung — berat badan terbaca
    for foot,fc in ((P["leg_f"],0.8),(P["leg_n"],1.0)):
        fx,fy=J(foot[2]); fy=base-2 if foot[2][1]<0.04 else fy
        shoe=[(fx-f*H*0.045,fy-H*0.038),(fx+f*H*0.02,fy-H*0.045),
              (fx+f*H*0.085,fy-H*0.018),(fx+f*H*0.09,fy),
              (fx-f*H*0.05,fy)]
        ctx.poly(curve(shoe,36),shade((92,64,48),fc))
        ctx.line([(fx-f*H*0.05,fy-2),(fx+f*H*0.09,fy-2)],shade((52,40,34),fc),5)
        ctx.line(curve([(fx, fy-H*0.042),(fx+f*H*0.06,fy-H*0.026)],12),
                 (210,180,150,170),3.5)
    # lengan dekat: bahu-siku-pergelangan
    an=[J(p) for p in P["arm_n"]]
    _limb(ctx,an[0],an[1],arm_w*1.06,arm_w*0.84,top)                 # lengan atas baju
    ctx.ell((an[1][0]-arm_w*0.5,an[1][1]-arm_w*0.5,an[1][0]+arm_w*0.5,an[1][1]+arm_w*0.5),
            shade(top,0.9))                                          # siku
    _limb(ctx,an[1],an[2],arm_w*0.8,arm_w*0.6,skin)                  # lengan bawah kulit
    # kepala + leher
    hr=H*head_r
    neck=(sho[0]+f*H*0.012,sho[1]-H*0.022)
    _limb(ctx,sho,neck,H*0.075*build,H*0.062*build,shade(skin,0.92))
    head_c=(neck[0]+f*hr*0.18,neck[1]-hr*0.92)
    _head(ctx,head_c[0],head_c[1],hr,f,skin,hair,hair_style,beard,hat,
          nose,chin,look,seed,old)
    # tangan (sesudah benda dipegang digambar builder? builder gambar benda
    # dulu lalu panggil grip_hands — di sini tangan dekat/jauh langsung)
    joints=dict(wrist_n=an[2],wrist_f=af[2],elbow_n=an[1],elbow_f=af[1],
                shoulder=sho,hip=hip,head=head_c)
    rec=ctx.rec(name,"human",(x-H*0.30,base-H*1.02,x+H*0.62,base+10),
                support_y=base,zone=zone,
                meta={"h":H,"child":child,"pose":pose})
    return joints,rec

def grip_hands(ctx,joints,pose,skin,scale=1.0):
    """Jari menggenggam digambar DI ATAS benda yang dipegang."""
    P=POSES[pose]
    if P["grip_f"] is not None:
        _hand_grip(ctx,joints["wrist_f"],P["grip_f"],shade(skin,0.9),scale*0.92)
    else:
        _hand_open(ctx,joints["wrist_f"],shade(skin,0.92),scale*0.92)
    if P["grip_n"] is not None:
        _hand_grip(ctx,joints["wrist_n"],P["grip_n"],skin,scale)
    else:
        _hand_open(ctx,joints["wrist_n"],skin,scale)

def fishing_rod(ctx,hand,tip,water_y,seed=0):
    ctx.line(curve([hand,((hand[0]+tip[0])/2,(hand[1]+tip[1])/2-14),tip],36),
             (110,82,56),7)
    ctx.line(curve([hand,((hand[0]+tip[0])/2,(hand[1]+tip[1])/2-14),tip],36),
             (190,152,104,170),2.5)
    for t in (0.3,0.55,0.8):
        x=hand[0]+(tip[0]-hand[0])*t; y=hand[1]+(tip[1]-hand[1])*t-10*math.sin(math.pi*t)
        ctx.ell((x-5,y-5,x+5,y+5),(70,70,84))
    # gulungan + senar ke air + pelampung + riak
    ctx.ell((hand[0]-16,hand[1]+8,hand[0]+16,hand[1]+40),(74,84,104))
    ctx.ell((hand[0]-8,hand[1]+16,hand[0]+8,hand[1]+32),(196,204,220))
    lx=tip[0]+26
    ctx.line(curve([tip,(lx-8,(tip[1]+water_y)/2),(lx,water_y)],30),
             (240,244,248,220),2.5)
    ctx.ell((lx-9,water_y-12,lx+9,water_y+6),(232,64,52))
    ctx.ell((lx-9,water_y-12,lx+9,water_y-3),(248,244,236))
    for i in range(3):
        ctx.ell((lx-26-i*20,water_y+2+i*7,lx+26+i*20,water_y+14+i*7),None,
                outline=(226,242,250,190-i*50),width=3.5)
    return ctx.rec("rod","activity",(tip[0]-10,tip[1]-10,hand[0]+20,water_y+30),
                   zone="water",meta={"type":"fishing","rod_tip":tip,
                                      "line_end":(lx,water_y)})

def rope(ctx,p0,p1,sag=18):
    mid=((p0[0]+p1[0])/2,(p0[1]+p1[1])/2+sag)
    ctx.line(curve([p0,mid,p1],36),(196,168,120),8)
    ctx.line(curve([p0,mid,p1],36),(232,206,160,170),3)
    return ctx.rec("rope","activity",(min(p0[0],p1[0])-8,min(p0[1],p1[1])-8,
                   max(p0[0],p1[0])+8,max(p0[1],p1[1])+sag+8),
                   zone="dock",meta={"type":"hauling","target_kind":"crate"})

def basket(ctx,hand,w=110,seed=0,contents="bread"):
    r=random.Random(seed); top=hand[1]+16; h=w*0.72
    ctx.line(curve([(hand[0]-w*0.42,top),(hand[0],hand[1]-6),(hand[0]+w*0.42,top)],30),
             (150,110,70),8)
    ctx.poly(curve([(hand[0]-w/2,top),(hand[0]+w/2,top),(hand[0]+w*0.36,top+h),
                    (hand[0]-w*0.36,top+h)],40),(186,142,88))
    for i in range(5):
        y=top+8+i*h/5
        ctx.line(curve([(hand[0]-w/2+6,y),(hand[0],y+8),(hand[0]+w/2-6,y)],24),
                 (140,102,60,170),4)
    for i in range(7):
        x=hand[0]-w/2+10+i*(w-20)/6
        ctx.line([(x,top+4),(x+(hand[0]-x)*0.18,top+h-4)],(156,116,70,150),4)
    if contents=="bread":
        for i in range(4):
            x=hand[0]-w*0.32+i*w*0.22; y=top-8-(i%2)*12
            ctx.ell((x-30,y-20,x+30,y+16),shade((226,172,104),r.uniform(0.9,1.1)))
            for k in range(3):
                ctx.line([(x-16+k*15,y-14),(x-8+k*15,y-4)],(188,130,72),4)
    else:
        for i in range(6):
            x=hand[0]-w*0.36+i*w*0.15; y=top-10-(i%2)*14
            ctx.ell((x-17,y-16,x+17,y+16),(232,96,72) if i%2 else (246,178,72))
    ctx.line([(hand[0]-w/2,top),(hand[0]+w/2,top)],(214,170,112),9)
    return ctx.rec("basket","prop",(hand[0]-w/2,top-44,hand[0]+w/2,top+h),
                   zone="street")

def bucket(ctx,hand,w=76,seed=0):
    top=hand[1]+14; h=w*0.95
    ctx.line(curve([(hand[0]-w/2,top),(hand[0],hand[1]-4),(hand[0]+w/2,top)],26),
             (110,118,134),6)
    ctx.poly([(hand[0]-w/2,top),(hand[0]+w/2,top),(hand[0]+w*0.38,top+h),
              (hand[0]-w*0.38,top+h)],(140,154,172))
    brush(ctx,(hand[0]-w/2,top,hand[0]+w/2,top+h),(140,154,172),seed=seed,n=70,alpha=30)
    ctx.ell((hand[0]-w/2,top-9,hand[0]+w/2,top+9),(96,150,186))   # air di ember
    ctx.line([(hand[0]-w*0.3,top-2),(hand[0]+w*0.24,top-3)],(220,240,250,200),4)
    for t in (0.3,0.62):
        y=top+h*t; ww=w*(0.5-0.12*t)
        ctx.line([(hand[0]-ww,y),(hand[0]+ww,y)],(104,118,138,180),5)
    return ctx.rec("bucket","prop",(hand[0]-w/2,top-12,hand[0]+w/2,top+h),zone="street")

def lantern(ctx,hand,lit=True,seed=0):
    cx,cy=hand[0],hand[1]+58
    if lit:
        glow(ctx,cx,cy,104,alpha=165)
        light_pool(ctx,cx,cy+96,170,36,alpha=125)
    ctx.line(curve([(hand[0],hand[1]),(cx-26,cy-46),(cx,cy-40)],20),(66,70,88),6)
    ctx.poly([(cx-34,cy-40),(cx+34,cy-40),(cx,cy-72)],(52,60,80))
    ctx.poly([(cx-30,cy-40),(cx+30,cy-40),(cx+24,cy+40),(cx-24,cy+40)],
             (255,214,130) if lit else (90,104,132))
    if lit:
        brush(ctx,(cx-28,cy-38,cx+28,cy+38),(255,214,130),seed=seed,n=44,alpha=44)
        ctx.ell((cx-13,cy-20,cx+13,cy+22),(255,246,206))
    for sx in (-30,-10,10,30):
        ctx.line([(cx+sx,cy-40),(cx+sx*0.8,cy+40)],(52,60,80),5)
    ctx.rect((cx-32,cy+38,cx+32,cy+50),(52,60,80))
    return ctx.rec("lantern","lamp",(cx-36,cy-74,cx+36,cy+52),zone="dock",
                   meta={"light_x":cx,"light_y":cy})

def broom(ctx,hand,ground_y):
    tip=(hand[0]+118,ground_y)
    ctx.line([hand,tip],(150,112,72),9)
    for i in range(9):
        a=(i-4)*0.16
        ctx.line(curve([tip,(tip[0]+math.sin(a)*66,tip[1]-52),
                        (tip[0]+math.sin(a)*92,tip[1]-6)],16),
                 shade((214,182,110),0.85+0.04*i),6)
    ctx.line([(tip[0]-16,tip[1]-58),(tip[0]+22,tip[1]-66)],(150,96,64),10)
    return ctx.rec("broom","prop",(hand[0],hand[1],tip[0]+96,ground_y),zone="street")

# ================= HEWAN =================
def cat(ctx,name,cx,base,h=170,facing=-1,seed=0,color=(74,66,84)):
    """Kucing duduk beranatomi: haunch, kaki depan sejajar + jari, ekor
    melilit, telinga dalam, moncong, kumis, bulu berlapis."""
    r=random.Random(seed); f=facing; w=h*0.62
    contact_shadow(ctx,cx,base+5,w*0.72,10)
    cast_shadow(ctx,[(cx-w/2,base-h),(cx+w/2,base-h),(cx+w/2,base),(cx-w/2,base)],
                dx=-h*0.4,dy=10,alpha=66)
    # ekor melilit di tanah mengelilingi kaki, ujung berbelang
    tail=curve([(cx-f*w*0.42,base-h*0.16),(cx-f*w*0.72,base-h*0.05),
                (cx-f*w*0.30,base+2),(cx+f*w*0.34,base+4),(cx+f*w*0.58,base-h*0.06)],50)
    ctx.line(tail,shade(color,0.9),h*0.11)
    ctx.line(tail[-9:],(238,232,224),h*0.10)
    for i in range(4):
        p=tail[6+i*8]; ctx.line([(p[0],p[1]-h*0.05),(p[0],p[1]+h*0.05)],
                                 shade(color,0.62),4)
    # haunch belakang besar + badan tegak menyempit ke bahu
    body=curve([(cx-f*w*0.52,base-4),(cx-f*w*0.56,base-h*0.42),
                (cx-f*w*0.30,base-h*0.74),(cx+f*w*0.10,base-h*0.82),
                (cx+f*w*0.38,base-h*0.70),(cx+f*w*0.44,base-h*0.34),
                (cx+f*w*0.52,base-4)],70)
    ctx.poly(body,color)
    brush(ctx,(cx-w/2,base-h*0.85,cx+w/2,base),color,seed=seed,n=110,alpha=28)
    # dada putih + perut terang
    ctx.poly(curve([(cx+f*w*0.08,base-h*0.80),(cx+f*w*0.40,base-h*0.66),
                    (cx+f*w*0.42,base-h*0.28),(cx+f*w*0.10,base-h*0.10),
                    (cx-f*w*0.02,base-h*0.44)],50),(240,234,226))
    # belang punggung mengikuti lengkung badan
    for i in range(5):
        t=i/4; x=cx-f*w*(0.44-t*0.5); y=base-h*(0.36+t*0.4)
        ctx.line(curve([(x,y),(x+f*w*0.20,y+h*0.05),(x+f*w*0.30,y+h*0.13)],16),
                 shade(color,0.6)+(170,),5)
    # kaki depan sejajar tegak + telapak + jari
    for i,dx in enumerate((0.16,0.34)):
        lx=cx+f*w*dx
        _limb(ctx,(lx,base-h*0.42),(lx,base-h*0.07),h*0.13,h*0.11,
              shade(color,1.02-0.1*i))
        ctx.ell((lx-h*0.085,base-h*0.085,lx+h*0.10,base+2),(240,234,226))
        for k in range(3):
            ctx.line([(lx-h*0.04+k*h*0.045,base-h*0.055),
                      (lx-h*0.04+k*h*0.045,base-h*0.012)],(150,138,140),2.5)
    # kaki belakang menekuk: paha + telapak memanjang
    ctx.poly(curve([(cx-f*w*0.50,base-h*0.40),(cx-f*w*0.16,base-h*0.30),
                    (cx-f*w*0.10,base-h*0.06),(cx-f*w*0.44,base-2)],44),
             shade(color,0.86))
    ctx.ell((cx-f*w*0.46,base-h*0.075,cx-f*w*0.02,base+2),shade(color,0.94))
    for k in range(3):
        ctx.line([(cx-f*w*0.36+k*w*0.09,base-h*0.05),
                  (cx-f*w*0.36+k*w*0.09,base-h*0.01)],(60,54,66),2.5)
    # kepala: tengkorak, pipi, moncong, telinga segitiga berlapis dalam
    hx,hy,hr=cx+f*w*0.10,base-h*0.90,h*0.205
    for sgn in (-1,1):
        ex=hx+sgn*hr*0.62
        ctx.poly(curve([(ex-hr*0.42,hy-hr*0.62),(ex+sgn*hr*0.10,hy-hr*1.55),
                        (ex+hr*0.52,hy-hr*0.58)],30),color)
        ctx.poly(curve([(ex-hr*0.20,hy-hr*0.66),(ex+sgn*hr*0.08,hy-hr*1.22),
                        (ex+hr*0.30,hy-hr*0.62)],24),(232,160,168))
    ctx.poly(curve([(hx-hr,hy-hr*0.4),(hx-hr*0.7,hy-hr*1.0),(hx+hr*0.55,hy-hr*1.05),
                    (hx+hr*1.02,hy-hr*0.35),(hx+hr*0.92,hy+hr*0.45),
                    (hx+hr*0.4,hy+hr*0.92),(hx-hr*0.45,hy+hr*0.9),
                    (hx-hr*0.98,hy+hr*0.35)],70),shade(color,1.06))
    brush(ctx,(hx-hr,hy-hr,hx+hr,hy+hr),color,seed=seed+2,n=50,alpha=24)
    # moncong putih + hidung + mulut
    ctx.ell((hx+f*hr*0.18,hy+hr*0.28,hx+f*hr*1.0,hy+hr*0.92),(244,238,230))
    ctx.poly([(hx+f*hr*0.52,hy+hr*0.36),(hx+f*hr*0.80,hy+hr*0.36),
              (hx+f*hr*0.66,hy+hr*0.56)],(216,116,128))
    ctx.line(curve([(hx+f*hr*0.66,hy+hr*0.56),(hx+f*hr*0.66,hy+hr*0.68),
                    (hx+f*hr*0.48,hy+hr*0.78)],16),(120,84,92),3)
    ctx.line(curve([(hx+f*hr*0.66,hy+hr*0.68),(hx+f*hr*0.84,hy+hr*0.76)],12),
             (120,84,92),3)
    # mata almond hijau + pupil celah + kilau, alis belang dahi
    for sgn,ex in ((0,hx+f*hr*0.48),(1,hx-f*hr*0.30)):
        ctx.poly(curve([(ex-hr*0.26,hy-hr*0.05),(ex,hy-hr*0.30),(ex+hr*0.26,hy-hr*0.05),
                        (ex,hy+hr*0.14)],30),(126,196,120))
        ctx.ell((ex-3.5,hy-hr*0.24,ex+3.5,hy+hr*0.08),(24,28,26))
        ctx.ell((ex-hr*0.10,hy-hr*0.22,ex-hr*0.02,hy-hr*0.12),(255,255,255))
        ctx.line(curve([(ex-hr*0.28,hy-hr*0.08),(ex,hy-hr*0.34),(ex+hr*0.28,hy-hr*0.08)],18),
                 shade(color,0.55),3.5)
    for i in range(3):
        x=hx+(i-1)*hr*0.34
        ctx.line(curve([(x,hy-hr*0.98),(x+f*4,hy-hr*0.62)],12),shade(color,0.6),4.5)
    # kumis melengkung dari moncong
    for i in range(4):
        y0=hy+hr*(0.42+i*0.13)
        ctx.line(curve([(hx+f*hr*0.72,y0),(hx+f*hr*1.45,y0-hr*0.16+i*hr*0.14),
                        (hx+f*hr*2.0,y0-hr*0.24+i*hr*0.20)],24),
                 (246,242,236,220),2.8)
    # bulu tepi: sapuan pendek mengikuti siluet
    rr=random.Random(seed+4)
    for _ in range(40):
        a=rr.uniform(math.pi*0.6,math.pi*1.55)
        x=cx+math.cos(a)*w*0.5; y=base-h*0.42+math.sin(a)*h*0.4
        ctx.line([(x,y),(x+math.cos(a)*13,y+math.sin(a)*13)],
                 shade(color,rr.uniform(0.8,1.25))+(170,),3)
    return ctx.rec(name,"cat",(cx-w*0.78,base-h*1.24,cx+w*0.85,base+8),
                   support_y=base,zone="dock",meta={"h":h})

def gull(ctx,name,cx,base,h=150,facing=-1,seed=0):
    """Camar beranatomi: badan tetes, sayap berlapis bulu, leher S, paruh,
    kaki berselaput mencengkeram tiang."""
    r=random.Random(seed); f=facing; L=h*1.55
    cast_shadow(ctx,[(cx-L/2,base-h),(cx+L/2,base-h),(cx+L/2,base),(cx-L/2,base)],
                dx=-h*0.5,dy=14,alpha=54)
    # ekor kipas berbulu
    for i in range(5):
        a=(i-2)*0.16
        ctx.poly(curve([(cx-f*L*0.30,base-h*0.52),
                        (cx-f*L*0.58,base-h*0.52+math.sin(a)*h*0.3),
                        (cx-f*L*0.62,base-h*0.40+math.sin(a)*h*0.34),
                        (cx-f*L*0.32,base-h*0.38)],30),
                 shade((226,232,240),0.92+0.03*i))
    # badan tetes: dada membusung, punggung melengkung
    body=curve([(cx-f*L*0.42,base-h*0.44),(cx-f*L*0.28,base-h*0.80),
                (cx+f*L*0.05,base-h*0.92),(cx+f*L*0.34,base-h*0.78),
                (cx+f*L*0.46,base-h*0.48),(cx+f*L*0.30,base-h*0.20),
                (cx-f*L*0.08,base-h*0.12),(cx-f*L*0.36,base-h*0.24)],80)
    ctx.poly(body,(248,248,246))
    brush(ctx,(cx-L/2,base-h,cx+L/2,base),(248,248,246),seed=seed,n=90,alpha=20)
    # teduh perut + terang punggung fajar
    ctx.poly(curve([(cx-f*L*0.36,base-h*0.24),(cx-f*L*0.08,base-h*0.12),
                    (cx+f*L*0.30,base-h*0.20),(cx+f*L*0.40,base-h*0.34),
                    (cx,base-h*0.30)],50),(206,218,232,190))
    ctx.line(curve([(cx-f*L*0.28,base-h*0.80),(cx+f*L*0.05,base-h*0.92),
                    (cx+f*L*0.34,base-h*0.78)],30),(255,226,190,220),7)
    # sayap terlipat: bidang abu + baris bulu primer berujung hitam
    wing=curve([(cx-f*L*0.34,base-h*0.72),(cx-f*L*0.05,base-h*0.88),
                (cx+f*L*0.28,base-h*0.72),(cx+f*L*0.30,base-h*0.48),
                (cx-f*L*0.10,base-h*0.34),(cx-f*L*0.36,base-h*0.46)],60)
    ctx.poly(wing,(188,200,216))
    brush(ctx,(cx-L*0.4,base-h*0.9,cx+L*0.32,base-h*0.3),(188,200,216),
          seed=seed+2,n=80,alpha=26)
    for row in range(3):
        for i in range(6-row):
            x=cx-f*L*0.30+i*L*0.105+row*L*0.05; y=base-h*(0.46+row*0.13)
            ctx.line(curve([(x,y),(x+L*0.055,y+h*0.075),(x+L*0.11,y)],18),
                     (140,156,178,190),3.5)
    for i in range(4):  # bulu primer hitam di ujung sayap/ekor
        ctx.poly(curve([(cx-f*L*(0.30+i*0.045),base-h*(0.50-i*0.035)),
                        (cx-f*L*0.60,base-h*(0.44-i*0.05)),
                        (cx-f*L*0.58,base-h*(0.36-i*0.05)),
                        (cx-f*L*0.30,base-h*0.40)],30),(52,58,76))
    # leher S + kepala + paruh berkait + mata berlingkar
    hx,hy=cx+f*L*0.44,base-h*0.98
    ctx.poly(curve([(cx+f*L*0.22,base-h*0.80),(cx+f*L*0.36,base-h*1.02),
                    (hx+f*h*0.10,hy-h*0.06),(hx+f*h*0.16,hy+h*0.20),
                    (cx+f*L*0.42,base-h*0.52),(cx+f*L*0.26,base-h*0.60)],50),
             (250,250,248))
    ctx.poly(curve([(hx-h*0.20,hy-h*0.10),(hx-h*0.08,hy-h*0.30),(hx+h*0.20,hy-h*0.30),
                    (hx+h*0.30,hy-h*0.06),(hx+h*0.22,hy+h*0.18),(hx-h*0.08,hy+h*0.24),
                    (hx-h*0.22,hy+h*0.08)],50),(252,252,250))
    # paruh kuning panjang, ujung kait + bintik merah
    ctx.poly(curve([(hx+f*h*0.24,hy-h*0.12),(hx+f*h*0.78,hy+h*0.02),
                    (hx+f*h*0.84,hy+h*0.10),(hx+f*h*0.30,hy+h*0.14)],36),
             (244,178,64))
    ctx.poly([(hx+f*h*0.72,hy+h*0.02),(hx+f*h*0.86,hy+h*0.10),
              (hx+f*h*0.74,hy+h*0.18)],(226,140,52))
    ctx.ell((hx+f*h*0.62-6,hy+h*0.06,hx+f*h*0.62+6,hy+h*0.06+12),(216,64,54))
    ctx.line([(hx+f*h*0.26,hy+h*0.02),(hx+f*h*0.76,hy+h*0.09)],(190,120,44),3)
    ex,ey=hx+f*h*0.10,hy-h*0.08
    ctx.ell((ex-11,ey-11,ex+11,ey+11),(244,196,84))
    ctx.ell((ex-6,ey-6,ex+6,ey+6),(30,28,32))
    ctx.ell((ex-2,ey-5,ex+3,ey), (255,255,255))
    ctx.line(curve([(ex-13,ey-9),(ex+2,ey-15),(ex+14,ey-7)],16),(170,182,200),3.5)
    # kaki oranye: betis, jari mencengkeram + selaput
    for i,dx in enumerate((-0.06,0.10)):
        lx=cx+f*L*dx
        _limb(ctx,(lx,base-h*0.18),(lx+f*4,base-6),h*0.075,h*0.06,(240,150,72))
        for k in range(3):
            a=f*(-0.7+k*0.55)
            ctx.line(curve([(lx,base-6),(lx+math.sin(a)*h*0.16,base-2),
                            (lx+math.sin(a)*h*0.24,base+3)],16),(240,150,72),6)
            ctx.ell((lx+math.sin(a)*h*0.24-5,base-2,lx+math.sin(a)*h*0.24+5,base+8),
                    (226,132,60))
    return ctx.rec(name,"gull",(cx-L*0.66,base-h*1.34,cx+L*0.86,base+10),
                   support_y=base,zone="water",meta={"h":h})

def gull_flock(ctx,pts,seed=0,scale=1.0):
    """Kawanan camar terbang background (keramaian langit)."""
    r=random.Random(seed)
    for (x,y,s) in pts:
        s*=scale; flap=r.uniform(-0.5,0.5)
        for sgn in (-1,1):
            ctx.poly(curve([(x,y),(x+sgn*s*0.55,y-s*(0.34+flap*0.3)),
                            (x+sgn*s*1.05,y-s*(0.10+flap*0.42)),
                            (x+sgn*s*0.5,y+s*0.10)],30),(246,246,244))
            ctx.poly(curve([(x+sgn*s*0.78,y-s*(0.22+flap*0.36)),
                            (x+sgn*s*1.05,y-s*(0.10+flap*0.42)),
                            (x+sgn*s*0.82,y+s*0.02)],20),(70,76,94))
        ctx.ell((x-s*0.30,y-s*0.13,x+s*0.34,y+s*0.15),(250,250,248))
        ctx.poly([(x+s*0.30,y-s*0.05),(x+s*0.58,y+s*0.03),(x+s*0.30,y+s*0.09)],
                 (244,178,64))
    return ctx.rec("flock","birds",(min(p[0] for p in pts)-80,min(p[1] for p in pts)-60,
                   max(p[0] for p in pts)+80,max(p[1] for p in pts)+40),zone="sky")

def mooring_post(ctx,name,cx,top,water_y,seed=0):
    cast_shadow(ctx,[(cx-24,top),(cx+24,top),(cx+24,water_y),(cx-24,water_y)],
                dx=-90,dy=16,alpha=54)
    ctx.poly([(cx-26,top+16),(cx+26,top+16),(cx+20,water_y+70),(cx-20,water_y+70)],
             (104,78,56))
    brush(ctx,(cx-26,top,cx+26,water_y+70),(104,78,56),seed=seed,n=90,alpha=30)
    ctx.line([(cx+12,top+20),(cx+9,water_y+60)],(190,152,106,170),6)
    ctx.ell((cx-30,top-8,cx+30,top+18),(150,114,78))
    ctx.ell((cx-30,top-8,cx+30,top+18),None,outline=(96,70,48),width=4)
    for i in range(3):  # lilitan tali + lumut garis air
        ctx.line(curve([(cx-27,top+44+i*15),(cx,top+54+i*15),(cx+27,top+44+i*15)],22),
                 (196,168,120),7)
    blob(ctx,cx,water_y+34,34,20,(72,116,92,150),seed=seed+2,wob=0.35)
    for i in range(3):
        ctx.ell((cx-58-i*24,water_y+56+i*12,cx+58+i*24,water_y+76+i*12),None,
                outline=(226,242,250,180-i*46),width=4)
    return ctx.rec(name,"post",(cx-34,top-10,cx+34,water_y+90),
                   support_y=top,zone="water")

# ================= UI: HEADER/FOOTER ala O, scene dominan =================
INK=(16,42,56); PAPER=(250,242,226); GOLD=(232,196,120)
def _panel(ctx,box,fill,outline=(70,110,128),rad=14,width=3):
    ctx.d.rounded_rectangle([v*SS for v in box],radius=rad*SS,fill=fill,
                            outline=outline,width=int(width*SS))
def header(ctx,W,title,subtitle,rule,rule_sub,level,time_s,lives,plan,forecast,
           compact=False):
    """Header informatif ala O: judul+world rule+level/time/lives+PLAN/
    FORECAST. Primer besar, sekunder kecil; tinggi dibatasi builder."""
    ctx.rect((0,0,W,ctx.H),INK)
    th = 118 if not compact else 96
    ctx.text((26,44),title,44 if not compact else 34,(246,226,188),bold=True,anchor="lm")
    ctx.text((28,84),subtitle,21 if not compact else 17,(196,216,226),anchor="lm")
    # world rule tengah
    rw=W*0.34; rx=W*0.40
    _panel(ctx,(rx,14,rx+rw,104),(250,238,214),outline=(150,70,54),rad=12)
    ctx.rect((rx,14,rx+rw,44),(150,58,48))
    ctx.text((rx+rw/2,29),"WORLD RULE",19,(255,240,220),bold=True)
    ctx.text((rx+rw/2,64),rule,25 if not compact else 20,(52,44,40),bold=True)
    ctx.text((rx+rw/2,90),rule_sub,19,(110,92,80))
    # level/time/lives kanan
    bw=(W-rx-rw-52)/3
    for i,(lab,val) in enumerate((("LEVEL",level),("TIME",time_s),("LIVES",""))):
        x=rx+rw+18+i*(bw+10)
        _panel(ctx,(x,14,x+bw,104),(22,58,78),outline=(84,128,150),rad=12)
        ctx.text((x+bw/2,32),lab,17,(160,196,214),bold=True)
        if lab=="LIVES":
            for k in range(lives):
                hx=x+bw/2+(k-(lives-1)/2)*40; hy=70
                ctx.poly(curve([(hx,hy+16),(hx-17,hy-2),(hx-15,hy-16),(hx,hy-6),
                                (hx+15,hy-16),(hx+17,hy-2)],36),(232,84,96))
        else:
            ctx.text((x+bw/2,72),val,36,(250,244,228),bold=True)
    # baris PLAN / FORECAST (sekunder, ramping)
    y0=th
    ctx.rect((0,y0,W,y0+44),(20,52,70))
    _panel(ctx,(16,y0+7,104,y0+37),(240,178,92),outline=None,rad=8)
    ctx.text((60,y0+22),"PLAN",20,(52,40,26),bold=True)
    ctx.text((118,y0+22),plan,22,(240,244,240),anchor="lm")
    ctx.line([(W*0.46,y0+8),(W*0.46,y0+36)],(90,130,150),2.5)
    ctx.text((W*0.475,y0+22),"FORECAST",19,(240,196,120),bold=True,anchor="lm")
    ctx.text((W*0.475+128,y0+22),forecast,21,(214,230,238),anchor="lm")
    return y0+44

def footer(ctx,W,y,found=2,total=7,score=840,tide="1/3",depth_n=12,depth_cur=4,
           compact=False):
    """Footer ala O: SAFE/BOLD/FOUND/HINT primer + depth chips deferred."""
    ctx.rect((0,y,W,ctx.H),INK)
    fh=ctx.H-y
    cards=[("SAFE · HINT","−30 pts","Reveal 1 zone · no tide rise",(214,236,206),(64,120,76)),
           ("BOLD CALL","+120 pts","Name all 7 · a miss = +1 tide",(250,226,206),(178,84,54))]
    cw=W*0.265
    for i,(t,pts,sub,fill,acc) in enumerate(cards):
        x=16+i*(cw+14)
        _panel(ctx,(x,y+12,x+cw,y+fh-52),fill,outline=acc,rad=12)
        ctx.text((x+18,y+38),t,24,acc,bold=True,anchor="lm")
        ctx.text((x+cw-16,y+38),pts,22,acc,bold=True,anchor="rm")
        ctx.text((x+18,y+74),sub,21,(66,74,70),anchor="lm")
    fx=16+2*(cw+14)+8
    ctx.text((fx,y+30),"FOUND",18,(160,196,214),bold=True,anchor="lm")
    ctx.text((fx,y+72),f"{found} / {total}",44,(250,244,228),bold=True,anchor="lm")
    for k in range(total):
        cx=fx+150+k*40; cy=y+72
        if k<found:
            ctx.ell((cx-15,cy-15,cx+15,cy+15),(240,196,104))
            ctx.line([(cx-7,cy),(cx-2,cy+6),(cx+8,cy-7)],(70,54,30),4)
        else:
            ctx.ell((cx-15,cy-15,cx+15,cy+15),None,outline=(140,168,188),width=3)
    ctx.text((fx,y+fh-66),f"Score {score} · Tide {tide}",20,(196,216,226),anchor="lm")
    hx=W*0.80
    _panel(ctx,(hx,y+12,W-16,y+fh-52),(26,72,100),outline=(110,170,205),rad=12)
    ctx.text(((hx+W-16)/2,y+42),"HINT — 30 pts",30,(240,248,252),bold=True)
    ctx.text(((hx+W-16)/2,y+80),"3 hints left · price rises each use",19,(180,210,228))
    # depth strip deferred (kecil, paling bawah)
    dy=y+fh-40
    ctx.text((16,dy+14),"DEPTH",16,(140,176,198),bold=True,anchor="lm")
    chipw=(W*0.78-90)/depth_n
    for i in range(depth_n):
        x=88+i*(chipw+6)
        cur=(i+1==depth_cur)
        _panel(ctx,(x,dy,x+chipw,dy+28),(240,196,104) if cur else (34,74,98),
               outline=None,rad=7)
        ctx.text((x+chipw/2,dy+14),f"Harbor {i+1}",15,
                 (60,46,26) if cur else (190,214,228),bold=cur)
    ctx.text((W-16,dy+14),"12 harbors · 84 changes · 3 tides",16,
             (160,190,208),anchor="rm")
    return fh

def panel_label(ctx,x,y,text):
    _panel(ctx,(x,y,x+118,y+40),(16,42,56,225),outline=(200,170,110),rad=9)
    ctx.text((x+59,y+20),text,20,(246,232,200),bold=True)

def hint_overlay(ctx,zone,text,scale=1.0,pill_y=None):
    """Hint sempit: elips satu diff + pil teks tidak menutupi scene."""
    x0,y0,x1,y1=zone
    ctx.d.ellipse([v*SS for v in zone],outline=(255,214,92,255),width=int(6*SS))
    ctx.d.ellipse([(x0-7)*SS,(y0-7)*SS,(x1+7)*SS,(y1+7)*SS],
                  outline=(255,244,200,170),width=int(3*SS))
    tw=len(text)*15*scale+44
    px=min(max(14,(x0+x1)/2-tw/2),ctx.W-tw-14); py=pill_y if pill_y is not None else max(14,y0-84*scale)
    _panel(ctx,(px,py,px+tw,py+52*scale),(16,42,56,238),outline=(255,214,92),rad=14)
    ctx.text((px+tw/2,py+26*scale),text,24*scale,(250,240,214),bold=True)
    return ctx.rec("hint","hint",zone,zone="ui",meta={"text":text})
