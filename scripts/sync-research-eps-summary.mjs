
import { execFileSync } from "node:child_process";
import { writeFile, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadSummary } from "./research-eps-summary.mjs";

const legacy=["delta-2308","liteon-2301","avc-3017","mpi-6223","emc-2383","lk-6139"];
const args=process.argv.slice(2);
const slugs=args.filter(x=>!x.startsWith("--"));
const remote=args.includes("--remote");
const apply=args.includes("--apply");
if(!remote||args.some(x=>x.startsWith("--")&&!["--remote","--apply"].includes(x)))throw Error("Explicit --remote required; --apply writes summary table only");
const inputs=slugs.length?slugs:legacy;
const db=process.env.RESEARCH_D1_DATABASE||"research-report-db";
const sql=v=>"'"+String(v).replaceAll("'","''")+"'";
function d1(...args){
 return execFileSync(process.execPath,["node_modules/wrangler/bin/wrangler.js","d1","execute",db,"--config","wrangler.jsonc","--remote","--json",...args],{encoding:"utf8",maxBuffer:20_000_000});
}
function query(q){const r=JSON.parse(d1("--command",q));if(r.length!==1||r[0].success!==true||!Array.isArray(r[0].results))throw Error("D1 readback failed");return r[0].results;}
function binding(x){
 return `r.id=${sql(x.reportId)} AND r.company_id=${sql(x.companyId)} AND r.slug=${sql(x.slug)} AND r.version=${sql(x.version)} AND r.status='published' AND run.package_hash=${sql(x.packageHash)} AND run.report_hash=${sql(x.reportHash)} AND run.id=(SELECT id FROM research_runs WHERE company_id=r.company_id AND research_version=r.version AND status='imported' ORDER BY imported_at DESC,id DESC LIMIT 1)`;
}
const key=process.env.RESEARCH_VERIFICATION_PUBLIC_KEY;
if(!key)throw Error("Trusted published verification key missing");
const values=[];
for(const slug of inputs){
 const x=await loadSummary(process.cwd(),slug,key);
 // Existing signed data only; no authoring, signing or release policy change.
 const matches=query(`SELECT r.id FROM research_reports r JOIN research_runs run ON run.company_id=r.company_id AND run.research_version=r.version WHERE ${binding(x)}`);
 if(matches.length!==1)throw Error("No exact published import binding: "+slug);
 values.push(x);
 console.log(JSON.stringify({slug,summary:x.summary,reportHash:x.reportHash}));
}
if(!apply){console.log("READ_ONLY: exact signed release bindings checked");process.exit(0);}
const temp=await mkdtemp(join(tmpdir(),"eps-summary-"));
try{
 const statements=values.map(x=>`INSERT INTO research_eps_summaries(report_id,company_id,report_version,package_hash,report_hash,payload_json)
 SELECT r.id,r.company_id,r.version,run.package_hash,run.report_hash,${sql(JSON.stringify(x.summary))}
 FROM research_reports r JOIN research_runs run ON run.company_id=r.company_id AND run.research_version=r.version WHERE ${binding(x)}
 ON CONFLICT(report_id,report_hash) DO UPDATE SET payload_json=excluded.payload_json,package_hash=excluded.package_hash;`);
 const file=join(temp,"sync.sql");
 // Additive only; do not touch canonical tables or signed report rows.
 await writeFile(file,statements.join("\n"),"utf8");d1("--yes","--file",file);
 for(const x of values){
  const rows=query(`SELECT s.payload_json,s.package_hash FROM research_eps_summaries s JOIN research_reports r ON r.id=s.report_id JOIN research_runs run ON run.company_id=r.company_id AND run.research_version=r.version WHERE s.report_hash=run.report_hash AND ${binding(x)}`);
  if(rows.length!==1||rows[0].payload_json!==JSON.stringify(x.summary)||rows[0].package_hash!==x.packageHash)throw Error("Summary D1 verification failed: "+x.slug);
 }
 console.log("EPS_SUMMARY_D1_VERIFIED "+values.length);
}finally{await rm(temp,{recursive:true,force:true});}
