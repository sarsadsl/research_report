import test from "node:test";
import assert from "node:assert/strict";
import {canonicalEpcExtension,validateEpcPublicationReadback,buildEpcPublishedExtension} from "./epc-d1-publication.mjs";
import {epcV11Fields} from "./epc-d1-extension.mjs";

test("synthetic local extension readback has exact signed expected binding, production off",()=>{
 const p={schemaVersion:"1.1.0",...Object.fromEntries(epcV11Fields.map(k=>[k,[]]))};
 const data=canonicalEpcExtension(p),expected={schemaVersion:"1.1.0",runId:"synthetic-run",reportId:"synthetic-report",packageHash:"a".repeat(64),reportHash:"b".repeat(64),extensionHash:data.extensionHash,certificatePayloadHash:"c".repeat(64)};
 const row={...expected,epcJson:data.epcJson,status:"imported",reportStatus:"published"};
 assert.equal(validateEpcPublicationReadback(row,expected).publicationAllowed,false);
 for(const mutate of [r=>r.schemaVersion="1.0.0",r=>r.runId="wrong",r=>r.reportId="wrong",r=>r.packageHash="f".repeat(64),r=>r.reportHash="f".repeat(64),r=>r.extensionHash="f".repeat(64),r=>r.certificatePayloadHash="f".repeat(64),r=>r.status="pending",r=>r.reportStatus="draft",r=>r.epcJson="{}",r=>r.epcJson=JSON.stringify({...JSON.parse(r.epcJson),industryMetrics:["changed"]})]){const bad=structuredClone(row);mutate(bad);assert.throws(()=>validateEpcPublicationReadback(bad,expected))}
 assert.throws(()=>buildEpcPublishedExtension({}, {}, {}, {}, {}),/FEATURE_OFF/);
});
import {buildEpcBindingSql} from "./epc-d1-publication.mjs";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";

test("actual generated EPC extension+publication SQL executes atomically with exact local readback",()=>{
 const db=new DatabaseSync(":memory:");
 try{
  db.exec("PRAGMA foreign_keys=ON");
  for(const path of ["db/migrations/0001_research_p0.sql","db/migrations/0002_research_runs.sql","research_system/migrations-proposed/0005_research_package_extensions.sql","research_system/migrations-proposed/0006_research_epc_publication_bindings.sql"])db.exec(readFileSync(path,"utf8"));
  const company=db.prepare("INSERT INTO research_companies(id,ticker,market,name,slug,created_at,updated_at) VALUES(?,?,?,?,?,?,?)");
  const report=db.prepare("INSERT INTO research_reports(id,company_id,title,slug,status,version,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)");
  const run=db.prepare("INSERT INTO research_runs VALUES(?,?,?,?,?,?,?,?,?,?,?)");
  company.run("synthetic","synthetic","synthetic","synthetic","synthetic","2026-01-01","2026-01-01");
  report.run("old-report","synthetic","synthetic old","synthetic","published","1.0.0","2026-01-01","2026-01-01");
  run.run("old-run","synthetic","2026-01-01","1.0.0","imported","b".repeat(64),"a".repeat(64),"a".repeat(64),"c".repeat(64),"{}","2026-01-01");
  const old=db.prepare("SELECT * FROM research_runs WHERE id='old-run'").get();
  const p={schemaVersion:"1.1.0",...Object.fromEntries(epcV11Fields.map(k=>[k,[]]))};const e=canonicalEpcExtension(p);
  const expected={schemaVersion:"1.1.0",runId:"new-run",reportId:"new-report",packageHash:"e".repeat(64),reportHash:"d".repeat(64),extensionHash:e.extensionHash,certificatePayloadHash:"f".repeat(64)};
  const binding=buildEpcBindingSql({...expected,epcJson:e.epcJson});
  // Parent plus both versioned children in one local transaction.
  db.exec("BEGIN");
  report.run("new-report","synthetic","synthetic new","synthetic","published","1.1.0","2026-01-01","2026-01-01");
  run.run("new-run","synthetic","2026-01-01","1.1.0","imported",expected.packageHash,"a".repeat(64),"a".repeat(64),expected.reportHash,"{}","2026-01-01");
  db.exec(binding.sql);db.exec("COMMIT");
  const result=db.prepare(binding.readbackSql).all();assert.equal(result.length,1);assert.equal(validateEpcPublicationReadback(result[0],expected).verified,true);
  db.exec("BEGIN");db.exec(binding.sql);db.exec("COMMIT");assert.equal(db.prepare(binding.readbackSql).all().length,1);
  const changed=buildEpcBindingSql({...expected,epcJson:e.epcJson,certificatePayloadHash:"1".repeat(64)});
  db.exec("BEGIN");assert.throws(()=>db.exec(changed.sql));db.exec("ROLLBACK");assert.equal(validateEpcPublicationReadback(db.prepare(binding.readbackSql).all()[0],expected).verified,true);
  assert.deepEqual(db.prepare("SELECT * FROM research_runs WHERE id='old-run'").get(),old);
  db.exec("BEGIN");const wrong=buildEpcBindingSql({...expected,reportId:"other-report",epcJson:e.epcJson});assert.throws(()=>db.exec(wrong.sql));db.exec("ROLLBACK");
  assert.equal(db.prepare(binding.readbackSql).all().length,1);
 }finally{db.close()}
});
