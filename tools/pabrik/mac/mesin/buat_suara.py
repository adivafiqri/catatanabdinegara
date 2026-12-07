"""
Buat suara narasi (Ardi, gratis via edge-tts) lalu gabungkan ke video.

Cara pakai (sekali saja di laptop yang terhubung internet):
    pip install edge-tts imageio-ffmpeg
    python buat_suara.py

Hasil: episode1-cepat-FINAL.mp4 di folder yang sama.
"""
import asyncio, json, os, re, subprocess, sys
KEY = None

FOLDER = os.environ.get("JOB_DIR") or os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.join(FOLDER, "episode1-cepat-tanpa-suara.mp4")
HASIL = os.path.join(FOLDER, "episode1-cepat-FINAL.mp4")
TMP = os.path.join(FOLDER, "_suara_sementara")
# ===== ELEVENLABS (dipakai kalau file elevenlabs-api-key.txt berisi API key) =====
ELEVEN_KEY_FILE = os.environ.get("ELEVEN_KEY_FILE") or os.path.join(FOLDER, "elevenlabs-api-key.txt")
ELEVEN_VOICE_ID = "QC3gSHMyKh8m20lGyUNZ"              # tempel Voice ID dari ElevenLabs di sini
ELEVEN_MODEL = "eleven_v3"
ELEVEN_SETTINGS = {"stability": 0.5, "similarity_boost": 0.8}
# ===== GEMINI TTS (dipakai bila file gemini-api-key.txt ada; gratis di free tier) =====
GEMINI_KEY_FILE = os.environ.get("GEMINI_KEY_FILE") or os.path.join(os.path.dirname(os.path.dirname(FOLDER.rstrip("/"))), "gemini-api-key.txt")
GEMINI_MODELS = ["gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"]   # dicoba berurutan
GEMINI_VOICE = os.environ.get("GEMINI_VOICE") or "Puck"   # suara pria ceria; alternatif: Charon, Fenrir, Orus, Sadaltager
GEMINI_GAYA = ("Bacakan teks berikut dalam bahasa Indonesia sebagai narator video Reels edukasi: "
               "energik, ramah, jelas, tempo cepat tapi tidak terburu-buru. Bacakan persis teksnya saja:")
# ===== EDGE-TTS (cadangan gratis) =====
SUARA = "id-ID-ArdiNeural"      # ganti ke "id-ID-GadisNeural" untuk suara wanita
KECEPATAN = "+25%"              # tempo Reels; coba "+20%" atau "+30%"
JEDA_AWAL = 0.05                # detik sebelum narasi mulai di tiap adegan
PAKAI_SFX_MUSIK = True          # False = hanya suara narasi
VOL_SUARA = 1.6                 # keras-pelan narasi
VOL_SFX = 0.8                   # keras-pelan efek suara
VOL_MUSIK = 0.30                # keras-pelan musik latar
BATAS_PERCEPAT = 1.40           # paling cepat 1,40x kalau narasi kepanjangan

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG = "ffmpeg"


def run(args):
    r = subprocess.run([FFMPEG, "-hide_banner", "-y"] + args, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:])
        sys.exit("Gagal menjalankan ffmpeg.")
    return r


def durasi(path):
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", path], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def eleven_key():
    for p in (ELEVEN_KEY_FILE, os.path.join(os.path.dirname(FOLDER), "episode1-cepat", "elevenlabs-api-key.txt")):
        try:
            k = open(p, encoding="utf-8").read().strip()
            if len(k) > 20:
                return k
        except OSError:
            pass
    return None


def tts_eleven(teks, path, key):
    import urllib.request, urllib.error
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE_ID}?output_format=mp3_44100_128"
    body = json.dumps({"text": teks, "model_id": ELEVEN_MODEL, "voice_settings": ELEVEN_SETTINGS}).encode()
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as f:
            f.write(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs menolak permintaan ({e.code}): {e.read().decode(errors='ignore')[:300]}")


def gemini_key():
    try:
        k = open(GEMINI_KEY_FILE, encoding="utf-8").read().strip()
        return k if len(k) > 20 else None
    except OSError:
        return None


def tts_gemini(teks, key, out_mp3):
    """Satu narasi utuh lewat Gemini TTS (generateContent, keluaran PCM 24 kHz mono 16-bit) -> mp3."""
    import base64, urllib.request, urllib.error
    teks = re.sub(r"\[[^\]]*\]\s*", "", teks)            # buang tag emosi gaya ElevenLabs, mis. [excited]
    body = {"contents": [{"parts": [{"text": f"{GEMINI_GAYA}\n\n{teks}"}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI_VOICE}}}}}
    terakhir = ""
    for model in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"x-goog-api-key": key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                data = json.loads(r.read())
            part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = os.path.join(os.path.dirname(out_mp3), "_gemini.pcm")
            open(pcm, "wb").write(base64.b64decode(part["data"]))
            rate = re.search(r"rate=(\d+)", part.get("mimeType", "")) 
            run(["-f", "s16le", "-ar", rate.group(1) if rate else "24000", "-ac", "1", "-i", pcm,
                 "-codec:a", "libmp3lame", "-b:a", "128k", out_mp3])
            os.remove(pcm)
            print(f"Mesin suara: Gemini ({model}, suara {GEMINI_VOICE})")
            return model
        except (urllib.error.HTTPError, KeyError, IndexError) as e:
            terakhir = e.read().decode(errors="ignore")[:300] if hasattr(e, "read") else repr(e)
            print(f"{model} gagal: {terakhir}", flush=True)
    sys.exit(f"Gemini TTS gagal di semua model: {terakhir}")


async def tts(teks, path, rate=None, pitch="+0Hz", volume="+0%"):
    import edge_tts
    await edge_tts.Communicate(teks, SUARA, rate=rate or KECEPATAN, pitch=pitch, volume=volume).save(path)


def main():
    if not os.path.exists(VIDEO) and not ({"--narasi-utuh", "--suara-saja"} & set(sys.argv)):
        sys.exit(f"Video tidak ditemukan: {VIDEO}")
    naskah = json.load(open(os.path.join(FOLDER, "naskah.json"), encoding="utf-8"))
    os.makedirs(TMP, exist_ok=True)
    global KEY
    KEY = eleven_key()
    if KEY and ELEVEN_VOICE_ID:
        print("Mesin suara: ElevenLabs")
    else:
        print("Mesin suara: edge-tts (Ardi) — isi API key & Voice ID untuk memakai ElevenLabs")
    potongan = []
    if "--narasi-utuh" in sys.argv:
        import base64, urllib.request, urllib.error
        gk = gemini_key()
        if gk:   # Gemini didahulukan bila key-nya ada
            out = os.path.join(FOLDER, "suara-elevenlabs"); os.makedirs(out, exist_ok=True)   # nama folder dipertahankan agar pabrik tidak berubah
            teks = " ".join(a.get("ucapan", a["narasi"]) for a in naskah["adegan"])
            model = tts_gemini(teks, gk, os.path.join(out, "narasi-utuh.mp3"))
            json.dump({"teks": teks, "alignment": None, "mesin": f"gemini:{model}:{GEMINI_VOICE}"},
                      open(os.path.join(out, "narasi-utuh-waktu.json"), "w"), ensure_ascii=False)
            print(f"\nSelesai. Narasi tersimpan di: {out}")
            return
        if not (KEY and ELEVEN_VOICE_ID):
            sys.exit("API key / Voice ID ElevenLabs belum diisi.")
        out = os.path.join(FOLDER, "suara-elevenlabs"); os.makedirs(out, exist_ok=True)
        teks = " ".join(a.get("ucapan", a["narasi"]) for a in naskah["adegan"])
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE_ID}/with-timestamps?output_format=mp3_44100_128"
        body = json.dumps({"text": teks, "model_id": ELEVEN_MODEL, "voice_settings": ELEVEN_SETTINGS}).encode()
        req = urllib.request.Request(url, data=body, method="POST",
                                     headers={"xi-api-key": KEY, "Content-Type": "application/json"})
        print("Membuat narasi utuh (satu tarikan)...", flush=True)
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read())
        except urllib.error.HTTPError as e:
            sys.exit(f"ElevenLabs menolak permintaan ({e.code}): {e.read().decode(errors='ignore')[:300]}")
        open(os.path.join(out, "narasi-utuh.mp3"), "wb").write(base64.b64decode(data["audio_base64"]))
        json.dump({"teks": teks, "alignment": data.get("alignment")},
                  open(os.path.join(out, "narasi-utuh-waktu.json"), "w"), ensure_ascii=False)
        print(f"\nSelesai. Narasi tersimpan di: {out}")
        return
    if "--suara-saja" in sys.argv:
        out = os.path.join(FOLDER, "suara-elevenlabs"); os.makedirs(out, exist_ok=True)
        for a in naskah["adegan"]:
            p = os.path.join(out, f"adegan{a['id']:02d}.mp3")
            print(f"[{a['id']}] membuat suara...", flush=True)
            if KEY and ELEVEN_VOICE_ID: tts_eleven(a["narasi"], p, KEY)
            else: asyncio.run(tts(a["narasi"], p, a.get("kecepatan"), a.get("nada", "+0Hz"), a.get("volume", "+0%")))
        print(f"\nSelesai. Suara tersimpan di: {out}")
        return
    for a in naskah["adegan"]:
        i, slot = a["id"], float(a["durasi"])
        mp3 = os.path.join(TMP, f"adegan{i}.mp3")
        wav = os.path.join(TMP, f"adegan{i}.wav")
        print(f"[{i}] membuat suara...", end=" ", flush=True)
        if KEY and ELEVEN_VOICE_ID:
            tts_eleven(a["narasi"], mp3, KEY)
        else:
            asyncio.run(tts(a["narasi"], mp3, a.get("kecepatan"), a.get("nada", "+0Hz"), a.get("volume", "+0%")))
        d = durasi(mp3)
        ruang = slot - JEDA_AWAL - 0.05
        tempo = 1.0
        if d > ruang:
            tempo = min(d / ruang, BATAS_PERCEPAT)
        filt = f"atempo={tempo:.3f}," if tempo > 1.0 else ""
        ms = int(JEDA_AWAL * 1000)
        filt += f"adelay={ms}|{ms},apad,atrim=0:{slot}"
        run(["-i", mp3, "-af", filt, "-ar", "48000", "-ac", "2", wav])
        catatan = f" (dipercepat {tempo:.2f}x)" if tempo > 1.0 else ""
        if d / tempo > ruang + 0.05:
            catatan += "  PERINGATAN: narasi masih terlalu panjang, pertimbangkan memendekkan teks"
        print(f"{d:.1f} dtk{catatan}")
        potongan.append(wav)

    daftar = os.path.join(TMP, "daftar.txt")
    with open(daftar, "w", encoding="utf-8") as f:
        for p in potongan:
            f.write(f"file '{p}'\n".replace("\\", "/"))
    suara_lengkap = os.path.join(TMP, "suara_lengkap.wav")
    run(["-f", "concat", "-safe", "0", "-i", daftar, "-c", "copy", suara_lengkap])
    sfx = os.path.join(FOLDER, "sfx-track.wav")
    musik = os.path.join(FOLDER, "musik-latar.wav")
    if PAKAI_SFX_MUSIK and os.path.exists(sfx) and os.path.exists(musik):
        print("Mencampur suara + efek suara + musik latar...")
        filt = (f"[1:a]volume={VOL_SUARA},asplit=2[v][vk];[2:a]volume={VOL_SFX}[s];[3:a]volume={VOL_MUSIK}[m];"
                "[m][vk]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=250[md];"
                "[v][s][md]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.95[a]")
        run(["-i", VIDEO, "-i", suara_lengkap, "-i", sfx, "-i", musik, "-filter_complex", filt,
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-shortest", "-movflags", "+faststart", HASIL])
    else:
        run(["-i", VIDEO, "-i", suara_lengkap, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", HASIL])
    import shutil
    shutil.rmtree(TMP, ignore_errors=True)   # bersihkan file sementara
    print(f"\nSelesai! Video final: {HASIL}")


if __name__ == "__main__":
    main()
