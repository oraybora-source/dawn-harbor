"""Desain A Dawn Harbor — HANYA merakit komponen.py (lint AST menolak
primitif bebas). Scene ramai berlapis, 7 diff, header/footer ala O."""
import os, sys, hashlib, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import komponen as K
from semantik import validate, lint_builder

OUT = os.path.dirname(os.path.abspath(__file__))
W, H, HORIZON = 2400, 1500, 1010
DELTAS = {"lamp_off","awning_teal","window_dark","flag_off","fish_gone",
          "cat_gone","gull_gone"}

def render(deltas=frozenset()):
    ctx = K.Ctx(W, H, seed=17)
    K.sky_dawn(ctx, HORIZON, sun_x=1560)
    K.hills(ctx, HORIZON)
    K.water(ctx, HORIZON)
    K.reflection_column(ctx,"refl-sun",1560,1026,330,150,(255,196,120),175,seed=71)
    K.reflection_column(ctx,"refl-lamp-post",1420,1150,240,64,(255,204,130),140,seed=72)
    K.gull_flock(ctx,[(620,240,62),(730,196,48),(540,300,42),(1700,180,56),(1820,238,44),(300,170,46),(1980,300,42),(1050,170,44)],seed=8)
    # mercusuar dulu: berkas di belakang bangunan, akibat padam utuh
    lamp_lit = "lamp_off" not in deltas
    K.lighthouse(ctx,"lighthouse",2160,1150,h=810,lit=lamp_lit,
                 beam_to=(1180,540) if lamp_lit else None,seed=93)
    if lamp_lit:
        K.reflection_column(ctx,"refl-lighthouse",2160,1156,58,86,
                            (255,216,150),190,seed=94)
    K.small_boat(ctx,"boat-bg1",255,1215,length=300,seed=21,hull=(74,128,140))
    K.small_boat(ctx,"boat-bg2",1210,1265,length=290,seed=22,hull=(150,92,72))
    K.small_boat(ctx,"boat-bg3",1740,1185,length=260,seed=24,hull=(92,132,116))
    K.reflection_column(ctx,"refl-boat-bg3",1740,1195,170,92,(255,204,140),130,seed=25)
    K.quay(ctx,1520,930,1230,seed=6)
    # tiga bangunan bervolume
    K.building(ctx,"b-dawn",56,950,356,475,(240,214,182),(178,88,66),seed=11,
        windows=[dict(dx=36,dy=96,lit=True,plant="flowers"),
                 dict(dx=228,dy=96,lit=False,plant="herb"),
                 dict(dx=36,dy=252,lit=False),dict(dx=228,dy=252,lit=True)],
        door_x=262,door_color=(64,104,94),sign=(52,26,"HARBOR INN",34))
    awn=(40,138,138) if "awning_teal" in deltas else (204,62,50)
    K.building(ctx,"b-market",562,950,458,405,(244,226,196),(92,108,130),seed=23,
        windows=[dict(dx=38,dy=88,lit=True,plant="trailing"),
                 dict(dx=196,dy=88,lit=True),dict(dx=354,dy=88,lit=False,plant="herb")],
        door_x=372,door_color=(154,70,52),sign=(118,24,"FISH MARKET",34),depth=64,
        awning_spec=dict(dx=14,dy=182,w=385,color=awn))
    # shop window always lit: the window diff moved to the brick house
    # (rework: break the market marker cluster awning/window/flag/fish)
    K.window_unit(ctx,605,800,205,122,lit=True,seed=77,curtain=False)
    ctx.rec("shop-window","window",(593,786,823,952),zone="street")
    K.light_pool(ctx,702,968,230,46,alpha=120)
    win_lit = "window_dark" not in deltas
    K.building(ctx,"b-brick",1124,950,342,505,(222,188,168),(146,76,70),seed=31,
        brick=True,
        windows=[dict(dx=36,dy=100,lit=True,plant="herb"),
                 dict(dx=222,dy=100,lit=True,plant="flowers"),
                 dict(dx=36,dy=272,lit=False),
                 dict(dx=205,dy=258,w=96,h=128,lit=win_lit)],
        door_x=120,door_color=(88,66,104),sign=(0,26,"BAKERY",34),depth=64)
    K.laundry_line(ctx,455,438,1115,402,seed=12)
    K.bush(ctx,"bush1",500,962,w=150,h=96,seed=41,flowers=(232,118,132))
    K.bush(ctx,"bush2",1062,960,w=128,h=84,seed=42)
    K.bush(ctx,"bush3",1500,958,w=150,h=94,seed=43,flowers=(248,200,112))
    K.grass_tuft(ctx,150,1140,seed=44,scale=1.2); K.grass_tuft(ctx,1010,1142,seed=45)
    K.grass_tuft(ctx,1440,1140,seed=46,scale=1.3)
    K.bush(ctx,"bush4",160,966,w=170,h=108,seed=47,flowers=(246,170,110))
    K.bush(ctx,"bush5",1320,964,w=165,h=102,seed=48,flowers=(232,118,132))
    K.street_lamp(ctx,"lamp-street1",505,1075,h=265,seed=52)
    K.street_lamp(ctx,"lamp-street2",1420,1065,h=255,seed=53)
    # ---- keramaian jalan: kios+penjual, gerobak+pendorong, penyapu,
    #      penambal jaring, pejalan latar ----
    j,_=K.person(ctx,"vendor",330,1015,H=285,pose="mending",facing=1,seed=55,
        skin=(198,138,102),hair=(30,24,22),hair_style="short",hat="straw",
        top=(238,232,220),bottom=(96,84,74),build=1.12,belly=0.07,
        nose=1.15,chin=0.9,apron=(64,128,120))
    K.market_stall(ctx,"stall",330,1085,seed=56)
    K.grip_hands(ctx,j,"mending",(198,138,102),0.95)
    K.cart(ctx,"cart",1285,1100,seed=57)
    j,_=K.person(ctx,"pusher",1095,1105,H=315,pose="pushing",facing=1,seed=58,
        skin=(214,156,116),hair=(44,34,28),hair_style="short",hat="cap",
        top=(120,150,96),bottom=(84,78,70),build=1.18,belly=0.04,nose=1.1)
    K.grip_hands(ctx,j,"pushing",(214,156,116),1.0)
    j,_=K.person(ctx,"sweeper",150,1095,H=300,pose="sweeping",facing=1,seed=59,
        skin=(232,176,136),hair=(120,80,48),hair_style="long",
        top=(150,96,140),bottom=(104,72,96),skirt=True,build=0.92,nose=0.85,chin=1.1)
    K.broom(ctx,j["wrist_n"],1098)
    K.grip_hands(ctx,j,"sweeping",(232,176,136),0.95)
    # perempuan + anak (aktor utama jalan)
    j,_=K.person(ctx,"woman",880,1120,H=322,pose="carrying",facing=1,seed=62,
        skin=(226,168,128),hair=(52,36,28),hair_style="bun",
        top=(58,132,124),bottom=(172,92,76),skirt=True,build=0.94,
        nose=0.9,chin=1.05,look=(0.5,0.15))
    K.basket(ctx,j["wrist_n"],w=100,seed=63)
    K.grip_hands(ctx,j,"carrying",(226,168,128),1.0)
    j,_=K.person(ctx,"child",1005,1128,H=178,pose="pointing",facing=1,seed=64,
        skin=(240,190,150),hair=(96,62,38),hair_style="curly",
        top=(242,182,62),bottom=(72,98,146),build=0.9,head_r=0.105,
        nose=0.7,chin=0.85,look=(0.7,-0.3),child=True)
    K.bucket(ctx,j["wrist_f"],w=72,seed=65)
    K.grip_hands(ctx,j,"pointing",(240,190,150),0.72)
    # peti ikan latar depan jalan (diff terbaca HP: oranye vs rongga gelap)
    K.crate(ctx,"fish-crate",745,1136,w=255,h=118,seed=66,
            fish=("fish_gone" not in deltas))
    K.barrel(ctx,"barrel-street",395,1122,w=104,h=142,seed=67,zone="street")
    K.crate(ctx,"crate-stack1",1180,1118,w=150,h=92,seed=68,ice=False)
    K.crate(ctx,"crate-stack2",1192,1032,w=132,h=82,seed=69,ice=True)
    # perahu utama + bendera diff
    K.boat(ctx,"boat",500,1400,length=490,seed=73,flag=("flag_off" not in deltas))
    # tiang tambat + camar diff (putih melawan air gelap, latar depan)
    K.mooring_post(ctx,"post",1505,1210,1305,seed=75)
    if "gull_gone" not in deltas:
        K.gull(ctx,"gull",1505,1207,h=112,facing=-1,seed=76)
    # ---- dermaga latar depan ramai ----
    K.dock(ctx,((1500,1425),(2400,1425),(2400,1225),(1720,1225)),seed=81)
    K.net_drape(ctx,1760,1248,330,150,seed=82)
    K.bollard(ctx,"bollard1",1765,1305,seed=83)
    K.bollard(ctx,"bollard2",2330,1315,seed=84)
    K.barrel(ctx,"barrel-dock1",1835,1405,w=104,h=146,seed=85)
    K.crate(ctx,"crate-dock1",1965,1412,w=158,h=98,seed=86,ice=True,zone="dock")
    K.rope_coil(ctx,1700,1418,r=54,seed=87)
    K.crate(ctx,"crate-dock2",1760,1420,w=150,h=92,seed=88,ice=False,zone="dock")
    K.barrel(ctx,"barrel-dock2",2145,1418,w=96,h=132,seed=89,zone="dock")
    K.rope_coil(ctx,2285,1424,r=62,seed=90)
    # penjaga + lentera (kolam cahaya di dermaga)
    j,_=K.person(ctx,"keeper",1965,1272,H=302,pose="keeper",facing=-1,seed=91,
        skin=(222,164,126),hair=(44,58,82),hat="cap",beard=(234,230,222),
        top=(50,72,100),bottom=(56,62,76),build=1.1,belly=0.08,
        nose=1.2,chin=0.9,look=(-0.4,0.1),old=True,zone="dock")
    K.lantern(ctx,j["wrist_n"],lit=True,seed=92)
    K.grip_hands(ctx,j,"keeper",(222,164,126),0.95)
    # pemancing latar depan
    j,_=K.person(ctx,"fisher",1665,1422,H=345,pose="fishing",facing=-1,seed=101,
        skin=(214,156,116),hair=(44,34,28),hat="beanie",
        top=(218,168,52),bottom=(68,86,78),build=1.08,belly=0.06,
        nose=1.1,chin=1.0,look=(-0.6,0.3),zone="dock")
    K.fishing_rod(ctx,j["wrist_n"],(1175,1095),1345,seed=102)
    K.grip_hands(ctx,j,"fishing",(214,156,116),1.1)
    # penarik + peti miring bergerak
    j,_=K.person(ctx,"hauler",1935,1418,H=352,pose="hauling",facing=1,seed=103,
        skin=(232,176,136),hair=(120,80,48),hair_style="short",
        top=(192,74,58),bottom=(62,72,94),build=1.22,belly=0.03,
        nose=0.95,chin=1.15,look=(0.6,0.2),zone="dock")
    K.crate(ctx,"haul-crate",2085,1422,w=172,h=104,seed=104,tilt=11,ice=False,zone="dock")
    K.rope(ctx,j["wrist_n"],(2025,1348),sag=-8)
    K.grip_hands(ctx,j,"hauling",(232,176,136),1.12)
    # kucing diff di tong latar depan (gelap vs dermaga terang + dada putih)
    K.barrel(ctx,"cat-barrel",2248,1425,w=126,h=150,seed=105)
    if "cat_gone" not in deltas:
        K.cat(ctx,"cat",2248,1278,h=152,facing=-1,seed=106)
    return ctx

SCENE_META = dict(human_h=300, horizon_y=HORIZON, water=(0,HORIZON,W,H),
                  panel=(W,H), grounds={"street":1040,"dock":1330,"water":HORIZON},
                  chrome=[(26,26,144,66),(26,26,144,66)],
                  diff_centers=[(2160,397),(750,760),(1358,767),(575,945),
                                (745,1000),(2248,1200),(1505,1150)])

def diff_zones(ctx):
    """Zona diff ketat dari record aktual komponen (lamp = 3 subzona)."""
    by = {r["name"]: r["bbox"] for r in ctx.records}
    return {
      # subzona ketat = benda + akibat cahaya/bayangan aktualnya
      "lamp": [(by["lighthouse-beam"][0]-40,by["lighthouse-beam"][1]-40,
                by["lighthouse-beam"][2]+10,by["lighthouse-beam"][3]+40),
               (by["lighthouse-lamp"][0]-190,by["lighthouse-lamp"][1]-190,
                by["lighthouse-lamp"][2]+190,by["lighthouse-lamp"][3]+190),
               (2074,1152,2246,1218),(2112,648,2208,1052)],  # jendela menara
      "awning": [by["b-market-awning"]],
      "window": [(1280,680,1440,890)],   # jendela rumah bata kanan bawah + glow
      "flag": [by["boat-flag"]],
      "fish": [by["fish-crate-fish"]],
      "cat": [by["cat"],(2120,1020,2420,1270)],           # + bayangan jatuh
      "gull": [by["gull"],(1200,980,1620,1210)],          # + bayangan jatuh
    }

def paired(a, b, hint=False):
    """Header/footer ala O, scene dominan: 2400x1272, scene 740/1272=58%
    tinggi x lebar penuh; primer SAFE/BOLD/FOUND/HINT, depth deferred."""
    PW, PH = 1182, 739
    ctx = K.Ctx(2400, 1128, seed=1)
    y = K.header(ctx,2400,"DAWN HARBOR","Spot the 7 changes before the tide turns",
                 "Tide rises on every miss —","3 misses flood the lower quay",
                 "4 / 12","01:47",3,"Scan towers → boats → quay",
                 "Next tide +2 · Fog clears in 2 turns · Bonus at 5 finds")
    for i,img in enumerate((a,b)):
        p = img.resize((PW*K.SS,PH*K.SS),Image.LANCZOS)
        ctx.img.paste(p,((12+i*(PW+12))*K.SS,(y+8)*K.SS))
    ctx.d = K.ImageDraw.Draw(ctx.img,"RGBA")
    for i,lab in enumerate(("BEFORE","AFTER")):
        K.panel_label(ctx,12+i*(PW+12)+18,y+24,lab)
    if hint:
        # zona kucing panel B dalam koordinat paired
        sx, sy = PW/W, PH/H
        zone=(12+PW+12+2138*sx, y+8+1018*sy, 12+PW+12+2358*sx, y+8+1262*sy)
        K.hint_overlay(ctx,zone,"Hint 1 of 3 · search the dock barrels")
    K.footer(ctx,2400,y+8+PH+10)
    return ctx.finish()

def hp390(a, b, hint=False):
    """HP 390 stacked ukuran asli: header ringkas, 2 panel 390, footer
    primer terbaca, depth deferred satu baris kecil."""
    PW, PH = 390, 244
    ctx = K.Ctx(390, 884, seed=1)
    # header HP: judul+rule+level/time/lives (PLAN/FORECAST deferred ke baris)
    ctx.rect((0,0,390,884),K.INK)
    ctx.text((14,30),"DAWN HARBOR",27,(246,226,188),bold=True,anchor="lm")
    ctx.text((14,60),"Spot the 7 changes · Level 4/12 · 01:47",16,
             (196,216,226),anchor="lm")
    K._panel(ctx,(14,74,376,116),(250,238,214),outline=(150,70,54),rad=10)
    ctx.text((195,95),"Tide rises on every miss",17,
             (52,44,40),bold=True)
    ctx.text((14,134),"PLAN  Scan towers → boats → quay",16,(240,244,240),anchor="lm")
    y=150
    for i,img in enumerate((a,b)):
        p=img.resize((PW*K.SS,PH*K.SS),Image.LANCZOS)
        ctx.img.paste(p,(0,(y+i*PH)*K.SS))
    ctx.d=K.ImageDraw.Draw(ctx.img,"RGBA")
    for i,lab in enumerate(("BEFORE","AFTER")):
        K._panel(ctx,(10,y+i*PH+10,96,y+i*PH+40),(16,42,56,225),
                 outline=(200,170,110),rad=8)
        ctx.text((53,y+i*PH+25),lab,15,(246,232,200),bold=True)
    if hint:
        sx, sy = PW/W, PH/H
        zone=(2138*sx, y+PH+1018*sy, 2358*sx, y+PH+1262*sy)
        K.hint_overlay(ctx,zone,"Hint 1 of 3 · dock barrels",scale=0.58,pill_y=y+2*PH-46)
    fy=y+2*PH+8
    cards=[("SAFE · HINT","−30","Reveal 1 zone",(214,236,206),(64,120,76)),
           ("BOLD CALL","+120","Name all 7",(250,226,206),(178,84,54))]
    for i,(t,pts,sub,fill,acc) in enumerate(cards):
        x=10+i*188
        K._panel(ctx,(x,fy,x+182,fy+74),fill,outline=acc,rad=10)
        ctx.text((x+12,fy+22),t,17,acc,bold=True,anchor="lm")
        ctx.text((x+170,fy+22),pts,16,acc,bold=True,anchor="rm")
        ctx.text((x+12,fy+50),sub,16,(66,74,70),anchor="lm")
    ctx.text((12,fy+104),"FOUND  2 / 7 · 840",18,
             (250,244,228),bold=True,anchor="lm")
    K._panel(ctx,(252,fy+84,380,fy+128),(26,72,100),outline=(110,170,205),rad=10)
    ctx.text((316,fy+106),"HINT 30 pts",18,(240,248,252),bold=True)
    ctx.text((12,fy+150),"DEPTH  Harbor 4/12 · 84 changes · 3 tides",14,
             (160,190,208),anchor="lm")
    return ctx.finish()

def save(img,name):
    p=os.path.join(OUT,name); img.save(p)
    sha=hashlib.sha256(open(p,"rb").read()).hexdigest()
    print(name,img.size,sha[:16]); return sha

if __name__=="__main__":
    src=open(os.path.abspath(__file__)).read()
    bad=lint_builder(src); print("lint primitif bebas:",bad or "BERSIH")
    assert not bad
    ctx_a=render(); a=ctx_a.finish()
    v=validate(ctx_a.records,SCENE_META)
    print("validator record aktual:",v or "BERSIH",f"({len(ctx_a.records)} record)")
    assert not v
    ctx_b=render(DELTAS); b=ctx_b.finish()
    zones=diff_zones(ctx_a)
    import numpy as np
    d=np.abs(np.asarray(a).astype(int)-np.asarray(b).astype(int)).sum(axis=2)
    mask=d>36
    allowed=np.zeros(mask.shape,bool); report={}
    for name,boxes in zones.items():
        m=np.zeros(mask.shape,bool)
        for (x0,y0,x1,y1) in boxes:
            m[max(0,y0-22):y1+22,max(0,x0-22):x1+22]=True  # pad fringe blur
        allowed|=m; report[name]=int((mask&m).sum())
    outside=int((mask&~allowed).sum())
    print("diff px per klaster:",report,"di luar zona:",outside)
    assert outside==0 and all(n>800 for n in report.values()) and len(report)==7
    shas={}
    shas["A-master-no-hud.png"]=save(a,"A-master-no-hud.png")
    shas["A-scene-B.png"]=save(b,"A-scene-B.png")
    shas["A-paired-header-footer.png"]=save(paired(a,b),"A-paired-header-footer.png")
    shas["A-hp390-stacked.png"]=save(hp390(a,b),"A-hp390-stacked.png")
    shas["A-hint-desktop.png"]=save(paired(a,b,hint=True),"A-hint-desktop.png")
    shas["A-hint-hp390.png"]=save(hp390(a,b,hint=True),"A-hint-hp390.png")
    shas["A-crop-karakter.png"]=save(a.crop((1180,980,2400,1500)),"A-crop-karakter.png")
    shas["A-crop-bangunan.png"]=save(a.crop((430,380,1560,1180)),"A-crop-bangunan.png")
    shas["A-crop-mercusuar.png"]=save(a.crop((1560,180,2400,1500)),"A-crop-mercusuar.png")
    json.dump({"diff_zones":zones,"diff_px":report,"outside_px":outside,
               "records":ctx_a.records,"sha256":shas},
              open(os.path.join(OUT,"A-diff-records.json"),"w"),indent=1)
