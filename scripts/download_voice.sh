#!/usr/bin/env sh
# Download a Piper voice into data/voices. Usage: ./scripts/download_voice.sh [voice]
# Browse voices at https://huggingface.co/rhasspy/piper-voices
set -e
VOICE="${1:-en_US-amy-medium}"

LANG_DIR=$(echo "$VOICE" | cut -c1-2)          # en
COUNTRY=$(echo "$VOICE" | cut -d- -f1)          # en_US
SPEAKER=$(echo "$VOICE" | cut -d- -f2)          # amy
QUALITY=$(echo "$VOICE" | cut -d- -f3)          # medium

BASE="https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0"
URL="$BASE/$LANG_DIR/$COUNTRY/$SPEAKER/$QUALITY/$VOICE.onnx"

DIR="$(dirname "$0")/../data/voices"
mkdir -p "$DIR"

echo "Downloading $VOICE..."
curl -L --fail -o "$DIR/$VOICE.onnx" "$URL"
curl -L --fail -o "$DIR/$VOICE.onnx.json" "$URL.json"
echo "Saved to $DIR/$VOICE.onnx"
