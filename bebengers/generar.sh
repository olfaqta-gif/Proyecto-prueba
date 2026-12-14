#!/usr/bin/env bash
# Genera bebengers.mp4: graba la animación cuadro por cuadro, crea el sonido y los junta.
# Uso: bash generar.sh            (desde la carpeta bebengers/)
set -euo pipefail
cd "$(dirname "$0")"
DUR=$(python3 -c "import json,re;print(json.loads(re.search(r'=\s*(\{.*\})\s*;',open('config.js',encoding='utf-8').read(),re.S).group(1))['tiempos']['fin'])")
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

echo "1/3 Grabando la animación ($DUR s)…"
node ../agente-contenido/render.cjs index.html full "$TMP/cuadros" "$DUR" "" 1920 1080

echo "2/3 Creando el sonido…"
python3 sonido.py config.js "$TMP/audio.wav"

echo "3/3 Uniendo video y sonido…"
ffmpeg -v error -y -framerate 30 -i "$TMP/cuadros/f_%04d.jpg" -i "$TMP/audio.wav" \
  -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -c:a aac -b:a 256k -shortest \
  -movflags +faststart bebengers.mp4
echo "Listo: $(pwd)/bebengers.mp4"
