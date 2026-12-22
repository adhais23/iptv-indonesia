#!/usr/bin/env python3
"""Generator playlist IPTV Indonesia FTA/publik.

Metode diadaptasi dari repo referensi (struktur saja, bukan isi bajakan):
- iptv-org/iptv            : playlist per negara (countries/id.m3u), tvg-id/logo/group
- nonton2020dirumah-gif/indoiptv : kurasi FTA publik Indonesia, cek harian
- aditamaput/aptron-iptv-engine  : validasi reachability + manifest HLS sebelum publish
- dhasap/dhanytv           : referensi pengelompokan kategori saja
  (varian DASH/DRM/ClearKey-nya TIDAK dipakai)

Batasan keras:
- Tidak bypass DRM/paywall/login/geo; tidak ekstrak ClearKey/token.
- Saluran komersial terkunci yang sumbernya restream tidak resmi
  (IP mentah / domain pihak ketiga) dibuang: RCTI, MNCTV, GTV, iNews,
  SCTV, Indosiar, Moji, Mentari, ANTV, MDTV, VTV, AXN, Nickelodeon, dll.
- Yang lolos hanya stream publik dari domain resmi/penyiar atau FTA lokal.
"""
import concurrent.futures, gzip, re, sys, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).parent
SOURCES = [
    ("indoiptv", "https://raw.githubusercontent.com/nonton2020dirumah-gif/indoiptv/main/playlist.m3u"),
    ("iptv-org-id", "https://iptv-org.github.io/iptv/countries/id.m3u"),
]
OUT = Path.home() / "workspace/your_files/iptv-indonesia-lengkap.m3u"
REPORT = ROOT / "REPORT.md"

# Saluran terkunci: hanya boleh masuk bila URL dari domain resmi grupnya.
LOCKED = {
    "rcti": ("rctiplus.com", "mncvision.id", "visionplus.id"),
    "mnctv": ("rctiplus.com", "visionplus.id"),
    "gtv": ("rctiplus.com", "visionplus.id"),
    "inews": ("rctiplus.com", "visionplus.id"),
    "sctv": ("vidio.com", "emtek"),
    "indosiar": ("vidio.com", "emtek"),
    "moji": ("vidio.com", "emtek"),
    "mentari": ("vidio.com", "emtek"),
    "antv": ("antvklik.com", "vivagroup"),
    "tvone": ("tvonenews.com", "vivagroup"),
    "mdtv": ("mdtv.co.id", "netmedia"),
    "vtv": ("vtv.co.id", "vivagroup"),
    "axn": ("axn-asia.com",),
    "nickelodeon": ("nick.com",),
    "kompas tv": ("kompas.tv", "kgmedia"),
    "jak tv": ("jak-tv.com",),
    "trans tv": ("cnbcindonesia.com", "transmedia", "detik.com"),
    "trans7": ("cnbcindonesia.com", "transmedia", "detik.com"),
    "cnn indonesia": ("detik.com", "cnnindonesia.com"),
    "cnbc indonesia": ("detik.com", "cnbcindonesia.com"),
    "metro tv": ("medcom.id", "metrotvnews.com"),
    "beritasatu": ("beritasatu.com", "bpmedialive.com"),
    "btv": ("btv.id", "tenbytecdn.com", "b-universe"),
}
# Pay-TV / bukan FTA Indonesia
DROP_ALWAYS = ("biznet", "dens ", "my cinema", "my family", "galaxy premium",
               "music information", "my kidz", "kids tv", "u channel", "i am channel")

RELIGI = ("tv mu", "tv9", "tv 9", "mqtv", "ahsan", "madani", "al-bahjah", "al-iman",
          "al wafa", "nabawi", "rodja", "salam tv", "surau", "dhamma", "fajar tv",
          "ashil", "ashiil", "dmi tv", "puja tv", "daai", "channel jowo")
BERITA = ("btv", "beritasatu", "cnn", "cnbc", "metro", "tvone", "kompas", "garuda tv",
          "rri", "tvr parlemen", "jawa pos", "radar", "lingkar", "banten tv")
OLAHRAGA = ("sport",)
NASIONAL = ("tvri nasional", "tvri hd", "tvri world", "nusantara tv", "magna",
            "the indonesia channel", "trans tv", "trans7", "antv", "mdtv", "garuda tv",
            "indonesiana", "astah", "astha", "stara tv jakarta", "mbgtv", "mbg tv")

def norm(name):
    n = re.sub(r"\(.*?\)|\[.*?\]", "", name).strip().lower()
    n = n.replace("tvri hd", "tvri nasional").replace("tv 9", "tv9")
    n = re.sub(r"\s+", " ", n)
    # samakan nama daerah Inggris TVRI -> Indonesia
    for en, idn in [("north sulawesi","sulawesi utara"),("north sumatra","sumatera utara"),
                    ("west papua","papua barat"),("central java","jawa tengah"),
                    ("east java","jawa timur"),("west java","jawa barat"),
                    ("south kalimantan","kalimantan selatan"),("east kalimantan","kalimantan timur"),
                    ("west kalimantan","kalimantan barat"),("central kalimantan","kalimantan tengah"),
                    ("west nusa tenggara","ntb"),("east nusa tenggara","ntt"),
                    ("west sulawesi","sulawesi barat"),("central sulawesi","sulawesi tengah"),
                    ("south sulawesi","sulawesi selatan"),("southeast sulawesi","sulawesi tenggara"),
                    ("west sumatra","sumatera barat"),("south sumatra","sumatera selatan")]:
        n = n.replace(en, idn)
    return n

def parse(text, source):
    entries, cur = [], None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            name = line.rsplit(",", 1)[-1].strip()
            logo = re.search(r'tvg-logo="([^"]*)"', line)
            tvg = re.search(r'tvg-id="([^"]*)"', line)
            cur = {"name": name, "logo": logo.group(1) if logo else "",
                   "tvg": tvg.group(1) if tvg else "", "opts": [], "source": source}
        elif cur is not None and line.startswith("#EXTVLCOPT"):
            cur["opts"].append(line)
        elif cur is not None and line.startswith("http"):
            cur["url"] = line; entries.append(cur); cur = None
    return entries

def allowed(e):
    n, url = norm(e["name"]), e["url"].lower()
    if any(k in n for k in DROP_ALWAYS):
        return False, "pay-tv/bukan FTA"
    for key, domains in LOCKED.items():
        if n.startswith(key) or f" {key}" in f" {n}":
            if any(d in url for d in domains):
                return True, ""
            return False, f"saluran terkunci, sumber bukan domain resmi ({url.split('/')[2]})"
    return True, ""

def group(e):
    n = norm(e["name"])
    if any(k in n for k in OLAHRAGA): return "Olahraga"
    if any(k in n for k in RELIGI): return "Religi & Edukasi"
    if any(k in n for k in BERITA): return "Berita"
    if n in NASIONAL or any(n.startswith(k) for k in NASIONAL): return "Nasional"
    if n.startswith("tvri") and n not in ("tvri nasional", "tvri world"): return "TVRI Daerah"
    return "Daerah & Lokal"

def validate(e):
    req = urllib.request.Request(e["url"], headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip"})
    for opt in e["opts"]:
        if "http-referrer=" in opt:
            req.add_header("Referer", opt.split("=", 1)[1])
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            raw = r.read(8192)
            if r.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw) if len(raw) > 18 else raw
            body = raw.decode("utf-8", "ignore")
            ok = r.status == 200 and ("#EXTM3U" in body or "#EXT-X-" in body)
            return ok, f"HTTP {r.status}" + ("" if ok else " bukan manifest HLS")
    except Exception as ex:
        return False, type(ex).__name__

def validate_retry(e):
    ok, why = validate(e)
    return (ok, why) if ok else validate(e)

def main():
    all_entries, dropped = [], []
    for name, url in SOURCES:
        text = urllib.request.urlopen(url, timeout=30).read().decode("utf-8", "ignore")
        (ROOT / "sources").mkdir(exist_ok=True)
        (ROOT / "sources" / f"{name}.m3u").write_text(text)
        got = parse(text, name)
        print(f"{name}: {len(got)} channel")
        all_entries += got
    total_before = len(all_entries)

    kept = []
    for e in all_entries:
        ok, why = allowed(e)
        (kept if ok else dropped).append(e if ok else {**e, "why": why})

    with concurrent.futures.ThreadPoolExecutor(24) as ex:
        results = list(ex.map(validate_retry, kept))
    alive, dead_all = [], []
    for e, (ok, why) in zip(kept, results):
        (alive if ok else dead_all).append(e if ok else {**e, "why": why})
    # dedup per nama ternormalisasi di antara yang hidup: indoiptv didahulukan
    alive.sort(key=lambda e: (e["source"] != "indoiptv", not e["url"].startswith("https")))
    seen, live = {}, []
    for e in alive:
        k = norm(e["name"])
        if k not in seen:
            seen[k] = e; live.append(e)
    dead = [d for d in dead_all if norm(d["name"]) not in seen]
    deduped = live + dead
    print(f"total {total_before} -> lolos filter {len(kept)} -> hidup unik {len(live)}, mati unik {len(dead)}")

    order = ["Nasional", "Berita", "Olahraga", "Religi & Edukasi", "TVRI Daerah", "Daerah & Lokal"]
    live.sort(key=lambda e: (order.index(group(e)), norm(e["name"])))
    lines = ["#EXTM3U",
             "# Playlist IPTV Indonesia FTA/publik — generator lokal ~/workspace/iptv-indonesia/",
             "# Sumber: indoiptv (kurasi FTA) + iptv-org countries/id, difilter domain resmi, divalidasi HLS.",
             "# Saluran komersial terkunci (RCTI/SCTV/dll) tidak dimasukkan: stream resminya di app berbayar/login."]
    for e in live:
        clean = re.sub(r"\s*\(.*?\)\s*|\s*\[.*?\]\s*", " ", e["name"]).strip()
        lines.append(f'#EXTINF:-1 tvg-id="{e["tvg"]}" tvg-logo="{e["logo"]}" group-title="{group(e)}",{clean}')
        lines += e["opts"]
        lines.append(e["url"])
    OUT.write_text("\n".join(lines) + "\n")

    from collections import Counter
    cnt = Counter(group(e) for e in live)
    rep = [f"# Laporan generator IPTV Indonesia\n",
           f"- Channel mentah: {total_before} (indoiptv + iptv-org ID)",
           f"- Dibuang filter resmi/FTA: {len(dropped)}",
           f"- Setelah dedup: {len(deduped)}",
           f"- Hidup setelah validasi HLS: **{len(live)}** (mati: {len(dead)})",
           f"- Per grup: " + ", ".join(f"{g} {cnt[g]}" for g in order if cnt[g]),
           "\n## Dibuang (terkunci/bukan FTA)\n"]
    rep += [f"- {d['name']} — {d['why']}" for d in dropped]
    rep += ["\n## Mati saat validasi\n"] + [f"- {d['name']} — {d['why']}" for d in dead]
    REPORT.write_text("\n".join(rep) + "\n")
    print(OUT, len(live), "channel")

if __name__ == "__main__":
    main()
