#!/usr/bin/env bash
# Downloads the official Logisim-Evolution 5.0.0 release used to verify CHRONOS.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p logisim
curl -sSL -o logisim/logisim-evolution-5.0.0-all.jar \
  https://github.com/logisim-evolution/logisim-evolution/releases/download/v5.0.0/logisim-evolution-5.0.0-all.jar
echo "saved tools/logisim/logisim-evolution-5.0.0-all.jar"
