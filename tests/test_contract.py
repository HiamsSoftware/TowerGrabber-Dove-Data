import copy, hashlib, json, sqlite3, subprocess, tempfile, unittest, zipfile
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"tool"))
from contract import load, sha256, validate_database, validate_manifest, verify_archive

def available():
 z="0"*64
 return {"formatVersion":2,"status":"available","combinedDatasetVersion":"D-H001","doveSnapshotDate":"2026-08-18","doveSnapshotVersion":"D","doveSourceSha256":z,"historicDatasetVersion":"H001","historicDatasetStatus":"experimental","historicApprovedAtUtc":"2026-08-30T12:00:00Z","historicSourceSha256":z,"schemaVersion":1,"assetUrl":"https://github.com/HiamsSoftware/TowerGrabber-Dove-Data/releases/download/dove-2026-08-18-historic-H001/tower_reference-D-H001.zip","assetFileName":"tower_reference-D-H001.zip","assetSizeBytes":1,"assetSha256":z,"databaseSha256":z,"minimumAppVersion":"3.4.2","publishedAtUtc":"2026-08-30T12:00:00Z"}

def database(path, omit=None, historic=True):
 db=sqlite3.connect(path)
 ddl={
 "ref_database_meta":"id integer, schema_version integer, current_snapshot_seq integer, source_adapter_version integer",
 "ref_snapshot":"snapshot_seq integer, snapshot_id text", "ref_tower":"tower_pk integer",
 "ref_tower_version":"tower_pk integer, valid_from_seq integer, valid_to_seq integer",
 "ref_ring":"ring_pk integer, tower_pk integer", "ref_ring_version":"ring_pk integer, valid_from_seq integer, valid_to_seq integer, ring_type text, bell_count integer",
 "ref_bell":"bell_pk integer", "ref_bell_version":"bell_pk integer, valid_from_seq integer, valid_to_seq integer",
 "ref_ring_bell_membership":"ring_pk integer, bell_pk integer, valid_from_seq integer, valid_to_seq integer",
 "ref_ring_incarnation":"incarnation_pk integer, ring_pk integer, historical_status text",
 "ref_ring_event":"event_pk integer, event_type text"}
 for t,cols in ddl.items():
  if t!=omit: db.execute(f"create table {t}({cols})")
 db.execute("pragma user_version=1"); db.execute("insert into ref_database_meta values(1,1,1,3)"); db.execute("insert into ref_snapshot values(1,'D')")
 db.execute("insert into ref_tower values(1)"); db.execute("insert into ref_tower_version values(1,1,null)"); db.execute("insert into ref_ring values(1,1)")
 db.executemany("insert into ref_ring_version values(1,1,null,'Full-circle ring',6)",[() for _ in range(1000)])
 if historic: db.execute("insert into ref_ring_incarnation values(1,1,'FORMER')")
 db.execute("insert into ref_ring_event values(1,'augmentation')"); db.commit(); db.close()

class ContractTest(unittest.TestCase):
 def test_not_yet_published(self): validate_manifest(load(ROOT/"manifest.json"))
 def test_available(self): validate_manifest(available())
 def test_historic_status_required(self):
  m=available(); del m["historicDatasetStatus"]
  with self.assertRaises(ValueError): validate_manifest(m)
 def test_historic_status_experimental(self): validate_manifest(available())
 def test_missing_field(self):
  m=available(); del m["assetSha256"]
  with self.assertRaises(ValueError): validate_manifest(m)
 def test_bad_sha(self):
  m=available(); m["assetSha256"]="bad"
  with self.assertRaises(ValueError): validate_manifest(m)
 def test_non_https(self):
  m=available(); m["assetUrl"]=m["assetUrl"].replace("https:","http:")
  with self.assertRaises(ValueError): validate_manifest(m)
 def test_wrong_repo(self):
  m=available(); m["assetUrl"]=m["assetUrl"].replace("HiamsSoftware","Other")
  with self.assertRaises(ValueError): validate_manifest(m)
 def test_same_version_changed_hash(self):
  old=available(); new=copy.deepcopy(old); new["historicSourceSha256"]="1"*64
  with self.assertRaisesRegex(ValueError,"immutability"): validate_manifest(new,old)
 def test_changed_version_same_hash(self):
  old=available(); new=copy.deepcopy(old); new["historicDatasetVersion"]="H2"
  with self.assertRaisesRegex(ValueError,"immutability"): validate_manifest(new,old)
 def test_corrupt_sqlite(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x"; p.write_text("bad")
   with self.assertRaises(ValueError): validate_database(p)
 def test_missing_required_table_including_bell_equivalent(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.sqlite"; database(p,omit="ref_bell")
   with self.assertRaisesRegex(ValueError,"ref_bell"): validate_database(p)
 def test_missing_historic_output(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.sqlite"; database(p,historic=False)
   with self.assertRaisesRegex(ValueError,"historic"): validate_database(p)
 def test_historic_digest_mismatch(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.sqlite"; database(p); digest=Path(d)/"digest"; digest.write_text("0"*64)
   with self.assertRaisesRegex(ValueError,"historic-output mismatch"): validate_database(p,digest)
 def test_complete_database(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.sqlite"; database(p); self.assertGreater(validate_database(p)["currentCount"],999)
 def test_archive_checksums(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/"tower_reference.sqlite"; database(db); z=Path(d)/"a.zip"
   with zipfile.ZipFile(z,"w") as out: out.write(db,db.name)
   self.assertEqual(verify_archive(z,sha256(z),sha256(db)),sha256(db))
 def test_dry_run_does_not_update_manifest(self):
  before=(ROOT/"manifest.json").read_bytes()
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/"tower_reference.sqlite"; database(db); info=validate_database(db); digest=Path(d)/"digest"; digest.write_text(info["historicOutputSha256"]); source=Path(d)/"source"; source.write_text("source"); hist=Path(d)/"hist"; hist.write_text("historic")
   args=[sys.executable,str(ROOT/"tool/publish_release.py"),"--database",str(db),"--historic-source",str(hist),"--historic-digest-file",str(digest),"--dove-snapshot-date","2026-08-18","--dove-version","D","--dove-source",str(source),"--historic-version","H1","--historic-approved-at","2026-08-30T12:00:00Z","--combined-version","D-H1","--minimum-app-version","3.4.2"]
   subprocess.run(args,check=True,capture_output=True,text=True)
  self.assertEqual((ROOT/"manifest.json").read_bytes(),before)

if __name__=="__main__": unittest.main()
