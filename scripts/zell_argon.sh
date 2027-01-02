#!/bin/bash
# Reads the Zell volumes of the 19th century (FA 29/274.2-275.6) with gemini-4-argon. Billed: usage: zell_argon.sh <budget $> [page key ...]
# Finished pages are skipped, so it can be restarted. Needs ~/Downloads/luzern/_arbeit_zell/seiten.json and a Python with PIL in $PY.
set -e; cd "$(dirname "$0")/.."
export GEMINI_API_KEY="$(cd ~/Repos/ea_print && .venv/bin/python -c 'from ea_print.ocr import gemini_key; print(gemini_key())')"
AUFLOESUNG=ultra_high MAXTOKENS=16000 PARALLEL=6 exec "${PY:-python3}" scripts/lies_gemini.py ~/Downloads/luzern/_arbeit_zell/seiten.json readings/zell/argon/zell_19jh.jsonl "$@"
