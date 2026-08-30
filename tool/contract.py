#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json, sqlite3, urllib.parse, zipfile
from pathlib import Path

REPO = "HiamsSoftware/TowerGrabber-Dove-Data"
PREFIX = f"https://github.com/{REPO}/releases/download/"
SHA = set("0123456789abcdef")
BASE_FIELDS = {"formatVersion","status","combinedDatasetVersion","doveSnapshotDate","doveSnapshotVersion","doveSourceSha256","historicDatasetVersion","historicDatasetStatus","historicApprovedAtUtc","historicSourceSha256","schemaVersion","assetUrl","assetFileName","assetSizeBytes","assetSha256","databaseSha256","minimumAppVersion","publishedAtUtc"}
REQUIRED_TABLES = {"ref_database_meta","ref_snapshot","ref_tower","ref_tower_version","ref_ring","ref_ring_version","ref_bell","ref_bell_version","ref_ring_bell_membership","ref_ring_incarnation","ref_ring_event"}
REQUIRED_COLUMNS = {
 "ref_database_meta":{"id","schema_version","current_snapshot_seq","source_adapter_version"},
 "ref_snapshot":{"snapshot_seq","snapshot_id"}, "ref_tower":{"tower_pk"},
 "ref_tower_version":{"tower_pk","valid_from_seq","valid_to_seq"},
 "ref_ring":{"ring_pk","tower_pk"}, "ref_ring_version":{"ring_pk","valid_from_seq","valid_to_seq","ring_type","bell_count"},
 "ref_bell":{"bell_pk"}, "ref_bell_version":{"bell_pk","valid_from_seq","valid_to_seq"},
 "ref_ring_bell_membership":{"ring_pk","bell_pk","valid_from_seq","valid_to_seq"},
 "ref_ring_incarnation":{"incarnation_pk","ring_pk"}, "ref_ring_event":{"event_pk","event_type"},
}

def sha256(path):
 d=hashlib.sha256()
 with Path(path).open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""): d.update(b)
 return d.hexdigest()

def valid_sha(v): return isinstance(v,str) and len(v)==64 and set(v)<=SHA
def load(path): return json.loads(Path(path).read_text(encoding="utf-8"))

def validate_manifest(m, previous=None):
 if not isinstance(m,dict): raise ValueError("manifest must be an object")
 missing=BASE_FIELDS-set(m)
 if missing: raise ValueError("missing required fields: "+", ".join(sorted(missing)))
 if m["formatVersion"]!=2: raise ValueError("formatVersion must be 2")
 if m["status"] not in {"not-yet-published","available"}: raise ValueError("invalid status")
 if not isinstance(m["schemaVersion"],int) or m["schemaVersion"]<1: raise ValueError("invalid schemaVersion")
 if not isinstance(m["minimumAppVersion"],str) or not m["minimumAppVersion"].strip(): raise ValueError("invalid minimumAppVersion")
 if m["status"]=="not-yet-published":
  for k in BASE_FIELDS-{"formatVersion","status","schemaVersion","minimumAppVersion"}:
   if m[k] is not None: raise ValueError(f"{k} must be null before publication")
 else:
  for k in ["combinedDatasetVersion","doveSnapshotDate","doveSnapshotVersion","historicDatasetVersion","historicApprovedAtUtc","assetFileName","publishedAtUtc"]:
   if not isinstance(m[k],str) or not m[k].strip(): raise ValueError(f"invalid {k}")
  if m["historicDatasetStatus"] not in {"experimental"}: raise ValueError("invalid historicDatasetStatus")
  for k in ["doveSourceSha256","historicSourceSha256","assetSha256","databaseSha256"]:
   if not valid_sha(m[k]): raise ValueError(f"invalid {k}")
  if not isinstance(m["assetSizeBytes"],int) or m["assetSizeBytes"]<=0: raise ValueError("invalid assetSizeBytes")
  url=m["assetUrl"]
  if not isinstance(url,str) or not url.startswith(PREFIX): raise ValueError("assetUrl is outside authoritative HTTPS release repository")
  if urllib.parse.unquote(urllib.parse.urlparse(url).path.rsplit("/",1)[-1])!=m["assetFileName"]: raise ValueError("assetFileName does not match URL")
 if previous and previous.get("status")=="available" and m.get("status")=="available":
  same=m["historicDatasetVersion"]==previous["historicDatasetVersion"]
  same_hash=m["historicSourceSha256"]==previous["historicSourceSha256"]
  if same != same_hash: raise ValueError("historic version/content immutability violation")
 return m

def validate_database(path, historic_digest_file=None):
 p=Path(path)
 if not p.is_file() or p.stat().st_size<=0: raise ValueError("database missing or empty")
 try:
  db=sqlite3.connect(f"file:{p}?mode=ro",uri=True)
  if db.execute("pragma integrity_check").fetchone()[0]!="ok": raise ValueError("integrity_check failed")
  if db.execute("pragma user_version").fetchone()[0]!=1: raise ValueError("unsupported schema version")
  tables={r[0] for r in db.execute("select name from sqlite_master where type='table'")}
  missing=REQUIRED_TABLES-tables
  if missing: raise ValueError("missing required table(s): "+", ".join(sorted(missing)))
  for table,want in REQUIRED_COLUMNS.items():
   got={r[1] for r in db.execute(f'pragma table_info("{table}")')}
   if want-got: raise ValueError(f"missing required columns in {table}: {sorted(want-got)}")
  current=db.execute("select current_snapshot_seq from ref_database_meta where id=1").fetchone()
  if not current or current[0] is None: raise ValueError("missing current snapshot")
  q="""select count(*) from ref_ring_version rv join ref_ring r on r.ring_pk=rv.ring_pk join ref_tower_version tv on tv.tower_pk=r.tower_pk where rv.ring_type='Full-circle ring' and rv.bell_count>=3 and rv.valid_from_seq<=? and (rv.valid_to_seq is null or rv.valid_to_seq>?) and tv.valid_from_seq<=? and (tv.valid_to_seq is null or tv.valid_to_seq>?)"""
  if db.execute(q,(current[0],)*4).fetchone()[0]<1000: raise ValueError("current Dove record count is not meaningful")
  hist=db.execute("select count(*) from ref_ring_incarnation where historical_status='FORMER'").fetchone()[0]
  if hist<1: raise ValueError("historic record count is not meaningful")
  rows=[]
  for table in ("ref_ring_incarnation","ref_ring_event"):
   cols=[r[1] for r in db.execute(f'pragma table_info("{table}")')]
   order=", ".join('"'+c.replace('"','""')+'"' for c in cols)
   rows.extend(json.dumps([table,*r],separators=(",",":"),default=str) for r in db.execute(f'select * from "{table}" order by {order}'))
  digest=hashlib.sha256(("\n".join(rows)+"\n").encode()).hexdigest()
  if historic_digest_file and Path(historic_digest_file).read_text().strip()!=digest: raise ValueError("historic-output mismatch")
  return {"historicCount":hist,"historicOutputSha256":digest,"currentCount":db.execute(q,(current[0],)*4).fetchone()[0]}
 except sqlite3.Error as e: raise ValueError(f"SQLite open/query failed: {e}") from e
 finally:
  if 'db' in locals(): db.close()

def verify_archive(path, expected_asset_sha=None, expected_db_sha=None):
 p=Path(path)
 if expected_asset_sha and sha256(p)!=expected_asset_sha: raise ValueError("archive checksum mismatch")
 with zipfile.ZipFile(p) as z:
  if z.testzip(): raise ValueError("corrupt ZIP")
  if z.namelist()!=["tower_reference.sqlite"]: raise ValueError("archive must contain exactly tower_reference.sqlite")
  digest=hashlib.sha256(z.read("tower_reference.sqlite")).hexdigest()
  if expected_db_sha and digest!=expected_db_sha: raise ValueError("database checksum mismatch")
 return digest
