# Pekerja suara (Mac)

Salinan skrip yang berjalan di Mac pemilik, di `~/Movies/pabrik-konten/`. **API key tidak ada di sini** dan jangan pernah dimasukkan ke repo.

Pasang ulang di Mac:
1. Salin isi folder ini ke `~/Movies/pabrik-konten/`, sehingga ada `mesin/pekerja.sh`, `mesin/buat_suara.py`, dan `PASANG-SEKALI.command`.
2. Pemilik membuat sendiri file `~/Movies/pabrik-konten/elevenlabs-api-key.txt` yang berisi API key ElevenLabs.
3. Pemilik klik dua kali `PASANG-SEKALI.command`. Perintah ini membuat venv, lalu memasang LaunchAgent `com.catatanabdinegara.pekerjasuara` yang mengecek folder `antrian/` setiap 60 detik.

Cara kerja: setiap folder `antrian/<key>/` yang berisi `naskah.json` tetapi belum punya `suara-elevenlabs/narasi-utuh.mp3` akan diproses sekali. Seluruh `ucapan` dari semua adegan digabung menjadi satu narasi utuh, lalu dikirim ke ElevenLabs:
- endpoint `/with-timestamps`
- voice `QC3gSHMyKh8m20lGyUNZ`
- model `eleven_v3`
- `stability` 0.5, `similarity_boost` 0.8

Hasilnya `narasi-utuh.mp3` dan `narasi-utuh-waktu.json` (alignment per karakter). Folder yang sudah diproses diberi tanda `.sudah-diproses` dan tidak diproses ulang. Untuk menyuarakan ulang, pakai nama folder baru, misalnya `<key>-v2`. Log ada di `mesin/log.txt`.

## Mesin suara: Gemini (gratis) atau ElevenLabs

- **Gemini TTS didahulukan** bila file `~/Movies/pabrik-konten/gemini-api-key.txt` ada. Pemilik membuat key-nya sendiri di https://aistudio.google.com/apikey.
  - Model dicoba berurutan: `gemini-3.1-flash-tts-preview`, lalu `gemini-2.5-flash-preview-tts` (keduanya gratis di free tier).
  - Suara bawaan: `Puck`. Bisa diganti lewat variabel lingkungan `GEMINI_VOICE`, misalnya `Charon`, `Fenrir`, `Orus`, atau `Sadaltager`.
  - Tag emosi `[..]` di `ucapan` dibuang. Gaya baca diatur oleh prompt `GEMINI_GAYA`.
  - Keluaran PCM 24 kHz diubah menjadi `narasi-utuh.mp3`, sedangkan `narasi-utuh-waktu.json` diisi `alignment: null`. Pabrik tetap sinkron karena menyelaraskan teks dari jeda bicara di mp3, bukan dari data waktu.
- **Bila file key Gemini tidak ada**, worker memakai ElevenLabs seperti sebelumnya.
- Jangan pernah membaca, menampilkan, atau meminta isi file key mana pun.
