#!/usr/bin/env python3
"""Build one Master-schema reference DB from read-only current and historic authorities."""
from __future__ import annotations
import argparse, hashlib, json, sqlite3
from datetime import datetime
from pathlib import Path

HISTORIC_TABLES=("historical_tower","historical_ring_incarnation","historical_bell","historical_frame_evidence","historical_event")
def digest(values): return hashlib.sha256("\x1f".join("" if v is None else str(v) for v in values).encode()).digest()
def file_sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def canonical_rows(db,tables,*,ensure_ascii=True):
 out=[]
 for table in tables:
  cols=[r[1] for r in db.execute(f'pragma table_info("{table}")')]
  order=", ".join('"'+c.replace('"','""')+'"' for c in cols)
  for row in db.execute(f'select * from "{table}" order by {order}'):
   out.append(json.dumps([table,*row],ensure_ascii=ensure_ascii,separators=(",",":"),default=str))
 return ("\n".join(out)+"\n").encode()
def integer(value):
 try: return int(str(value).strip())
 except (TypeError,ValueError): return None
def number(value):
 try: return float(str(value).strip())
 except (TypeError,ValueError): return None
def year(value):
 text="" if value is None else str(value)
 return int(text[:4]) if len(text)>=4 and text[:4].isdigit() else None

def main():
 p=argparse.ArgumentParser()
 p.add_argument("--current-json",required=True); p.add_argument("--current-manifest",required=True)
 p.add_argument("--historic-db",required=True); p.add_argument("--historic-authority",required=True)
 p.add_argument("--schema-sql",required=True); p.add_argument("--output",required=True); p.add_argument("--fingerprint-output",required=True)
 a=p.parse_args(); current=json.loads(Path(a.current_json).read_text()); source=json.loads(Path(a.current_manifest).read_text()); authority=json.loads(Path(a.historic_authority).read_text())
 hist=sqlite3.connect(f"file:{Path(a.historic_db).resolve()}?mode=ro",uri=True)
 if hist.execute("pragma integrity_check").fetchone()[0]!="ok": raise SystemExit("historic authority integrity failure")
 source_fp=hashlib.sha256(canonical_rows(hist,HISTORIC_TABLES,ensure_ascii=False)).hexdigest()
 source_count=hist.execute("select count(*) from historical_ring_incarnation").fetchone()[0]
 if file_sha(a.historic_db)!=authority["sourceDatabaseSha256"] or source_fp!=authority["contentSha256"] or source_count!=authority["recordCount"]: raise SystemExit("historic authority metadata mismatch")
 out=Path(a.output); out.unlink(missing_ok=True); db=sqlite3.connect(out); db.executescript(Path(a.schema_sql).read_text()); db.execute("pragma user_version=1")
 acquired=int(datetime.fromisoformat(source["fetched_at_utc"]).timestamp()*1000); snapshot=source["fetched_at_utc"].replace("-","").replace(":","").split(".")[0]+"Z"
 db.execute("insert into ref_snapshot values(1,?,?,?,?,?,?,?,?)",(snapshot,"DOVE_WEEKLY_RETAINED","ACCEPTED_RETAINED_SNAPSHOT",acquired,acquired,source["fetched_at_utc"][:10],3,None))
 for name,meta in sorted(source["files"].items()): db.execute("insert into ref_source_file values(?,?,?,?)",(1,name,bytes.fromhex(meta["sha256"]),meta.get("rows",meta.get("nonempty_lines"))))
 db.execute("insert into ref_database_meta values(1,1,1,3,?,?,?, ?,?)",(acquired,acquired,"CC-BY-SA-4.0","https://creativecommons.org/licenses/by-sa/4.0/","Derived from Dove's Guide for Church Bell Ringers"))
 towers={}; rings={}; founders={}; tower_pk=ring_pk=bell_pk=0
 for rec in current["records"]:
  tid=integer(rec["towerId"])
  if tid not in towers:
   tower_pk+=1; towers[tid]=tower_pk
   db.execute("insert into ref_tower values(?,?,?,?)",(tower_pk,tid,str(tid),"SOURCE_STABLE_ID"))
   vals=[tid,rec.get("place"),rec.get("place2"),rec.get("dedication"),rec.get("county"),rec.get("region"),rec.get("country"),rec.get("latitude"),rec.get("longitude")]
   db.execute("insert into ref_tower_version(tower_pk,valid_from_seq,content_hash,place,place2,dedication,region,county,country,latitude,longitude) values(?,1,?,?,?,?,?,?,?,?,?)",(tower_pk,digest(vals),rec.get("place"),rec.get("place2"),rec.get("dedication"),rec.get("region"),rec.get("county"),rec.get("country"),number(rec.get("latitude")),number(rec.get("longitude"))))
  ring_pk+=1; rid=integer(rec["ringId"]); rings.setdefault(tid,[]).append(ring_pk)
  db.execute("insert into ref_ring values(?,?,?,?,?)",(ring_pk,rid,towers[tid],str(rid),"SOURCE_STABLE_ID"))
  db.execute("insert into ref_ring_version(ring_pk,valid_from_seq,content_hash,ring_type,ring_name,bell_count,unringable_code,tenor_weight_source,tenor_weight_lb,legacy_dove_id,extra_info) values(?,1,?,?,?,?,?,?,?,?,?)",(ring_pk,digest([rid,rec.get("doveId"),rec.get("ringType"),rec.get("bells"),rec.get("ringName"),rec.get("alternateName")]),rec.get("ringType"),rec.get("ringName"),integer(rec.get("bells")),rec.get("unringableCode"),rec.get("tenorWeightSource"),number(rec.get("tenorWeightSource")),rec.get("doveId"),rec.get("alternateName")))
  for seq,bell in enumerate(rec.get("bellDetails",[])):
   founder=(bell.get("founder") or "").strip(); founder_id=None
   if founder:
    if founder not in founders:
     founder_id=f"packaged-founder-{len(founders)+1}"; founders[founder]=founder_id; pk=len(founders)
     db.execute("insert into ref_founder values(?,?,?)",(pk,founder_id,founder_id)); db.execute("insert into ref_founder_version(founder_pk,valid_from_seq,content_hash,name) values(?,1,?,?)",(pk,digest([founder]),founder))
    founder_id=founders[founder]
   bell_pk+=1; key=f'{rid}:{bell.get("role")}:{seq}'
   db.execute("insert into ref_bell values(?,?,?,?,?)",(bell_pk,key,towers[tid],key,"DERIVED_FROM_RING_ROLE"))
   db.execute("insert into ref_bell_version(bell_pk,valid_from_seq,content_hash,role_text,weight_source_text,weight_lb,cast_date_text,founder_source_id) values(?,1,?,?,?,?,?,?)",(bell_pk,digest([rid,bell.get("role"),bell.get("weight"),bell.get("cast"),founder]),bell.get("role"),bell.get("weight"),number(bell.get("weight")),bell.get("cast"),founder_id))
   db.execute("insert into ref_ring_bell_membership values(?,?,1,null,?,?)",(ring_pk,bell_pk,bell.get("role"),seq))
 for row in hist.execute("select tower_id,place,dedication,region,county,country,latitude,longitude from historical_tower order by tower_id"):
  tid=row[0]
  if tid not in towers:
   tower_pk+=1; towers[tid]=tower_pk; db.execute("insert into ref_tower values(?,?,?,?)",(tower_pk,tid,str(tid),"SOURCE_STABLE_ID")); db.execute("insert into ref_tower_version(tower_pk,valid_from_seq,content_hash,place,dedication,region,county,country,latitude,longitude) values(?,1,?,?,?,?,?,?,?,?)",(tower_pk,digest(row),row[1],row[2],row[3],row[4],row[5],number(row[6]),number(row[7])))
 incarnation_map={}
 for pk,row in enumerate(hist.execute("select * from historical_ring_incarnation order by incarnation_id"),1):
  iid,tid,srid,status,rtype,rname,count,start,end,precision,evidence,confidence,raw=row; incarnation_map[iid]=pk; linked=rings.get(tid,[None])[0] if len(rings.get(tid,[]))==1 else None
  db.execute("insert into ref_ring_incarnation values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(pk,iid,linked,towers[tid],status,rtype,count,start,start if precision=="DAY" else None,year(start),year(start),"UNKNOWN" if not start else precision,end,end if precision=="DAY" else None,year(end),year(end),"UNKNOWN" if not end else precision,1,"historic:H001",iid,digest(row)))
 for pk,row in enumerate(hist.execute("select * from historical_event order by event_id"),1):
  eid,tid,etype,date,precision,description,source_text,route,place,region,relevant,raw=row
  db.execute("insert into ref_ring_event(event_pk,stable_key,tower_pk,event_type,date_text,exact_date,year_start,year_end,date_precision,source_description,source_snapshot_seq,source_file,source_row_key,source_hash) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(pk,eid,towers.get(tid),etype,date,date if precision=="DAY" else None,year(date),year(date),precision,description,1,"historic:H001",eid,digest(row)))
 db.commit(); db.execute("vacuum"); db.close(); hist.close()
 check=sqlite3.connect(f"file:{out.resolve()}?mode=ro",uri=True); integrity=check.execute("pragma integrity_check").fetchone()[0]; fk=check.execute("pragma foreign_key_check").fetchall()
 output_fp=hashlib.sha256(canonical_rows(check,("ref_ring_incarnation","ref_ring_event"))).hexdigest(); check.close()
 if integrity!="ok" or fk: raise SystemExit(f"combined database validation failed: integrity={integrity}, foreign_keys={len(fk)}")
 Path(a.fingerprint_output).write_text(output_fp+"\n")
 print(json.dumps({"database":str(out),"databaseSha256":file_sha(out),"historicRecordCount":source_count,"historicSourceContentSha256":source_fp,"historicOutputSha256":output_fp,"currentRingCount":len(current["records"]),"integrityCheck":integrity,"foreignKeyViolations":len(fk)},indent=2))
if __name__=="__main__": main()
