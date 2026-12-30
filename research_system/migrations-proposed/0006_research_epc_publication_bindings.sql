-- Production proposal only, requires 0005 and actual signed V1.1 report import.
-- Legacy report/financial/run tables are not modified, and no report is published here.
CREATE TABLE IF NOT EXISTS research_package_extension_publications (
 run_id TEXT PRIMARY KEY NOT NULL REFERENCES research_package_extensions(run_id) ON DELETE RESTRICT,
 report_id TEXT UNIQUE NOT NULL REFERENCES research_reports(id) ON DELETE RESTRICT,
 package_hash TEXT NOT NULL CHECK(length(package_hash)=64 AND package_hash NOT GLOB '*[^0-9a-f]*'),
 report_hash TEXT NOT NULL CHECK(length(report_hash)=64 AND report_hash NOT GLOB '*[^0-9a-f]*'),
 extension_hash TEXT NOT NULL CHECK(length(extension_hash)=64 AND extension_hash NOT GLOB '*[^0-9a-f]*'),
 certificate_payload_hash TEXT NOT NULL CHECK(length(certificate_payload_hash)=64 AND certificate_payload_hash NOT GLOB '*[^0-9a-f]*')
);
CREATE TRIGGER IF NOT EXISTS research_epc_publication_binding_insert
BEFORE INSERT ON research_package_extension_publications
WHEN NOT EXISTS (
 SELECT 1 FROM research_package_extensions e
 JOIN research_runs r ON e.run_id=r.id
 JOIN research_reports p ON p.id=NEW.report_id
 WHERE e.run_id=NEW.run_id AND e.schema_version='1.1.0'
 AND e.package_hash=NEW.package_hash AND r.package_hash=NEW.package_hash
 AND r.report_hash=NEW.report_hash AND r.status='imported'
 AND p.company_id=r.company_id AND p.version=r.research_version AND p.status='published'
)
BEGIN SELECT RAISE(ABORT,'Signed EPC publication run/report binding mismatch'); END;
CREATE TRIGGER IF NOT EXISTS research_epc_publication_immutable
BEFORE UPDATE ON research_package_extension_publications
WHEN OLD.run_id!=NEW.run_id OR OLD.report_id!=NEW.report_id OR OLD.package_hash!=NEW.package_hash OR OLD.report_hash!=NEW.report_hash OR OLD.extension_hash!=NEW.extension_hash OR OLD.certificate_payload_hash!=NEW.certificate_payload_hash
BEGIN SELECT RAISE(ABORT,'Signed EPC publication immutable'); END;
CREATE TRIGGER IF NOT EXISTS research_epc_package_parent_report_hash_immutable
BEFORE UPDATE OF report_hash,company_id,research_version ON research_runs
WHEN EXISTS(SELECT 1 FROM research_package_extension_publications e WHERE e.run_id=OLD.id)
AND (NEW.report_hash IS NOT OLD.report_hash OR NEW.company_id!=OLD.company_id OR NEW.research_version!=OLD.research_version)
BEGIN SELECT RAISE(ABORT,'Signed EPC parent binding immutable'); END;
