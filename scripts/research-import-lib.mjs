import { sha256 } from "./research-lib.mjs";

export const IMPORT_COLLECTIONS = {
  research_financial_actuals: "actuals",
  research_monthly_revenue: "monthlyRevenue",
  research_segments: "segments",
  research_forecasts: "forecasts",
  research_capacity_events: "capacity",
  research_catalysts: "catalysts",
  research_risks: "risks",
  research_signal_rules: "signalRules",
  research_signal_snapshots: "signalSnapshots",
  research_sources: "sources",
  research_reports: "report",
  research_report_sections: "sections",
  research_earnings_quality: "earningsQuality",
};

export function parseImportArgs(argv) {
  const slug = argv.find((value) => !value.startsWith("--"));
  if (!slug) throw new Error("Usage: npm run research:import -- <slug> [--local|--remote] [--dry-run] [--skip-migrations]");
  const known = new Set(["--local", "--remote", "--dry-run", "--skip-migrations"]);
  const unknown = argv.filter((value) => value.startsWith("--") && !known.has(value));
  if (unknown.length) throw new Error(`Unknown importer option: ${unknown.join(", ")}`);
  if (argv.includes("--local") && argv.includes("--remote")) throw new Error("Choose only one of --local or --remote");
  return {
    slug,
    target: argv.includes("--remote") ? "remote" : "local",
    dryRun: argv.includes("--dry-run"),
    applyMigrations: !argv.includes("--skip-migrations"),
  };
}

export async function requireRemoteCertificate(options, verifyCertificate) {
  if (options?.target !== "remote" || options?.dryRun === true) return null;
  if (typeof verifyCertificate !== "function") {
    throw new Error("Remote D1 import requires a signed research verification certificate");
  }
  const result = await verifyCertificate();
  if (
    result?.ok !== true ||
    !["PASS", "PASS_WITH_P2"].includes(result.certificate?.payload?.status)
  ) {
    throw new Error("Remote D1 import blocked: signed research verification certificate did not pass");
  }
  return result.summary ?? { status: result.certificate.payload.status };
}

// Exact officially pinned MU source IDs are intentionally stable across the
// formal ID namespace. Prove D1 global PK ownership before any report-row write.
export function micronSourceCollisionSql(pkg) {
  if (pkg.company?.slug!=="mu" || !pkg.dashboard?.usFiscalResearch) return null;
  const ids=new Set(["micron-fy27q1-issuer","micron-fy27q1-remarks",
    ...[23,24,25].flatMap(y=>[1,2,3,4].map(q=>`micron-fy${y}q${q}-filing`)),
    ...[2,3,4].map(q=>`micron-fy26q${q}-filing`),
    ...[23,24,25].map(y=>`micron-fy${y}q4-deck`)]);
  const rows=pkg.sources??[];
  if(pkg.company.id!=="mu" || pkg.company.ticker!=="MU" ||
     pkg.company.market!=="NASDAQ" || pkg.company.currency!=="USD" ||
     rows.length!==ids.size || new Set(rows.map(r=>r.id)).size!==ids.size ||
     rows.some(r=>r.evidenceClass!=="official" || !ids.has(r.id)))
    throw new Error("MU D1 source identity mismatch");
  return `SELECT COUNT(*) AS collisions FROM research_sources WHERE id IN (${[...ids].map(v=>"'"+v+"'").join(",")}) AND company_id <> 'mu';`;
}

export function assertMicronSourceCollisionReadback(rows) {
  if(!Array.isArray(rows) || rows.length!==1 || typeof rows[0]?.collisions!=="number" ||
     !Number.isSafeInteger(rows[0].collisions) || rows[0].collisions!==0)
    throw new Error("MU D1 source ID collision or invalid readback");
}

export function expectedRowCounts(pkg) {
  return Object.fromEntries(Object.entries(IMPORT_COLLECTIONS).map(([table, key]) => {
    if (key === "report") return [table, 1];
    if (key === "sections") return [table, pkg.sections.length + 1];
    if (key === "earningsQuality") return [table, pkg.earningsQuality ? 1 : 0];
    return [table, pkg[key].length];
  }));
}

export function buildRunMetadata(pkg, { packageHash, seedHash, reportHash = null, importedAt }) {
  const sourceHash = sha256(pkg.sources);
  return {
    id: `${pkg.company.id}-v${pkg.report.version.replaceAll(/[^a-zA-Z0-9]+/g, "-")}-${packageHash.slice(0, 12)}`,
    companyId: pkg.company.id,
    asOfDate: pkg.asOfDate,
    researchVersion: pkg.report.version,
    status: "imported",
    packageHash,
    sourceHash,
    seedHash,
    reportHash,
    earningsQualityHash: pkg.earningsQuality ? sha256(pkg.earningsQuality) : null,
    rowCounts: expectedRowCounts(pkg),
    importedAt,
  };
}

export function sqlValue(value) {
  if (value === undefined || value === null) return "NULL";
  if (typeof value === "number") return String(value);
  return `'${String(value).replaceAll("'", "''")}'`;
}

export function runRecordSql(run,{immutableVersioned=false}={}) {
  const values = [
    run.id, run.companyId, run.asOfDate, run.researchVersion, run.status,
    run.packageHash, run.sourceHash, run.seedHash, run.reportHash,
    JSON.stringify(run.rowCounts), run.importedAt,
  ].map(sqlValue).join(",");
  return `INSERT INTO research_runs\n(id,company_id,as_of_date,research_version,status,package_hash,source_hash,seed_hash,report_hash,row_counts_json,imported_at)\nVALUES\n(${values})\nON CONFLICT(id) DO UPDATE SET\n${immutableVersioned?"company_id=excluded.company_id,as_of_date=excluded.as_of_date,research_version=excluded.research_version,status=excluded.status,package_hash=excluded.package_hash,source_hash=excluded.source_hash,seed_hash=excluded.seed_hash,report_hash=excluded.report_hash,row_counts_json=excluded.row_counts_json,imported_at=research_runs.imported_at":"status=excluded.status,seed_hash=excluded.seed_hash,report_hash=excluded.report_hash,row_counts_json=excluded.row_counts_json,imported_at=excluded.imported_at"};\n`;
}

export function verificationSql(run) {
  const company = sqlValue(run.companyId);
  const reportId = `(SELECT id FROM research_reports WHERE company_id=${company} AND version=${sqlValue(run.researchVersion)} LIMIT 1)`;
  const columns = [
    `(SELECT COUNT(*) FROM research_runs WHERE id=${sqlValue(run.id)} AND package_hash=${sqlValue(run.packageHash)} AND status='imported') AS run_count`,
    ...["sourceHash", "seedHash", "reportHash"].map((key) => {
      const column = key.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
      return `(SELECT ${column} FROM research_runs WHERE id=${sqlValue(run.id)}) AS ${column}`;
    }),
    run.earningsQualityHash
      ? `(SELECT payload_hash FROM research_earnings_quality WHERE report_id=${reportId}) AS eq01_payload_hash`
      : "NULL AS eq01_payload_hash",
    ...Object.keys(run.rowCounts).map((table) => {
      const where = ["research_report_sections", "research_earnings_quality"].includes(table) ? `report_id=${reportId}` : `company_id=${company}`;
      return `(SELECT COUNT(*) FROM ${table} WHERE ${where}) AS ${table}`;
    }),
  ];
  return `SELECT\n${columns.join(",\n")}\n;`;
}

export function extractWranglerRows(jsonText) {
  const parsed = JSON.parse(jsonText);
  const entries = Array.isArray(parsed) ? parsed : [parsed];
  for (const entry of entries) {
    if (Array.isArray(entry?.results)) return entry.results;
    if (Array.isArray(entry?.result?.[0]?.results)) return entry.result[0].results;
  }
  throw new Error("Wrangler JSON did not contain query results");
}

export function verifyImportRow(row, run) {
  const errors = [];
  if (Number(row?.run_count) !== 1) errors.push(`research_runs: expected 1, got ${row?.run_count ?? "missing"}`);
  for (const [key, column] of [["sourceHash", "source_hash"], ["seedHash", "seed_hash"], ["reportHash", "report_hash"]]) {
    if (row?.[column] !== run[key]) errors.push(`research_runs.${column}: hash mismatch`);
  }
  if ((row?.eq01_payload_hash ?? null) !== (run.earningsQualityHash ?? null)) errors.push("research_earnings_quality: payload hash mismatch");
  for (const [table, expected] of Object.entries(run.rowCounts)) {
    if (Number(row?.[table]) !== expected) errors.push(`${table}: expected ${expected}, got ${row?.[table] ?? "missing"}`);
  }
  return { ok: errors.length === 0, errors };
}
