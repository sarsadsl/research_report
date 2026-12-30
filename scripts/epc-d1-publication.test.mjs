import test from "node:test";
import assert from "node:assert/strict";
import {canonicalEpcExtension,validateEpcPublicationReadback,buildEpcPublishedExtension} from "./epc-d1-publication.mjs";
import {epcV11Fields} from "./epc-d1-extension.mjs";

test("synthetic local extension readback has exact signed expected binding, production off",()=>{
 const p={schemaVersion:"1.1.0",...Object.fromEntries(epcV11Fields.map(k=>[k,[]]))};
 const data=canonicalEpcExtension(p),expected={schemaVersion:"1.1.0",runId:"synthetic-run",reportId:"synthetic-report",reportVersion:"1.1.0",packageHash:"a".repeat(64),reportHash:"b".repeat(64),extensionHash:data.extensionHash,certificatePayloadHash:"c".repeat(64)};
 const row={...expected,epcJson:data.epcJson,status:"imported",reportStatus:"published",currentReportStatus:"published",currentReportVersion:"1.1.0",currentRevision:1};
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
  const expected={schemaVersion:"1.1.0",runId:"new-run",reportId:"new-report",reportVersion:"1.1.0",packageHash:"e".repeat(64),reportHash:"d".repeat(64),extensionHash:e.extensionHash,certificatePayloadHash:"f".repeat(64)};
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
  const version2={...expected,runId:"second-run",reportVersion:"1.1.1",packageHash:"1".repeat(64),reportHash:"2".repeat(64),certificatePayloadHash:"3".repeat(64)};
  const second=buildEpcBindingSql({...version2,epcJson:e.epcJson});
  const secondRun={id:version2.runId,companyId:"synthetic",asOfDate:"2026-01-02",researchVersion:version2.reportVersion,status:"imported",packageHash:version2.packageHash,sourceHash:"b".repeat(64),seedHash:"c".repeat(64),reportHash:version2.reportHash,rowCounts:{},importedAt:"2026-01-02"};
  const tx=action=>{db.exec("BEGIN");try{action();db.exec("COMMIT")}catch(err){db.exec("ROLLBACK");throw err}};
  const advance=()=>db.exec("UPDATE research_reports SET version='1.1.1',title='revision2' WHERE id='new-report'");
  const broken=buildEpcBindingSql({...version2,reportId:"wrong",epcJson:e.epcJson});
  assert.throws(()=>tx(()=>{advance();db.exec(runRecordSql(secondRun,{immutableVersioned:true}));db.exec(broken.sql)}));
  assert.equal(db.prepare("SELECT version FROM research_reports WHERE id='new-report'").get().version,"1.1.0");
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM research_runs WHERE id='second-run'").get().n,0);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM research_package_extensions WHERE run_id='second-run'").get().n,0);
  tx(()=>{advance();db.exec(runRecordSql(secondRun,{immutableVersioned:true}));db.exec(second.sql)});
  const imported=db.prepare("SELECT imported_at FROM research_runs WHERE id='second-run'").get().imported_at;
  tx(()=>{advance();db.exec(runRecordSql({...secondRun,importedAt:"2026-01-03"},{immutableVersioned:true}));db.exec(second.sql)});
  assert.equal(db.prepare("SELECT imported_at FROM research_runs WHERE id='second-run'").get().imported_at,imported);
  assert.equal(db.prepare(binding.readbackSql).all().length,0);
  const archive=db.prepare(binding.historicalReadbackSql).get();
  assert.equal(validateEpcPublicationReadback(archive,expected,{historicalOnly:true}).verified,true);
  assert.throws(()=>validateEpcPublicationReadback(archive,expected));
  assert.equal(validateEpcPublicationReadback(db.prepare(second.readbackSql).get(),version2).verified,true);
  const conflict={...version2,runId:"conflict-run",packageHash:"4".repeat(64),reportHash:"5".repeat(64)};
  assert.throws(()=>tx(()=>{db.exec(runRecordSql({...secondRun,id:conflict.runId,packageHash:conflict.packageHash,reportHash:conflict.reportHash},{immutableVersioned:true}));db.exec(buildEpcBindingSql({...conflict,epcJson:e.epcJson}).sql)}));
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM research_package_extension_publications").get().n,2);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM research_runs WHERE id='conflict-run'").get().n,0);
  for(const sql of ["DELETE FROM research_package_extension_publications WHERE run_id='new-run'","UPDATE research_reports SET version='1.1.0' WHERE id='new-report'","UPDATE research_reports SET slug='wrong' WHERE id='new-report'","UPDATE research_runs SET imported_at='changed' WHERE id='new-run'","UPDATE research_runs SET source_hash='changed' WHERE id='second-run'"])assert.throws(()=>db.exec(sql));
 }finally{db.close()}
});

import {runRecordSql} from "./research-import-lib.mjs";
import {prepareEpcAtomicBatch,validateEpcAtomicResult,validateEpcAtomicTarget,executeEpcAtomicBatch} from "./epc-d1-atomic-transport.mjs";
test("REST atomic batch planning: exact quoted semicolon/comments, limits, tail, target and feature off",async()=>{
 const valid="PRAGMA foreign_keys = ON;\nINSERT INTO research_reports VALUES('a;--b''c'); -- comment;\nINSERT INTO research_runs VALUES('r');\nINSERT INTO research_package_extensions VALUES('e');INSERT INTO research_package_extension_publications VALUES('p');";
 const plan=prepareEpcAtomicBatch(valid);
 assert.deepEqual(JSON.parse(plan.body).batch.map(x=>x.sql),["INSERT INTO research_reports VALUES('a;--b''c')","INSERT INTO research_runs VALUES('r')","INSERT INTO research_package_extensions VALUES('e')","INSERT INTO research_package_extension_publications VALUES('p')"]);
 for(const sql of [valid.replace("PRAGMA foreign_keys = ON;","BEGIN;"),valid.replace("INSERT INTO research_runs","DELETE FROM research_runs"),valid.replace("INSERT INTO research_reports","INSERT INTO other_table"),valid+"UPDATE research_reports SET title='x';",valid.replace("'r'","'"+"x".repeat(100001)+"'"),valid.replace("'p'","'p"),valid.replace("INSERT INTO research_runs VALUES('r');","")])assert.throws(()=>prepareEpcAtomicBatch(sql));
 const response={success:true,result:Array.from({length:4},()=>({success:true}))};
 validateEpcAtomicResult(response,4);
 for(const bad of [{...response,success:false},{...response,result:[]},{...response,result:[...response.result.slice(0,3),{success:false}]}])assert.throws(()=>validateEpcAtomicResult(bad,4));
 const env={CLOUDFLARE_ACCOUNT_ID:"a".repeat(32),D1_DATABASE_ID:"12345678-1234-1234-1234-123456789abc",CLOUDFLARE_API_TOKEN:"synthetic-only"};
 const config={d1_databases:[{binding:"RESEARCH_DB",database_name:"example",database_id:env.D1_DATABASE_ID}]};
 validateEpcAtomicTarget("example",config,env);
 assert.throws(()=>validateEpcAtomicTarget("wrong",config,env));
 assert.throws(()=>validateEpcAtomicTarget("example",config,{...env,D1_DATABASE_ID:"wrong"}));
 await assert.rejects(executeEpcAtomicBatch({sql:valid,database:"example",config,env}),/FEATURE_OFF/);
});
