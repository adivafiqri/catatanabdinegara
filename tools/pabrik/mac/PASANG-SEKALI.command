#!/bin/bash
# Jalankan SEKALI. Memasang pekerja suara otomatis yang mengecek folder antrian tiap 1 menit.
BASE="$HOME/Movies/pabrik-konten"
VENV="$HOME/.venv-video-claude"
echo "=== Menyiapkan Python ==="
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet edge-tts imageio-ffmpeg
echo "=== Memindahkan API key ElevenLabs ke pabrik-konten ==="
if [ ! -s "$BASE/elevenlabs-api-key.txt" ] && [ -s "$HOME/Movies/episode1-cepat/elevenlabs-api-key.txt" ]; then
  mv "$HOME/Movies/episode1-cepat/elevenlabs-api-key.txt" "$BASE/elevenlabs-api-key.txt"
fi
chmod 600 "$BASE/elevenlabs-api-key.txt" 2>/dev/null
PL="$HOME/Library/LaunchAgents/com.catatanabdinegara.pekerjasuara.plist"
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PL" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.catatanabdinegara.pekerjasuara</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$BASE/mesin/pekerja.sh</string></array>
  <key>StartInterval</key><integer>60</integer>
  <key>RunAtLoad</key><true/>
</dict></plist>
PLIST
launchctl unload "$PL" 2>/dev/null
launchctl load "$PL" && echo "=== Pekerja suara aktif. Tidak perlu klik apa-apa lagi. ===" || echo "Gagal memasang pekerja."
echo "(Untuk mematikan: launchctl unload $PL)"
read -p "Tekan Enter untuk menutup."
