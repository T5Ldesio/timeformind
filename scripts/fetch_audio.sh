#!/usr/bin/env bash
# Download the audio track of a URL into Time for mind's data directory.
#
# DISCLAIMER: This script is a thin convenience wrapper around yt-dlp. Time for
# mind does not host, distribute or endorse any third-party content. You are
# solely responsible for making sure you have the right to download and use the
# content you fetch, and that doing so complies with the terms of service of the
# source platform and with copyright law in your jurisdiction.
#
# Usage: scripts/fetch_audio.sh <URL>
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "usage: $0 <URL>" >&2
  exit 2
fi
URL="$1"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/time-for-mind"
VENV="$DATA/.yt-dlp-venv"

cat >&2 <<'NOTICE'
Notice: you are responsible for ensuring you have the right to download and use
this content, in accordance with the source's terms of service and applicable
copyright law. Time for mind does not distribute any media.

NOTICE

mkdir -p "$DATA"
if [ ! -x "$VENV/bin/yt-dlp" ]; then
  echo "Creating a private yt-dlp environment in $VENV ..."
  /usr/bin/python3 -m venv "$VENV"
fi
# Debian's packaged yt-dlp is usually too old for current YouTube changes.
"$VENV/bin/pip" install -q -U yt-dlp

# YouTube needs a JavaScript runtime to solve its signatures (deno or node).
JS_ARGS=()
if command -v deno >/dev/null; then
  JS_ARGS=(--remote-components ejs:github)
elif command -v node >/dev/null; then
  JS_ARGS=(--js-runtimes "node:$(command -v node)" --remote-components ejs:github)
else
  echo "Warning: neither deno nor node was found; the download may fail (HTTP 403)." >&2
fi

rm -f "$DATA"/music.*
"$VENV/bin/yt-dlp" "${JS_ARGS[@]}" -f bestaudio -x --audio-format opus \
  -o "$DATA/music.%(ext)s" "$URL"

echo "Done:"; ls -lh "$DATA"/music.*
