#!/usr/bin/env python3
import argparse, sys
from contract import load, validate_manifest
p=argparse.ArgumentParser(); p.add_argument("manifest"); p.add_argument("--previous")
a=p.parse_args()
try: validate_manifest(load(a.manifest), load(a.previous) if a.previous else None); print("manifest: PASS")
except Exception as e: print(f"manifest: FAIL: {e}",file=sys.stderr); raise SystemExit(1)
