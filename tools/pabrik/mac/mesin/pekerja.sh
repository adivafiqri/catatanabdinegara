#!/bin/bash
# Pekerja suara otomatis: memproses setiap folder di antrian yang punya naskah.json tapi belum punya narasi.
BASE="$HOME/Movies/pabrik-konten"
PY="$HOME/.venv-video-claude/bin/python"
LOG="$BASE/mesin/log.txt"
for d in "$BASE"/antrian/*/; do
  [ -f "$d/naskah.json" ] || continue
  [ -f "$d/suara-elevenlabs/narasi-utuh.mp3" ] && continue
  [ -f "$d/.sedang-diproses" ] && continue
  touch "$d/.sedang-diproses"
  echo "$(date '+%F %T') mulai: $d" >> "$LOG"
  if JOB_DIR="$d" ELEVEN_KEY_FILE="$BASE/elevenlabs-api-key.txt" GEMINI_KEY_FILE="$BASE/gemini-api-key.txt" "$PY" "$BASE/mesin/buat_suara.py" --narasi-utuh >> "$LOG" 2>&1; then
    echo "$(date '+%F %T') selesai: $d" >> "$LOG"
  else
    echo "$(date '+%F %T') GAGAL: $d" >> "$LOG"; touch "$d/.gagal"
  fi
  mv "$d/.sedang-diproses" "$d/.sudah-diproses" 2>/dev/null
done
