#!/bin/bash
# readings -> site/data, with tests. $1: checkout of Vernetzte Schweiz, $2: of Vernetzte Vormoderne
set -eo pipefail; cd "$(dirname "$0")/.."
python3 scripts/normalize.py; python3 scripts/build_data.py | tail -2; python3 scripts/genealogie.py | cut -c1-300; python3 scripts/link_vs.py "$1" | tail -3; python3 scripts/orte.py; python3 scripts/link_gericht.py "$2" luthern; python3 scripts/finish.py; python3 tests/test_data.py
