#!/usr/bin/env python3
import argparse, sys
from contract import load, validate_manifest, validate_database, verify_archive
p=argparse.ArgumentParser(); p.add_argument("manifest"); p.add_argument("archive"); p.add_argument("--database"); p.add_argument("--historic-digest-file"); p.add_argument("--previous")
a=p.parse_args()
try:
 m=validate_manifest(load(a.manifest),load(a.previous) if a.previous else None)
 verify_archive(a.archive,m["assetSha256"],m["databaseSha256"])
 if a.database: validate_database(a.database,a.historic_digest_file)
 print("release: PASS")
except Exception as e: print(f"release: FAIL: {e}",file=sys.stderr); raise SystemExit(1)
