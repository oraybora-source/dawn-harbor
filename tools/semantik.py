"""Validator semantik atas record AKTUAL komponen (bukan deklarasi tangan).
Bypass critic pustaka lama ditutup: tinggi dewasa, penopang bangunan wajib,
ikan tanpa peti, hint luas/occlusion, chrome wilayah banding, horizon wajib."""
import ast

def validate(records, scene):
    """records: list dict dari komponen. scene: dict wajib
    {human_h, horizon_y, water:(x0,y0,x1,y1), diff_centers:[(x,y)],
     chrome:[bbox], panel:(w,h), grounds:{zone:y}}"""
    v = []
    if not scene.get("horizon_y"):
        v.append("horizon wajib diisi (meta horizon tidak boleh kosong)")
    if not scene.get("human_h"):
        v.append("human_h referensi wajib")
    grounds = scene.get("grounds", {})
    for r in records:
        k, bb, meta = r["kind"], r["bbox"], r.get("meta", {})
        h = bb[3]-bb[1]
        if k == "human" and not meta.get("child"):
            ref = scene["human_h"]
            if not (0.78*ref <= meta.get("h", h) <= 1.28*ref):
                v.append(f"{r['name']}: tinggi dewasa {meta.get('h')} di luar "
                         f"0.78-1.28x referensi {ref}")
        if k == "human" and meta.get("child"):
            if meta.get("h", h) > 0.78*scene["human_h"]:
                v.append(f"{r['name']}: anak terlalu tinggi")
        if k in ("building", "lighthouse"):
            if r.get("support_y") is None:
                v.append(f"{r['name']}: bangunan tanpa support_y (melayang)")
            elif meta.get("ground_y") is not None and \
                    abs(r["support_y"]-meta["ground_y"]) > 4:
                v.append(f"{r['name']}: support_y != ground_y")
        if k in ("human", "cat", "crate", "barrel", "bollard", "stall", "cart"):
            if r.get("support_y") is None:
                v.append(f"{r['name']}: tanpa penopang")
            elif r["zone"] in grounds and r["zone"] != "water" and abs(r["support_y"]-grounds[r["zone"]]) > 190 \
                    and meta.get("on") is None:
                v.append(f"{r['name']}: support_y {r['support_y']} jauh dari "
                         f"tanah zona {r['zone']} {grounds[r['zone']]}")
        if k == "fish":
            if not meta.get("crate_w"):
                v.append(f"{r['name']}: ikan tanpa crate_w (tanpa peti)")
            elif bb[2]-bb[0] > meta["crate_w"]*1.25:
                v.append(f"{r['name']}: ikan lebih lebar dari petinya")
        if k == "cat" and meta.get("h",h) > 0.72*scene["human_h"]:
            v.append(f"{r['name']}: kucing raksasa")
        if k == "gull" and meta.get("h",h) > 0.85*scene["human_h"]:
            v.append(f"{r['name']}: camar raksasa")
        if k == "reflection":
            wx0, wy0, wx1, wy1 = scene["water"]
            if bb[1] < wy0-2 or bb[3] > wy1+2:
                v.append(f"{r['name']}: pantulan di luar air")
            cx = (bb[0]+bb[2])/2
            if abs(cx-meta.get("source_x", cx)) > 60:
                v.append(f"{r['name']}: pantulan tidak sejajar sumber")
        if k == "boat":
            if meta.get("waterline_y") is None or \
                    meta["waterline_y"] < scene["horizon_y"]:
                v.append(f"{r['name']}: perahu tidak di air")
        if k == "door":
            if meta.get("street_y") is None or abs(bb[3]-meta["street_y"]) > 6:
                v.append(f"{r['name']}: pintu tidak berakhir di jalan")
        if k == "activity" and meta.get("type") == "fishing":
            if meta["line_end"][1] < scene["horizon_y"]:
                v.append("senar tidak masuk air")
        if k == "activity" and meta.get("type") == "hauling":
            if meta.get("target_kind") not in ("crate", "net", "boat"):
                v.append("tali menarik benda yang tidak bergerak")
        if k == "hint":
            pw, ph = scene["panel"]
            area = (bb[2]-bb[0])*(bb[3]-bb[1])
            if area > 0.035*pw*ph:
                v.append(f"hint terlalu luas: {area/(pw*ph):.1%} panel > 3.5%")
            inside = [c for c in scene.get("diff_centers", [])
                      if bb[0] <= c[0] <= bb[2] and bb[1] <= c[1] <= bb[3]]
            if len(inside) != 1:
                v.append(f"hint memuat {len(inside)} diff, wajib tepat 1")
    # chrome: simetris, di langit panel, tidak menutupi wilayah banding/diff
    chrome = scene.get("chrome", [])
    pw, ph = scene["panel"]
    for bb in chrome:
        if bb[3] > 0.16*ph:
            v.append(f"chrome {bb} turun ke wilayah banding scene")
        area = (bb[2]-bb[0])*(bb[3]-bb[1])
        if area > 0.03*pw*ph:
            v.append(f"chrome {bb} terlalu luas menutupi wilayah banding")
        for c in scene.get("diff_centers", []):
            if bb[0]-30 <= c[0] <= bb[2]+30 and bb[1]-30 <= c[1] <= bb[3]+30:
                v.append(f"chrome {bb} menutupi zona diff {c}")
    if len(chrome) >= 2 and chrome[0] != chrome[1]:
        v.append("chrome panel A/B tidak simetris")
    return v

FORBIDDEN = {"polygon", "ellipse", "rectangle", "line", "rounded_rectangle",
             "pieslice", "chord", "arc", "bitmap", "point"}
def lint_builder(source):
    """Penegakan mekanis rakit-bukan-primitif: builder hanya boleh memanggil
    komponen pustaka; primitif gambar bebas + ImageDraw ditolak AST."""
    tree = ast.parse(source); bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in FORBIDDEN:
                bad.append(f"baris {node.lineno}: primitif bebas .{node.func.attr}()")
        if isinstance(node, ast.Name) and node.id == "ImageDraw":
            bad.append(f"baris {node.lineno}: ImageDraw di builder")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names]
            if any("ImageDraw" in n for n in names):
                bad.append(f"baris {node.lineno}: import ImageDraw")
    return bad
