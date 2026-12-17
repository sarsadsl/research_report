-- Keep the canonical PARTIAL state without changing existing audit payloads.
-- No table references the audit table; its parent links are preserved.
CREATE TABLE research_earnings_quality_v2 (
  id TEXT PRIMARY KEY NOT NULL,
  report_id TEXT NOT NULL REFERENCES research_reports(id) ON DELETE CASCADE,
  company_id TEXT NOT NULL REFERENCES research_companies(id) ON DELETE CASCADE,
  as_of_date TEXT NOT NULL,
  review_status TEXT NOT NULL CHECK (review_status IN ('PASS', 'WARN', 'FAIL', 'NOT_RUN')),
  l2_status TEXT NOT NULL CHECK (l2_status IN ('PASS', 'FAIL', 'NOT_RUN', 'PARTIAL')),
  payload_json TEXT NOT NULL,
  payload_hash TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
INSERT INTO research_earnings_quality_v2
  (id,report_id,company_id,as_of_date,review_status,l2_status,payload_json,payload_hash,updated_at)
SELECT id,report_id,company_id,as_of_date,review_status,l2_status,payload_json,payload_hash,updated_at
FROM research_earnings_quality;
DROP TABLE research_earnings_quality;
ALTER TABLE research_earnings_quality_v2 RENAME TO research_earnings_quality;
CREATE UNIQUE INDEX research_earnings_quality_report_uq ON research_earnings_quality(report_id);
CREATE INDEX research_earnings_quality_company_idx ON research_earnings_quality(company_id);
