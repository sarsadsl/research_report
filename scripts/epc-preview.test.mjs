import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import {tmpdir} from "node:os";
import {join,resolve} from "node:path";
import {spawnSync} from "node:child_process";
import {renderEpcDraft} from "./report-renderer.mjs";
import {exportStandaloneReport} from "./report-exporter.mjs";

test("EPC preview requires explicit feature, draft/unlisted and primary profile",()=>{
  const p={schemaVersion:"1.1.0",report:{status:"draft",visibility:"unlisted"}};
  assert.throws(()=>renderEpcDraft(p,"full-research",{}),/disabled/);
  assert.throws(()=>renderEpcDraft({...p,report:{status:"published",visibility:"public"}},"full-research",{},{feature:true}),/non-draft/);
  assert.throws(()=>renderEpcDraft(p,"full-research",{layout:"research-standard-v2"},{feature:true}),/profile required/);
});
test("ordinary materialization and export cannot publish or mistake v1.1 draft for prior v1",async()=>{
  const root=await fs.mkdtemp(join(tmpdir(),"epc-version-gate-"));const repo=resolve(".");const slug="test-epc-9999";const dir=join(root,"research",slug);await fs.mkdir(dir,{recursive:true});
  try{
    await fs.writeFile(join(dir,"research-package.json"),JSON.stringify({schemaVersion:"1.1.0",company:{slug},report:{status:"draft",visibility:"unlisted"}}));
    await fs.writeFile(join(dir,"manifest.json"),JSON.stringify({slug,output:{standalone:true}}));await fs.writeFile(join(dir,"report-profiles.json"),JSON.stringify({schemaVersion:"1.0.0",profiles:{}}));
    const r=spawnSync(process.execPath,[join(repo,"scripts/materialize-reports.mjs"),slug],{cwd:root,encoding:"utf8"});assert.notEqual(r.status,0);assert.match(r.stderr,/non-v1 formal materialization is disabled/);
    await assert.rejects(exportStandaloneReport({rootDir:root,slug,materialize:false}),/Non-v1 formal standalone export disabled/);
    await assert.rejects(fs.stat(join(root,"public")),{code:"ENOENT"});
  }finally{for(const name of ["research-package.json","manifest.json","report-profiles.json"])await fs.rm(join(dir,name),{force:true});await fs.rmdir(dir);await fs.rmdir(join(root,"research"));await fs.rmdir(root)}
});

import {assertPublicResearch} from "./public-evidence-guard.mjs";
const examples=[["lk-6139","6139","lk-2024q1-official","https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2024/QuartRP202401.pdf","b2dc8f6ab8a2aa66a50d65f668341a3228e98788c8d8e164d66d712933d80185","2026-12-30",null,["2023Q1","2024Q1"]],["lk-6139","6139","lk-2024q2-official","https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2024/QuartRP202402.pdf","af28a205efcfdd74150789c6c9083ebf8f97136469e01e6705c43130614695ee","2026-12-30",null,["2023Q2","2024Q2","2023YTDQ2","2024YTDQ2"]],["lk-6139","6139","lk-2024q3-official","https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2024/QuartRP202403.pdf","606498fde82d68a96fe35812144f45c15201dbdcd3474996b6da335ae298f9f4","2026-12-30",null,["2023Q3","2024Q3","2023YTDQ3","2024YTDQ3"]],["lk-6139","6139","lk-investor-20261224","https://www.lkeng.com.tw/uploads/images/InvestorRelations/InvestorConference/IC_20261224.pdf","809ba2d259ae89c270cd4b9e423eb24a58b009eca7f329e17295bf3d8f348e6d","2026-12-30","2026-12-24",["2026YTDQ3","2026-11","2026-12-24"]],["acter-5536","5536","acter-5536-acter-2024q3","https://www.acter.com.tw/investors/financial-report/report/download/g5Y/%E8%81%96%E6%9A%89113Q3%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1%E7%94%A8%E5%8D%B0.pdf","4345ba7d0ea10067f903eb1345af694c2105ee0e4a7b2cfec8cdccd3426a2711","2026-12-30",null,["2023Q3","2024Q3","2023YTDQ3","2024YTDQ3"]],["acter-5536","5536","acter-5536-official-close-2026-12-29","https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes","ceedf1a44c7cb3b00799153686a660981788611104286f42d20098ecd16d3dca","2026-12-30",null,["2026-12-29"]],["acter-5536","5536","acter-5536-official-pe-2026-12-29","https://www.tpex.org.tw/openapi/v1/tpex_mainboard_peratio_analysis","a9dc7f23460bbbb5eaa0f4154e0fa112e87e7505231db722bdf1c02dbdaed952","2026-12-30",null,["2026-12-29"]],["lk-6139","6139","lk-6139-issuer-monthly-2025-reconciliation","https://www.lkeng.com.tw/tw/finance/month/2025%E5%B9%B4","0a8e6ecf8000b72d42a8946f122774af70b595008972ce5b321ecbbc4b016fcc","2026-12-30",null,["2025-01","2025-02","2025-03","2025-04","2025-05","2025-06","2025-07","2025-08","2025-09","2025-10","2025-11","2025-12","2025FY"]],["lk-6139","6139","lk-6139-fy2025-board-revenue-confirmation","https://www.lkeng.com.tw/tw/news/content/%E5%85%AC%E5%91%8A%E6%9C%AC%E5%85%AC%E5%8F%B8114%E5%B9%B4%E7%AC%AC4%E5%AD%A3%E5%90%88%E4%BD%B5%E8%B2%A1%E5%8B%99%E5%A0%B1%E5%91%8A%E6%A5%AD%E7%B6%93%E6%8F%90%E5%A0%B1%E8%91%A3%E4%BA%8B%E6%9C%83%E9%80%9A%E9%81%8E","2ad03b09d97717b4f00137aa041fe7c8d9d03831a5c2581a220adf258279dff6","2026-12-30","2026-03-13",["2025FY"]]];
test("nine new EPC originals are exact V1.1 aliases, not V1 or broad domain exceptions",()=>{
 for(const [slug,ticker,id,url,hash,accessed,published,coveredPeriods] of examples){
  const good={schemaVersion:"1.1.0",company:{slug,ticker},sources:[{id,url,notes:hash,accessedDate:accessed,publishedDate:published,coveredPeriods,evidenceClass:"official"}]};
  assert.doesNotThrow(()=>assertPublicResearch(good));
  for(const mutate of [p=>p.schemaVersion="1.0.0",p=>p.company.slug="other",p=>p.company.ticker="9999",p=>p.sources[0].id="other",p=>p.sources[0].url+="?x",p=>p.sources[0].notes="f".repeat(64),p=>p.sources[0].accessedDate="2026-12-31",p=>p.sources[0].publishedDate="2026-12-31",p=>p.sources[0].coveredPeriods=["wrong"],p=>p.sources[0].evidenceClass="market_consensus",p=>p.sources[0].visibility="private"]){let bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/)}
 }
});
import {readFile as asyncReadFile} from "node:fs/promises";
test("actual v1.1 formal render, import and versioned generator CLI fail before output/Cloudflare while feature off",async()=>{
 const root=await fs.mkdtemp(join(tmpdir(),"epc-formal-feature-off-"));const slug="synthetic-epc";const repo=resolve(".");const dir=join(root,"research",slug);await fs.mkdir(dir,{recursive:true});
 const schemas=join(root,"research_system","schemas");await fs.mkdir(schemas,{recursive:true});
 try{
  await fs.writeFile(join(dir,"research-package.json"),JSON.stringify({schemaVersion:"1.1.0",company:{slug},report:{status:"published",visibility:"public"}}));
  await fs.writeFile(join(dir,"manifest.json"),JSON.stringify({slug}));
  for(const f of ["research-manifest-v1.schema.json","research-package-v1.schema.json"])await fs.writeFile(join(schemas,f),await asyncReadFile(join(repo,"research_system","schemas",f)));
  const render=spawnSync(process.execPath,[join(repo,"scripts/epc-formal-render.mjs"),slug],{cwd:root,encoding:"utf8"});assert.notEqual(render.status,0);assert.match(render.stderr,/formal render feature off/);
  const generate=spawnSync(process.execPath,[join(repo,"scripts/research-generate.mjs"),slug],{cwd:root,encoding:"utf8"});assert.notEqual(generate.status,0);assert.match(generate.stderr,/formal build feature off/);
  const imp=spawnSync(process.execPath,[join(repo,"scripts/research-import.mjs"),slug,"--local"],{cwd:root,encoding:"utf8"});assert.notEqual(imp.status,0);assert.match(imp.stderr,/formal build feature off/);
  await assert.rejects(fs.stat(join(root,"public")),{code:"ENOENT"});await assert.rejects(fs.stat(join(root,"db")),{code:"ENOENT"});
 }finally{await fs.rm(root,{force:true,recursive:true})}
});
