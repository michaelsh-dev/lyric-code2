"""
Lyrics-as-code kinetic typography (VS Code 3D, 9:16, 1080x1920, 30fps)

Pakai:
    python render.py                      # render semua + mux audio -> output/miss_you_vscode_kinetic.mp4
    python render.py --png 5 12.5 30      # simpan preview PNG di detik tertentu (cepat, untuk cek desain)
    python render.py --frames 0 300 --out output/part1.mp4 --no-audio   # render sebagian

Edit lirik/timing di lyrics.json (atau tools/make_lyrics.py lalu jalankan ulang).
Butuh: python3, pillow, numpy, ffmpeg.
"""
import sys, os, json, math, argparse, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))

# =========================== PENGATURAN ===========================
W, H, FPS, DUR = 1080, 1920, 30, 43.6
AUDIO = os.path.join(HERE, "audio", "Ryuu_Lbra_mp3.mp3")
LYRICS_JSON = os.path.join(HERE, "lyrics.json")
OUT_DEFAULT = os.path.join(HERE, "output", "miss_you_vscode_kinetic.mp4")

FS, LH = 60, 88                  # ukuran font kode & tinggi baris
BPM, PH = 105.0, 0.26            # tempo lagu & fase ketukan (detik)
TYPE_OFFSET = 0.0                # geser SEMUA waktu ketik (detik): + = lebih lambat/telat, - = lebih awal
CHAR_FADE = 0.10                 # lama huruf "muncul" (detik) -> bikin ketikan halus
CAM_FOLLOW = 0.75                # lama kamera berpindah ke baris baru (detik) -> makin besar makin halus
FADE_IN, FADE_OUT = 0.9, 0.8
FLASH_AT = 40.20                 # hentakan musik di outro -> baris error terakhir muncul
T_TERM = 39.2                    # terminal muncul (setelah lirik selesai)
CAM_FINAL = 38.4                 # kamera mulai mundur

COLORS = {                       # warna syntax (neon di atas midnight)
    "comment": (255, 84, 130), "keyword": (192, 128, 255), "func": (72, 198, 255),
    "var": (255, 116, 112), "green": (132, 236, 116), "amber": (255, 192, 74),
    "punct": (226, 233, 255), "string": (255, 192, 74),
}
BG, ED = (7, 9, 20), (10, 13, 28)
# ==================================================================

BEAT = 60 / BPM
SW, SH = 1400, 1960
CODE_TOP = 150
X_SIDE, X_NUM, X_GIT, X_CODE = 190, 292, 314, 348

FD = os.path.join(HERE, "fonts") + os.sep
fB = ImageFont.truetype(FD + "JetBrainsMono-Bold.ttf", FS)
fI = ImageFont.truetype(FD + "JetBrainsMono-BoldItalic.ttf", FS)
fN = ImageFont.truetype(FD + "JetBrainsMono-Medium.ttf", 34)
fS = ImageFont.truetype(FD + "JetBrainsMono-Regular.ttf", 26)
fT = ImageFont.truetype(FD + "JetBrainsMono-Medium.ttf", 36)
_dj = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
try:
    fU = ImageFont.truetype(_dj, 24); fU2 = ImageFont.truetype(_dj, 20)
except OSError:                                   # fallback kalau DejaVu tidak ada
    fU = ImageFont.truetype(FD + "JetBrainsMono-Regular.ttf", 22)
    fU2 = ImageFont.truetype(FD + "JetBrainsMono-Regular.ttf", 18)
ADV = fB.getlength("M")
BASEL = 62

# ---------------------------------------------------------------- lyrics.json -> baris kode
def load_lines():
    data = json.load(open(LYRICS_JSON, encoding="utf-8"))
    lines = []
    for ent in data["entries"]:
        if ent.get("blank_t") is not None:
            lines.append(dict(chars=[], squig=[], sug=[], ts=ent["blank_t"] + TYPE_OFFSET, te=ent["blank_t"] + TYPE_OFFSET))
            continue
        for toks in ent["lines"]:
            L = dict(chars=[], squig=[], sug=[], ts=None, te=0)
            pend = []
            for tk in toks:
                col = COLORS[tk["color"]]
                it = tk["color"] == "comment"
                if tk.get("indent"):
                    pend.append((tk["text"], col))
                    continue
                c0 = len(L["chars"])
                times = [x + TYPE_OFFSET for x in tk["times"]]
                if pend:                              # indent diketik bersamaan huruf pertama
                    for txt, pc in pend:
                        for ch in txt:
                            L["chars"].append((ch, pc, times[0] - 0.001, False))
                    pend = []
                    c0 = len(L["chars"])
                for ch, tc in zip(tk["text"], times):
                    L["chars"].append((ch, col, tc, it))
                if tk.get("squig"):
                    L["squig"].append((c0, c0 + len(tk["text"]), max(times)))
                if tk.get("sug"):
                    n = len(tk["text"])
                    L["sug"].append((c0, times[min(1, n - 1)], max(times) + 0.30, tk["sug"]))
            if L["chars"]:
                L["ts"] = L["chars"][0][2] - 0.002
                L["te"] = L["chars"][-1][2]
            lines.append(L)
    for j in range(1, len(lines)):
        lines[j]["ts"] = max(lines[j]["ts"], lines[j - 1]["ts"] + 0.01)
    return lines

LINES = load_lines()
TS = [l["ts"] for l in LINES]
NL = len(LINES)

def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)

def lerp(a, b, k):
    return a + (b - a) * k

def active_float(t, dur):
    a = 0.0
    for j in range(1, NL):
        if t >= TS[j]:
            a = j - 1 + ease((t - TS[j]) / dur)
    return a

def latest_line(t):
    j = 0
    for k in range(NL):
        if t >= TS[k]:
            j = k
    return j

def nvis(j, t):
    n = 0
    for ch, col, tc, it in LINES[j]["chars"]:
        if tc <= t:
            n += 1
        else:
            break
    return n

# ---------------------------------------------------------------- dunia statis (chrome VS Code)
def make_base():
    im = Image.new("RGB", (SW, SH), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([X_SIDE, 0, SW, SH], fill=ED)
    d.rectangle([0, 0, 56, SH], fill=(5, 7, 15))
    for k in range(5):
        y = 90 + k * 78
        d.rounded_rectangle([16, y, 40, y + 24], radius=5, outline=(70, 82, 120), width=2)
    d.text((76, 22), "EXPLORER", font=fU2, fill=(120, 130, 165))
    d.text((72, 70), "v MISSYOU", font=fU2, fill=(170, 180, 215))
    d.text((84, 108), "v src", font=fU2, fill=(150, 160, 195))
    d.rectangle([60, 140, X_SIDE - 6, 176], fill=(18, 26, 52))
    d.text((100, 146), "missYou.ts", font=fU2, fill=(230, 235, 255))
    d.text((100, 186), "ghost.ts", font=fU2, fill=(130, 140, 175))
    d.text((100, 226), "phone.ts", font=fU2, fill=(130, 140, 175))
    d.rectangle([X_SIDE, 0, SW, 66], fill=(6, 8, 18))
    d.rectangle([X_SIDE, 0, X_SIDE + 300, 66], fill=ED)
    d.rectangle([X_SIDE, 0, X_SIDE + 300, 3], fill=(70, 160, 255))
    d.rounded_rectangle([X_SIDE + 18, 22, X_SIDE + 46, 48], radius=4, fill=(49, 120, 198))
    d.text((X_SIDE + 22, 25), "TS", font=fU2, fill=(255, 255, 255))
    d.text((X_SIDE + 58, 20), "missYou.ts", font=fU, fill=(228, 233, 252))
    d.ellipse([X_SIDE + 262, 28, X_SIDE + 274, 40], fill=(255, 192, 74))
    d.text((X_SIDE + 330, 20), "TS ghost.ts  x", font=fU, fill=(110, 120, 155))
    d.text((SW - 360, 24), "missYou.ts - MissYou", font=fU2, fill=(85, 95, 130))
    d.text((X_SIDE + 20, 76), "MissYou  >  src  >  missYou.ts", font=fU2, fill=(120, 130, 168))
    d.text((X_SIDE + 560, 76), "f missYou", font=fU2, fill=(200, 160, 255))
    d.rectangle([0, SH - 46, SW, SH], fill=(14, 28, 78))
    d.text((20, SH - 38), "main*   x 1   ! 2", font=fU2, fill=(205, 215, 245))
    return im

BASE = make_base()

def line_sprite(j, t, blur=0.0):
    L = LINES[j]
    spr = Image.new("RGBA", (SW - X_CODE, LH), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    for idx, (ch, col, tc, it) in enumerate(L["chars"]):
        if tc > t:
            break
        if ch == " ":
            continue
        e = ease((t - tc) / CHAR_FADE)            # huruf muncul halus: fade + naik 8px
        d.text((idx * ADV, BASEL + (1 - e) * 8), ch, font=fI if it else fB,
               fill=col + (int(255 * e),), anchor="ls")
    for (c0, c1, td) in L["squig"]:
        if td <= t:
            x0, x1 = c0 * ADV, c1 * ADV
            pts, x, k = [], x0, 0
            while x <= x1:
                pts.append((x, LH - 16 + (5 if k % 2 else 0)))
                x += 5
                k += 1
            d.line(pts, fill=(255, 72, 96, int(255 * ease((t - td) / 0.15))), width=3)
    if blur > 0.05:
        spr = spr.filter(ImageFilter.GaussianBlur(blur))
    return spr

_cache = {}
def sprite_cached(j, lvl):
    key = (j, lvl)
    if key not in _cache:
        _cache[key] = line_sprite(j, 1e9, (0.0, 1.6, 3.2)[lvl])
    return _cache[key]

def alpha_mul(img, a):
    if a >= 0.995:
        return img
    r, g, b, al = img.split()
    return Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * a))))

def beat_pulse(t, k=7.0):
    return math.exp(-((t - PH) % BEAT) * k)

def draw_popup(d, x, y, items, k):
    bw, rh = 400, 50
    bh = rh * len(items) + 10
    x0, y0 = x - 24, y + LH + 6
    a = lambda c: tuple(int(v * k) for v in c)
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=10, fill=a((16, 22, 46)), outline=a((52, 70, 128)), width=2)
    for i, it in enumerate(items):
        ry = y0 + 5 + i * rh
        if i == 0:
            d.rounded_rectangle([x0 + 5, ry, x0 + bw - 5, ry + rh - 2], radius=6, fill=a((24, 66, 140)))
        d.rounded_rectangle([x0 + 18, ry + 13, x0 + 40, ry + 35], radius=4,
                            fill=a((150, 100, 235) if i != 1 else (80, 170, 235)))
        d.text((x0 + 56, ry + 8), it, font=fS, fill=a((232, 238, 255) if i == 0 else (170, 180, 215)))

def world(t):
    w = BASE.copy()
    d = ImageDraw.Draw(w)
    a = active_float(t, 0.22)                    # bar highlight: cepat
    a_cam = active_float(t, CAM_FOLLOW)          # kamera: pelan
    lat = latest_line(t)

    ya = CODE_TOP + a * LH
    d.rectangle([X_SIDE, ya, SW, ya + LH], fill=(17, 26, 56))
    d.rectangle([X_SIDE, ya, SW, ya + 2], fill=(34, 54, 112))
    d.rectangle([X_SIDE, ya + LH - 2, SW, ya + LH], fill=(34, 54, 112))

    for j in range(lat + 1):
        y = CODE_TOP + j * LH
        dist = a_cam - j
        al = 1.0 if dist <= 0 else max(0.06, 1 - 0.16 * dist)
        act = max(0.0, 1 - abs(a - j))
        num_col = (int(lerp(60, 175, act) * al), int(lerp(72, 190, act) * al), int(lerp(110, 235, act) * al))
        d.text((X_NUM, y + 26), str(j + 1).zfill(2), font=fN, fill=num_col, anchor="rt")
        if LINES[j]["chars"]:
            gc = (int(lerp(40, 70, act) * al), int(lerp(150, 235, act) * al), int(lerp(75, 120, act) * al))
            d.rectangle([X_GIT, y + 6, X_GIT + 4, y + LH - 6], fill=gc)
        if t >= LINES[j]["te"] + CHAR_FADE + 0.02 and j != lat:
            lvl = 0 if dist < 2.5 else (1 if dist < 4.5 else 2)
            spr = sprite_cached(j, lvl)
        else:
            spr = line_sprite(j, t, 0.0)
        spr = alpha_mul(spr, al)
        w.paste(spr, (X_CODE, y), spr)

    # pantulan tipis di bawah baris aktif
    jr = int(round(a))
    if 0 <= jr <= lat and jr == lat:
        ref_a = 0.11 * max(0.0, 1 - abs(a - jr) * 2.5)
        if ref_a > 0.01:
            refl = line_sprite(jr, t, 0.0).transpose(Image.FLIP_TOP_BOTTOM)
            grad = np.linspace(1, 0, LH)[:, None] ** 1.6
            al_ = np.array(refl.split()[3], dtype=np.float32) * grad * ref_a
            refl.putalpha(Image.fromarray(al_.astype(np.uint8)))
            refl = refl.filter(ImageFilter.GaussianBlur(2))
            w.paste(refl, (X_CODE, CODE_TOP + jr * LH + LH + 2), refl)

    # kursor: bergerak halus dari huruf ke huruf
    n = nvis(lat, t)
    chars = LINES[lat]["chars"]
    if n > 0:
        pos = (n - 1) + ease((t - chars[n - 1][2]) / 0.08)
        typing = (t - chars[n - 1][2]) < 0.30
    else:
        pos, typing = 0.0, False
    cx = X_CODE + pos * ADV
    cy = CODE_TOP + a * LH
    blink = ((t - PH) % BEAT) / BEAT < 0.55
    if t >= 0.25 and (typing or blink):
        d.rectangle([cx + 1, cy + 12, cx + 5, cy + LH - 12], fill=(222, 242, 255))

    for (c0, ta, tb, items) in LINES[lat]["sug"]:
        if ta <= t <= tb:
            draw_popup(d, X_CODE + c0 * ADV, CODE_TOP + lat * LH, items, 1.0)

    d.text((SW - 520, SH - 38), f"Ln {lat + 1}, Col {n + 1}    TypeScript", font=fU2, fill=(205, 215, 245))
    bp = beat_pulse(t, 5.0)
    d.ellipse([SW - 190, SH - 32, SW - 174, SH - 16], fill=(int(150 + 105 * bp), int(110 + 80 * bp), 255))
    d.text((SW - 164, SH - 38), f"{int(BPM)} BPM", font=fU2, fill=(235, 240, 255))

    if t >= T_TERM:                               # panel terminal
        k = ease((t - T_TERM) / 0.45)
        y0 = 1580
        pc = lambda c: tuple(int(v * k) for v in c)
        d.rectangle([X_SIDE, y0, SW, SH - 46], fill=tuple(int(lerp(ED[i], (8, 11, 24)[i], k)) for i in range(3)))
        d.rectangle([X_SIDE, y0, SW, y0 + 2], fill=pc((40, 56, 110)))
        x = X_SIDE + 24
        for name, on in (("PROBLEMS", 0), ("OUTPUT", 0), ("TERMINAL", 1), ("DEBUG CONSOLE", 0)):
            d.text((x, y0 + 18), name, font=fU2, fill=pc((225, 232, 255) if on else (115, 125, 160)))
            wl = d.textlength(name, font=fU2)
            if on:
                d.rectangle([x, y0 + 50, x + wl, y0 + 52], fill=pc((70, 160, 255)))
            x += wl + 34
        ty = y0 + 84
        px = X_SIDE + 24
        for txt, c in [("ghost@dev ", (120, 236, 150)), ("~/MissYou ", (90, 180, 255)),
                       ("(main*) ", (255, 192, 74)), ("$ ", (226, 233, 255))]:
            d.text((px, ty), txt, font=fT, fill=pc(c))
            px += d.textlength(txt, font=fT)
        cmd = "bun run missYou.ts"
        nch = int(max(0, min(len(cmd), (t - T_TERM - 0.1) / 0.03)))
        d.text((px, ty), cmd[:nch], font=fT, fill=pc((235, 240, 255)))
        if t >= 39.95:
            d.text((X_SIDE + 24, ty + 62), "warn  call dropped: no answer", font=fT, fill=(255, 192, 74))
        if t >= FLASH_AT:
            d.text((X_SIDE + 24, ty + 124), "err   LonelyError: still miss you", font=fT, fill=(255, 100, 110))
        if t >= 41.30:
            d.text((X_SIDE + 24, ty + 186), "info  retrying call...", font=fT, fill=(110, 150, 210))
    return w, a_cam, cx

# ---------------------------------------------------------------- kamera 3D
F = 1500.0
CORN = [(0, 0), (W, 0), (W, H), (0, H)]

def rot(yaw, pitch, roll):
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy_, sy_ = math.cos(yaw), math.sin(yaw)
    cr, sr = math.cos(roll), math.sin(roll)
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Ry = np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]])
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx

def coeffs(cx, cy, zoom, yaw, pitch, roll):
    R = rot(yaw, pitch, roll)
    D = F / zoom
    C = np.array([cx, cy, 0.0]) - D * (R @ np.array([0, 0, 1.0]))
    src = []
    for (u, v) in CORN:
        dv = R @ np.array([(u - W / 2) / F, (v - H / 2) / F, 1.0])
        P = C + (-C[2] / dv[2]) * dv
        src.append((P[0], P[1]))
    A, b = [], []
    for (u, v), (x, y) in zip(CORN, src):
        A.append([u, v, 1, 0, 0, 0, -u * x, -v * x]); b.append(x)
        A.append([0, 0, 0, u, v, 1, -u * y, -v * y]); b.append(y)
    return tuple(np.linalg.solve(np.array(A, float), np.array(b, float)))

def camera(t, a_cam, cur_x):
    k_in = ease(t / 3.4)
    zoom = (1.0 + 0.05 * math.sin(2 * math.pi * t / 19.0)) * lerp(0.88, 1.0, k_in)
    yaw = math.radians(-10 + 6 * math.sin(2 * math.pi * t / 16 + 0.6) + lerp(-12, 0, k_in))
    pitch = math.radians(4 + 3 * math.sin(2 * math.pi * t / 21 + 1.0))
    roll = math.radians(-4.5 + 2 * math.sin(2 * math.pi * t / 13 + 1.3))
    zoom *= 1 + 0.006 * beat_pulse(t, 6.0)       # denyut halus di tiap ketukan
    ylin = CODE_TOP + a_cam * LH + LH / 2
    cx = 790 + 0.12 * (cur_x - 790) + 18 * math.sin(2 * math.pi * t / 11)
    cy = ylin - 105 / zoom
    fin = ease((t - CAM_FINAL) / 1.4)
    if fin > 0:
        zoom = lerp(zoom, 0.78, fin)
        cx, cy = lerp(cx, 720, fin), lerp(cy, 1000, fin)
        yaw, pitch = lerp(yaw, math.radians(-11), fin), lerp(pitch, math.radians(2), fin)
    return cx, cy, zoom, yaw, pitch, roll

# ---------------------------------------------------------------- finishing
yy, xx = np.mgrid[0:H, 0:W]
_vg = (1 - 0.55 * (((xx - W / 2) / (W / 2)) ** 2 * 0.8 + ((yy - H / 2) / (H / 2)) ** 2 * 0.9) / 1.7).clip(0.25, 1)
VIG = Image.fromarray((_vg * 255).astype(np.uint8), "L").convert("RGB")
_rs = np.random.RandomState(7)
PART = [(_rs.rand() * W, _rs.rand() * H, _rs.randn() * 6, -8 - _rs.rand() * 14, 1 + _rs.rand() * 1.6,
         _rs.rand() * 6.28, 0.8 + _rs.rand() * 2.0, [(110, 200, 255), (255, 120, 190), (255, 210, 120)][_rs.randint(3)])
        for _ in range(46)]

def frame(n):
    t = n / FPS
    wld, a_cam, cur_x = world(t)
    cf = coeffs(*camera(t, a_cam, cur_x))
    out = wld.transform((W, H), Image.PERSPECTIVE, cf, Image.BICUBIC, fillcolor=(3, 4, 9))

    flash = math.exp(-(t - FLASH_AT) * 5) if t >= FLASH_AT else 0.0
    mult = 1.35 + 0.8 * beat_pulse(t, 6.0) + 1.6 * flash
    small = out.reduce(4)
    lut = [int(min(255, max(0, v - 95) * mult)) for v in range(256)]
    base = small.point(lut * 3)
    out = ImageChops.add(out, base.filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BILINEAR))
    g2 = base.filter(ImageFilter.GaussianBlur(22)).resize((W, H), Image.BILINEAR)
    out = ImageChops.add(out, g2.point([int(v * 0.6) for v in range(256)] * 3))

    d = ImageDraw.Draw(out)
    for (x0, y0, vx, vy, r, ph, sp, c) in PART:
        x, y = (x0 + vx * t) % W, (y0 + vy * t) % H
        tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * sp + ph))
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(v * tw * 0.8) for v in c))

    out = ImageChops.multiply(out, VIG)
    f = 1.0
    if t < FADE_IN:
        f = ease(t / FADE_IN)
    if t > DUR - FADE_OUT:
        f = min(f, ease((DUR - t) / FADE_OUT))
    if f < 0.999:
        v = int(255 * f)
        out = ImageChops.multiply(out, Image.new("RGB", (W, H), (v, v, v)))
    return out

def render_video(a, b, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                          "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", path],
                         stdin=subprocess.PIPE)
    for n in range(a, b):
        p.stdin.write(frame(n).tobytes())
        if n % 100 == 0:
            print(f"frame {n}/{int(DUR * FPS)}", flush=True)
    p.stdin.close(); p.wait()

def mux(video, out):
    af = f"afade=t=in:st=0:d={FADE_IN},afade=t=out:st={DUR - FADE_OUT}:d={FADE_OUT}"
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", AUDIO, "-filter_complex",
                           f"[1:a]{af}[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
                           "-b:a", "192k", "-t", str(DUR), "-movflags", "+faststart", out])

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", nargs="+", type=float, help="simpan preview PNG pada detik ini")
    ap.add_argument("--frames", nargs=2, type=int, help="render sebagian: frame_awal frame_akhir")
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--no-audio", action="store_true")
    args = ap.parse_args()
    if args.png:
        os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
        for s in args.png:
            fn = os.path.join(HERE, "output", f"preview_{s:g}s.png")
            frame(int(s * FPS)).save(fn); print("simpan", fn)
    elif args.frames or args.no_audio:
        a, b = args.frames or (0, int(DUR * FPS))
        render_video(a, b, args.out)
    else:
        tmp = os.path.join(HERE, "output", "_video_silent.mp4")
        render_video(0, int(DUR * FPS), tmp)
        mux(tmp, args.out)
        os.remove(tmp)
        print("selesai:", args.out)
