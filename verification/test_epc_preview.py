import unittest, json, pathlib, sqlite3
from .epc_preview import validate_preview
ROOT=pathlib.Path(__file__).resolve().parent.parent
class EpcPreviewTests(unittest.TestCase):
 def test_default_denied(self):
  for pkg in ({},{"schemaVersion":"1.0.0"},{"schemaVersion":"1.1.0"}):
   with self.assertRaisesRegex(ValueError,"DISABLED_OR_UNKNOWN"):validate_preview(pkg)
 def test_cannot_promote_draft(self):
  for report in ({"status":"published","visibility":"public"},{"status":"draft","visibility":"public"},{"status":"review","visibility":"unlisted"}):
   with self.assertRaisesRegex(ValueError,"DRAFT_ONLY"):validate_preview({"schemaVersion":"1.1.0","report":report},True)
 def test_invalid_module_never_passes(self):
  with self.assertRaisesRegex(ValueError,"SCHEMA_SEMANTIC"):validate_preview({"schemaVersion":"1.1.0","report":{"status":"draft","visibility":"unlisted"}},True)
 def test_shadow_db_extension_binding_idempotence(self):
  db=sqlite3.connect(":memory:");db.execute("PRAGMA foreign_keys=ON")
  # Real existing run migration, with an isolated synthetic company and run; no signed certificate is fabricated.
  db.execute("CREATE TABLE research_companies(id TEXT PRIMARY KEY)");db.execute("INSERT INTO research_companies VALUES ('demo')")
  db.executescript((ROOT/'db/migrations/0002_research_runs.sql').read_text(encoding='utf8'))
  old=('old','demo','2026-01-01','1.0.0','imported','a'*64,'b'*64,'c'*64,'d'*64,'{}','2026-01-01')
  db.execute('INSERT INTO research_runs VALUES (?,?,?,?,?,?,?,?,?,?,?)',old)
  before=db.execute('SELECT * FROM research_runs').fetchall()
  db.executescript((ROOT/'research_system/migrations-proposed/0005_research_package_extensions.sql').read_text(encoding='utf8'))
  self.assertEqual(before,db.execute('SELECT * FROM research_runs').fetchall())
  self.assertEqual(0,db.execute('SELECT count(*) FROM research_package_extensions').fetchone()[0])
  row=('new','demo','2026-01-01','1.1.0','imported','e'*64,'b'*64,'c'*64,'d'*64,'{}','2026-01-01')
  db.execute('INSERT INTO research_runs VALUES (?,?,?,?,?,?,?,?,?,?,?)',row)
  for bad in [('missing','1.1.0','e'*64,'{}'),('new','1.1.0','f'*64,'{}'),('new','1.0.0','e'*64,'{}'),('new','1.1.0','e'*64,'[]')]:
   with self.assertRaises(sqlite3.IntegrityError):db.execute('INSERT INTO research_package_extensions VALUES (?,?,?,?)',bad)
  good=('new','1.1.0','e'*64,'{}');db.execute('INSERT INTO research_package_extensions VALUES (?,?,?,?)',good)
  db.execute('INSERT OR IGNORE INTO research_package_extensions VALUES (?,?,?,?)',good)
  self.assertEqual([good],db.execute('SELECT * FROM research_package_extensions').fetchall())
  with self.assertRaises(sqlite3.IntegrityError):db.execute("UPDATE research_package_extensions SET epc_json='{\"x\":1}'")
  with self.assertRaises(sqlite3.IntegrityError):db.execute("UPDATE research_runs SET package_hash=? WHERE id='new'",('f'*64,))
  self.assertEqual(old,db.execute("SELECT * FROM research_runs WHERE id='old'").fetchone())

 def test_formal_adapters_fail_closed_by_default(self):
  from .epc_controller import controller_epc_plan
  from .epc_formal_batches import extend_epc_batch_specs,plan_epc_after_raw_replay
  from .epc_receipt_gate import replay_approved_epc_plan
  from .epc_signer_binding import assert_epc_after_final_replay
  with self.assertRaisesRegex(ValueError,"FEATURE_DISABLED"):controller_epc_plan({},[],ROOT,{})
  with self.assertRaisesRegex(ValueError,"ADAPTER_DISABLED"):plan_epc_after_raw_replay({},[],{}, {},expected_plan_hash="",extractor_api={})
  with self.assertRaisesRegex(ValueError,"PLANNING_DISABLED"):extend_epc_batch_specs({},[],{},"")
  with self.assertRaisesRegex(ValueError,"RECEIPT_GATE_DISABLED"):replay_approved_epc_plan({}, {},{},expected_plan_hash="",extract_financial=None,extract_pipeline=None,extract_comparison=None,compose=None)
  with self.assertRaisesRegex(ValueError,"SIGNING_DISABLED"):assert_epc_after_final_replay({}, {},{})
 def test_scope_plan_is_not_signing_evidence(self):
  from .epc_signer_binding import assert_epc_after_final_replay
  with self.assertRaisesRegex(ValueError,"SIGNING_DISABLED"):assert_epc_after_final_replay({}, {},{"status":"FORMAL_SCOPE_PLAN_ONLY","signingAllowed":False},enabled=True)

 def test_privacy_metadata_chunk_full_roster_and_tampering(self):
  import copy
  from .epc_review_plan import source_privacy_metadata,verify_privacy_metadata_chunk,canonical,sha
  sources=[{"id":str(i),"evidenceClass":"official","title":"Public statement "+str(i),"provider":"Public issuer","url":"https://example.invalid/"+str(i)} for i in range(3)]
  pkg={"sources":sources,"sourcePrivacy":[{"sourceId":x["id"],"kind":"public_official"} for x in sources]}
  roster=source_privacy_metadata(pkg);h=sha(canonical(roster));self.assertTrue(verify_privacy_metadata_chunk(pkg,roster,h,h,[0,1,2]))
  for field,val in (("kind","broker_aggregate"),("title","wrong"),("url","https://wrong.invalid")):
   bad=copy.deepcopy(roster);bad[0][field]=val
   with self.assertRaises(ValueError):verify_privacy_metadata_chunk(pkg,bad,sha(canonical(bad)),h,[0,1,2])
  with self.assertRaises(ValueError):verify_privacy_metadata_chunk(pkg,roster[:2],sha(canonical(roster[:2])),h,[0,1,2])
  bad=copy.deepcopy(pkg);bad["sources"].pop()
  with self.assertRaises(ValueError):source_privacy_metadata(bad)
  bad=copy.deepcopy(pkg);bad["sources"][0]["evidenceClass"]="market_consensus";bad["sourcePrivacy"][0]["kind"]="broker_aggregate"
  with self.assertRaisesRegex(ValueError,"AUTHENTIC_BINDING"):source_privacy_metadata(bad)
