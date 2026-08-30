#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, shutil, subprocess, tempfile, urllib.request, zipfile
from datetime import datetime, timezone
from pathlib import Path
from contract import PREFIX, load, sha256, validate_database, validate_manifest, verify_archive

def run(*args): subprocess.run(args,check=True)
def main():
 p=argparse.ArgumentParser()
 for name in ["database","historic-source","historic-digest-file","dove-snapshot-date","dove-version","dove-source","historic-version","historic-approved-at","combined-version","minimum-app-version"]: p.add_argument("--"+name,required=True)
 p.add_argument("--execute",action="store_true"); a=p.parse_args(); root=Path(__file__).resolve().parents[1]; old=load(root/"manifest.json")
 db=Path(a.database).resolve(); info=validate_database(db,a.historic_digest_file)
 tag=f"dove-{a.dove_snapshot_date}-historic-{a.historic_version}"; name=f"tower_reference-{a.dove_version}-{a.historic_version}.zip"
 with tempfile.TemporaryDirectory(prefix="tower-grabber-publish-") as td:
  asset=Path(td)/name
  zi=zipfile.ZipInfo("tower_reference.sqlite",(1980,1,1,0,0,0)); zi.compress_type=zipfile.ZIP_DEFLATED; zi.external_attr=0o100644<<16
  with zipfile.ZipFile(asset,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z: z.writestr(zi,db.read_bytes())
  dbhash=sha256(db); verify_archive(asset,expected_db_sha=dbhash)
  now=datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
  m={"formatVersion":2,"status":"available","combinedDatasetVersion":a.combined_version,"doveSnapshotDate":a.dove_snapshot_date,"doveSnapshotVersion":a.dove_version,"doveSourceSha256":sha256(a.dove_source),"historicDatasetVersion":a.historic_version,"historicDatasetStatus":"experimental","historicApprovedAtUtc":a.historic_approved_at,"historicSourceSha256":sha256(a.historic_source),"schemaVersion":1,"assetUrl":PREFIX+tag+"/"+name,"assetFileName":name,"assetSizeBytes":asset.stat().st_size,"assetSha256":sha256(asset),"databaseSha256":dbhash,"minimumAppVersion":a.minimum_app_version,"publishedAtUtc":now,"historicOutputSha256":info["historicOutputSha256"]}
  validate_manifest(m,old)
  staged=Path(td)/"manifest.json"; staged.write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
  if not a.execute: print(f"validated staging asset: {asset}\nmanifest remains unchanged (dry run)"); return
  run("gh","release","create",tag,str(asset),"--repo","HiamsSoftware/TowerGrabber-Dove-Data","--title",tag,"--notes","Complete validated Tower Grabber reference database")
  with urllib.request.urlopen(m["assetUrl"],timeout=30) as response:
   if response.status!=200: raise RuntimeError("release asset is not public")
  shutil.copyfile(staged,root/"manifest.json")
  run("python3",str(root/"tool/verify_manifest.py"),str(root/"manifest.json"))
  run("git","-C",str(root),"add","README.md","manifest.json","authority","documentation","schema","tests","tool"); run("git","-C",str(root),"commit","-m","Publish initial Tower Grabber reference dataset"); run("git","-C",str(root),"push","origin","main")
if __name__=="__main__": main()
