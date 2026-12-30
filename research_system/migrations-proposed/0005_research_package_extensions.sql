-- Staged proposal only. Do not apply to remote D1 until the formal signer/review integration is complete.
CREATE TABLE IF NOT EXISTS research_package_extensions (
  run_id TEXT PRIMARY KEY NOT NULL REFERENCES research_runs(id) ON DELETE CASCADE,
  schema_version TEXT NOT NULL CHECK(schema_version='1.1.0'),
  package_hash TEXT NOT NULL CHECK(length(package_hash)=64 AND package_hash NOT GLOB '*[^0-9a-f]*'),
  epc_json TEXT NOT NULL CHECK(json_valid(epc_json)),
  CHECK(json_type(epc_json)='object')
);
CREATE TRIGGER IF NOT EXISTS research_extension_run_binding_insert
BEFORE INSERT ON research_package_extensions
WHEN NOT EXISTS (SELECT 1 FROM research_runs r WHERE r.id=NEW.run_id AND r.package_hash=NEW.package_hash AND r.status='imported')
BEGIN SELECT RAISE(ABORT,'Extension run binding mismatch'); END;
CREATE TRIGGER IF NOT EXISTS research_extension_no_mutation
BEFORE UPDATE ON research_package_extensions
WHEN OLD.run_id != NEW.run_id OR OLD.package_hash != NEW.package_hash OR OLD.schema_version != NEW.schema_version OR OLD.epc_json != NEW.epc_json
BEGIN SELECT RAISE(ABORT,'Immutable extension'); END;
CREATE TRIGGER IF NOT EXISTS research_extension_parent_hash_immutable
BEFORE UPDATE OF package_hash,id ON research_runs
WHEN EXISTS(SELECT 1 FROM research_package_extensions e WHERE e.run_id=OLD.id) AND (NEW.package_hash!=OLD.package_hash OR NEW.id!=OLD.id)
BEGIN SELECT RAISE(ABORT,'Bound extension run immutable'); END;
