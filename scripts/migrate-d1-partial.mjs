import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";

const table = "research_earnings_quality";
const apply = process.env.APPLY_MIGRATION === "true";
const database = "research-report-db";
const migration = "db/migrations/0004_research_earnings_quality_partial.sql";
function d1(...args) {
  return execFileSync(process.execPath, ["node_modules/wrangler/bin/wrangler.js", "d1", "execute", database, "--config", "wrangler.jsonc", "--remote", "--json", ...args], {encoding:"utf8", maxBuffer: 20_000_000});
}
function query(sql) {
  const result = JSON.parse(d1("--command", sql));
  if (result.length !== 1 || result[0].success !== true || !Array.isArray(result[0].results)) throw Error("D1 readback unavailable");
  return result[0].results;
}
function read() {
  const [counts] = query("SELECT (SELECT count(*) FROM research_reports WHERE slug='mpi-6223') AS mpi_reports,(SELECT count(*) FROM research_companies WHERE ticker='6223') AS mpi_companies");
  const entries = query("SELECT type,name,sql FROM sqlite_schema WHERE (type='table' AND name='research_earnings_quality') OR (type IN ('trigger','view','table') AND name<>'research_earnings_quality' AND lower(sql) LIKE '%research_earnings_quality%')");
  if(entries.length !== 1 || entries[0].name !== table) throw Error("Unknown schema or dependencies");
  const clause = entries[0].sql.match(/CHECK\s*\(\s*l2_status\s+IN\s*\(([^)]+)\)\s*\)/i);
  if(!clause) throw Error("Unknown L2 constraint");
  const statuses = clause[1].match(/[A-Z_]+/g).sort().join(",");
  if(!["FAIL,NOT_RUN,PASS","FAIL,NOT_RUN,PARTIAL,PASS"].includes(statuses)) throw Error("Unexpected L2 schema, do not rewrite");
  const rows = query("SELECT id, report_id, company_id, as_of_date, review_status, l2_status, payload_json, payload_hash, updated_at FROM research_earnings_quality ORDER BY id");
  const indexes = query("PRAGMA index_list('research_earnings_quality')");
  if(indexes.length !== 3 || !indexes.some(x=>x.name==="research_earnings_quality_report_uq" && x.unique===1) || !indexes.some(x=>x.name==="research_earnings_quality_company_idx")) throw Error("Unexpected indexes, do not rewrite");
  return {counts, statuses, rowCount: rows.length, rowsHash: createHash("sha256").update(JSON.stringify(rows)).digest("hex")};
}
const before = read();
console.log(JSON.stringify({phase:"before", ...before}));
if(apply && before.statuses==="FAIL,NOT_RUN,PASS"){
  d1("--yes", "--file", migration);
  const after=read();
  if(after.statuses!=="FAIL,NOT_RUN,PARTIAL,PASS" || after.rowsHash!==before.rowsHash || JSON.stringify(after.counts)!==JSON.stringify(before.counts)) throw Error("D1 migration readback mismatch");
  console.log(JSON.stringify({phase:"applied", ...after}));
} else {
  console.log(JSON.stringify({phase:apply?"already-applied":"read-only"}));
}
