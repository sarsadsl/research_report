-- Production proposal only, requires 0005 and actual signed V1.1 report import.
-- Legacy report/financial/run tables are not modified, and no report is published here.
CREATE TABLE IF NOT EXISTS research_package_extension_publications (
 run_id TEXT PRIMARY KEY NOT NULL REFERENCES research_package_extensions(run_id) ON DELETE RESTRICT,
 report_id TEXT NOT NULL REFERENCES research_reports(id) ON DELETE RESTRICT,
 report_version TEXT NOT NULL CHECK(length(report_version)>0),
 report_status TEXT NOT NULL CHECK(report_status='published'),
 package_hash TEXT NOT NULL CHECK(length(package_hash)=64 AND package_hash NOT GLOB '*[^0-9a-f]*'),
 report_hash TEXT NOT NULL CHECK(length(report_hash)=64 AND report_hash NOT GLOB '*[^0-9a-f]*'),
 extension_hash TEXT NOT NULL CHECK(length(extension_hash)=64 AND extension_hash NOT GLOB '*[^0-9a-f]*'),
 certificate_payload_hash TEXT NOT NULL CHECK(length(certificate_payload_hash)=64 AND certificate_payload_hash NOT GLOB '*[^0-9a-f]*'),
 UNIQUE(report_id,report_version)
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
 AND p.company_id=r.company_id AND p.version=r.research_version AND p.version=NEW.report_version
 AND p.status=NEW.report_status AND NEW.report_status='published'
)
BEGIN SELECT RAISE(ABORT,'Signed EPC publication run/report binding mismatch'); END;
CREATE TRIGGER IF NOT EXISTS research_epc_publication_immutable
BEFORE UPDATE ON research_package_extension_publications
WHEN OLD.run_id!=NEW.run_id OR OLD.report_id!=NEW.report_id OR OLD.report_version!=NEW.report_version OR OLD.report_status!=NEW.report_status OR OLD.package_hash!=NEW.package_hash OR OLD.report_hash!=NEW.report_hash OR OLD.extension_hash!=NEW.extension_hash OR OLD.certificate_payload_hash!=NEW.certificate_payload_hash
BEGIN SELECT RAISE(ABORT,'Signed EPC publication immutable'); END;
CREATE TRIGGER IF NOT EXISTS research_epc_package_parent_report_hash_immutable
BEFORE UPDATE ON research_runs
WHEN EXISTS(SELECT 1 FROM research_package_extension_publications e WHERE e.run_id=OLD.id)
AND (NEW.id IS NOT OLD.id OR NEW.company_id IS NOT OLD.company_id OR NEW.as_of_date IS NOT OLD.as_of_date OR NEW.research_version IS NOT OLD.research_version OR NEW.status IS NOT OLD.status OR NEW.package_hash IS NOT OLD.package_hash OR NEW.source_hash IS NOT OLD.source_hash OR NEW.seed_hash IS NOT OLD.seed_hash OR NEW.report_hash IS NOT OLD.report_hash OR NEW.row_counts_json IS NOT OLD.row_counts_json OR NEW.imported_at IS NOT OLD.imported_at)
BEGIN SELECT RAISE(ABORT,'Signed EPC parent binding immutable'); END;

-- A stable report row may advance to a new, independently signed version.
-- Old immutable version bindings survive and cannot be reactivated as if latest.
CREATE TRIGGER IF NOT EXISTS research_epc_publication_no_delete
BEFORE DELETE ON research_package_extension_publications
BEGIN SELECT RAISE(ABORT,'Signed EPC publication history immutable'); END;
CREATE TRIGGER IF NOT EXISTS research_epc_stable_report_identity
BEFORE UPDATE OF id,company_id,slug ON research_reports
WHEN EXISTS(SELECT 1 FROM research_package_extension_publications e WHERE e.report_id=OLD.id)
AND (NEW.id IS NOT OLD.id OR NEW.company_id IS NOT OLD.company_id OR NEW.slug IS NOT OLD.slug)
BEGIN SELECT RAISE(ABORT,'Signed EPC report identity immutable'); END;
CREATE TRIGGER IF NOT EXISTS research_epc_no_historic_reactivation
BEFORE UPDATE OF version ON research_reports
WHEN NEW.version IS NOT OLD.version AND EXISTS(
 SELECT 1 FROM research_package_extension_publications e
 WHERE e.report_id=OLD.id AND e.report_version=NEW.version
)
BEGIN SELECT RAISE(ABORT,'Signed EPC historical revision cannot be reactivated'); END;
