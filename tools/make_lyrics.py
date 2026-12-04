"""
Membuat lyrics.json (teks lirik -> token kode + waktu ketik per huruf).

Timing diambil dari VOKAL yang sudah dipisahkan dari musik (tools/separate_vocals.py):
  - onset tiap suku kata = awal nada / lonjakan energi pada stem vokal (pitch tracking + envelope),
    dicocokkan dengan jumlah suku kata tiap baris.
  - ENDS = kapan nada terakhir tiap baris selesai ditahan.
  - Huruf-huruf sebuah token diketik tepat saat suku katanya dinyanyikan.

Kalau ada yang meleset, EDIT ANGKA onset tiap suku kata di LYRICS di bawah
(atau langsung edit lyrics.json), lalu render ulang.

Jalankan:  python tools/make_lyrics.py
"""
import json, os

MAX_SPAN = 0.9       # nada yang ditahan: huruf tetap diketik dalam maksimal 0.9 detik
SYL_FILL = 0.85      # huruf diketik mengalir selama 85% durasi suku kata (makin besar = makin pelan)
HOLD = 0.9           # lama nada terakhir ditahan (ketikan ikut mengalir selama ini)
GLUE_STEP = 0.05     # kecepatan tanda baca (langsung setelah token sebelumnya)


def spread(a, b, n):
    """n onset merata dari detik a sampai b"""
    return [round(a + (b - a) * i / (n - 1), 3) for i in range(n)]


def anchored(n, fixed):
    """n onset; yang diketahui diisi dari {indeks: detik}, sisanya merata di antara anchor"""
    ks = sorted(fixed)
    out = [0.0] * n
    for i in range(n):
        if i in fixed:
            out[i] = fixed[i]; continue
        lo = max(k for k in ks if k < i); hi = min(k for k in ks if k > i)
        out[i] = round(fixed[lo] + (fixed[hi] - fixed[lo]) * (i - lo) / (hi - lo), 3)
    return out


# token: K(text, color, suku_kata_awal, suku_kata_akhir, **opsi)
# suku_kata_awal=None -> "glue" (tanda baca, diketik cepat setelah token sebelumnya)
def K(text, color, a=None, b=None, **o):
    return dict(text=text, color=color, a=a, b=b, o=o)


IND2 = dict(text="  ", color="punct", indent=True)
IND4 = dict(text="    ", color="punct", indent=True)

# (lirik, [onset tiap suku kata dalam detik], [baris kode -> token])
LYRICS = [
    ("But what if I call?", [3.07, 3.37, 4.08, 4.53, 5.68], [[
        IND2, K("whatIf", "func", 0, 2), K("(", "amber"), K("i", "var", 3), K(".", "punct"),
        K("call", "func", 4), K("())", "amber"), K(";", "punct")]]),

    ("And you pick up the phone?", [7.86, 8.50, 8.83, 9.11, 9.72, 10.31], [[
        IND2, K("await ", "keyword", 0), K("you", "var", 1), K(".", "punct"),
        K("pickUp", "func", 2, 3), K("(", "amber"),
        K("phone", "green", 4, 5, sug=["phone", "photo", "voicemail"]),
        K(")", "amber"), K(";", "punct")]]),

    ("And I use this holiday to make my way to your ghost", anchored(14, {0: 11.81, 3: 12.65, 4: 13.01, 13: 14.84}), [
        [IND2, K("i", "var", 0, 1), K(".", "punct"), K("use", "func", 2, 3), K("(", "amber"),
         K("holiday", "green", 4, 6), K(")", "amber")],
        [IND4, K(".", "punct"), K("makeMyWay", "func", 7, 10), K("()", "amber")],
        [IND4, K(".", "punct"), K("to", "keyword", 11), K("(", "amber"),
         K("yourGhost", "green", 12, 13, sug=["yourGhost", "ghostWriter", "ghosted"], squig=True),
         K(")", "amber"), K(";", "punct")]]),

    ("But, what if you're lonely?", [15.81, 16.12, 16.50, 17.10, 18.27, 19.72], [[
        IND2, K("whatIf", "func", 0, 2), K("(", "amber"), K("you", "var", 3), K(".", "punct"),
        K("lonely", "green", 4, 5), K(")", "amber"), K(";", "punct")]]),

    ("And you know I am too?", [21.66, 21.97, 22.37, 22.63, 23.30, 23.97], [[
        IND2, K("you", "var", 0, 1), K(".", "punct"), K("know", "func", 2), K("(", "amber"),
        K("i", "var", 3), K(".", "punct"), K("am", "func", 4), K("(", "amber"),
        K('"too"', "amber", 5), K("));", "punct")]]),

    ("And I get the chance to say", [25.11, 25.50, 26.17, 26.40, 26.73, 27.64, 28.23], [
        [IND2, K("i", "var", 0, 1), K(".", "punct"), K("get", "func", 2, 3), K("(", "amber"),
         K("chance", "green", 4), K(")", "amber")],
        [IND4, K(".", "punct"), K("to", "keyword", 5), K("(", "amber"),
         K('"say"', "amber", 6), K(");", "punct")]]),

    ("I wish I didn't, but I miss you", anchored(9, {0: 30.03, 1: 30.45, 2: 30.82, 3: 31.09, 4: 31.28, 7: 32.85, 8: 33.10}), [
        [IND2, K("wish", "func", 0, 1), K("(!", "punct"), K("i", "var", 2), K(".", "punct"),
         K("did", "green", 3, 4), K(")", "amber")],
        [IND4, K(".", "punct"), K("but", "keyword", 5), K("(", "amber"), K("i", "var", 6),
         K(".", "punct"), K("missYou", "func", 7, 8), K("());", "punct")]]),

    ("I miss you", [34.20, 34.58, 35.17], [[
        IND2, K("return ", "keyword", 0), K("i", "var", 1), K(".", "punct"),
        K("missYou", "func", 2), K("()", "amber"), K(";", "punct")]]),

    # penutup fungsi, diketik setelah "you" selesai ditahan (+ flourish)
    ("", [39.00], [[K("}", "punct", 0)]]),
]

# akhir nada terakhir tiap baris (detik) -- urutan sama dengan LYRICS
ENDS = [6.90, 11.60, 15.30, 20.40, 24.60, 29.25, 33.55, 37.50, 39.20]

# intro (sebelum vokal masuk): (waktu mulai, durasi total ketik, baris)
INTRO = [
    (0.70, 0.80, [[K("// miss you", "comment")]]),
    (1.60, 1.10, [[K("async ", "keyword"), K("function ", "keyword"),
                   K("missYou", "func"), K("()", "amber"), K(" {", "punct")]]),
]


def type_token(tk, on, prev_end, end):
    """waktu per huruf: tiap huruf diketik saat suku katanya dinyanyikan"""
    text = tk["text"]
    n = len(text)
    if tk["a"] is None:                       # glue (tanda baca)
        t0 = prev_end + GLUE_STEP
        times = [round(t0 + i * GLUE_STEP, 3) for i in range(n)]
        return times, times[-1]
    a = tk["a"]
    b = tk["b"] if tk["b"] is not None else a
    cnt = b - a + 1
    times = [0.0] * n
    groups = {}
    for i in range(n):                        # huruf ke-i dipetakan ke suku kata (i*cnt)//n
        groups.setdefault((i * cnt) // n, []).append(i)
    for m, idxs in groups.items():
        t_on = on[a + m]
        gap = (on[a + m + 1] - t_on) if a + m + 1 < len(on) else (end - t_on)
        span = min(MAX_SPAN, SYL_FILL * gap)
        for k, i in enumerate(idxs):
            times[i] = round(t_on + span * k / len(idxs), 3)
    return times, max(times)


def build():
    out = []
    for (t0, dur, lines) in INTRO:
        ent = dict(lyric="(intro)", lines=[])
        for ln in lines:
            nchars = sum(len(t["text"]) for t in ln)
            step = dur / max(1, nchars)
            tt, toks = t0, []
            for tk in ln:
                n = len(tk["text"])
                toks.append(dict(text=tk["text"], color=tk["color"],
                                 times=[round(tt + i * step, 3) for i in range(n)]))
                tt += n * step
            ent["lines"].append(toks)
        out.append(ent)
    for li, (lyric, on, lines) in enumerate(LYRICS):
        end = ENDS[li]                                           # akhir nada yang ditahan
        ent = dict(lyric=lyric, syllables=on, lines=[])
        prev_end = on[0] - GLUE_STEP
        for ln in lines:
            toks = []
            for tk in ln:
                if tk.get("indent"):
                    toks.append(dict(text=tk["text"], color="punct", indent=True))
                    continue
                times, prev_end = type_token(tk, on, prev_end, end)
                d = dict(text=tk["text"], color=tk["color"], times=times)
                d.update(tk.get("o", {}))
                toks.append(d)
            ent["lines"].append(toks)
        if all(len(ln) == 0 for ln in lines):     # baris kosong
            ent["blank_t"] = on[0]
        out.append(ent)
    return out


if __name__ == "__main__":
    data = dict(meta=dict(title="miss_you.ts", bpm=105, beat_phase=0.26, duration=43.6),
                entries=build())
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lyrics.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("ditulis:", os.path.abspath(path))
