CREATE TABLE IF NOT EXISTS research_eps_summaries (
  report_id TEXT NOT NULL REFERENCES research_reports(id) ON DELETE CASCADE,
  company_id TEXT NOT NULL REFERENCES research_companies(id) ON DELETE CASCADE,
  report_version TEXT NOT NULL,
  package_hash TEXT NOT NULL,
  report_hash TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  PRIMARY KEY(report_id,report_hash)
);
