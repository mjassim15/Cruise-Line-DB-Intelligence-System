#!/usr/bin/env bash
set -euo pipefail
python3 scripts/generate_synthetic_data.py --mode full --output data/local/full
python3 scripts/generate_synthetic_data.py --mode sample --output data/sample
bash scripts/create_and_load_local_database.sh
