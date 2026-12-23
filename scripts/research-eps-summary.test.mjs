
import test from "node:test";
import assert from "node:assert/strict";
import {loadSummary,extractForecasts} from "./research-eps-summary.mjs";
const expected={
"delta-2308":[9.04,[68.79]],
"liteon-2301":[3.27,[14.69]],
"avc-3017":[29.32,[167.59,160.22]],
"mpi-6223":[19.18,[113.22]],
"emc-2383":[40.47,[318.33]],
"lk-6139":[15.33,[90.83]],
};
for(const [slug,[eps,forecast]] of Object.entries(expected))test(slug,async()=>{
 const x=await loadSummary(process.cwd(),slug);
 assert.equal(x.summary.actual.eps,eps);
 assert.equal(x.summary.actual.period,"2026Q3");
 assert.equal(x.summary.headlineYear,2027);
 assert.deepEqual(x.summary.forecasts.filter(x=>x.year===2027).map(x=>x.eps),forecast);
});
test("reject arbitrary malformed median",()=>{
 const h='<table class="research-table anonymous-broker-eps"><thead><tr><th>年度</th><th>預估來源類型</th><th>有效樣本數</th><th>EPS 中位數（元）</th></tr></thead><tbody><tr><td>2027F</td><td>內資券商</td><td>1 家</td><td>99.00</td></tr></tbody></table>';
 assert.throws(()=>extractForecasts(h),/Unqualified/);
 assert.throws(()=>extractForecasts(h.replace("1 家","2 家").replace("內資券商","某私人券商")),/Unexpected/);
 assert.deepEqual(extractForecasts("unrelated 2027F 99.00"),[]);
});

import {isEpsSummaryOnly} from "./ci-scope.mjs";
import {generateKeyPairSync, sign, createHash} from "node:crypto";
import {verifyPublishedSignature} from "./research-eps-summary.mjs";
import {canonicalJson,sha256} from "./research-lib.mjs";
test("scope isolates signed report changes",()=>{
 const scope=["db/migrations/0005_research_eps_summary.sql","scripts/research-eps-summary.mjs","lib/research/repository.ts"];
 assert.equal(isEpsSummaryOnly(scope),true);
 assert.equal(isEpsSummaryOnly([...scope,"public/research/reports/mpi-6223.html"]),false);
 assert.equal(isEpsSummaryOnly([...scope,"research/mpi-6223/research-package.json"]),false);
});
test("only trusted authentic published signature",()=>{
 const {privateKey,publicKey}=generateKeyPairSync("ed25519");
 const pem=publicKey.export({type:"spki",format:"pem"});
 const payload={modelInvoked:true,findingCounts:{P0:0,P1:0,P2:0,P3:0},status:"PASS",deterministicStatus:"PASS",reportHash:"a".repeat(64)};
 const envelope={algorithm:"Ed25519",schemaVersion:"1.0.0",keyId:"ed25519-"+createHash("sha256").update(publicKey.export({type:"spki",format:"der"})).digest("hex").slice(0,16),payload,payloadHash:sha256(canonicalJson(payload)),signature:sign(null,Buffer.from(canonicalJson(payload)),privateKey).toString("base64")};
 verifyPublishedSignature(envelope,pem);
 assert.throws(()=>verifyPublishedSignature({...envelope,payload:{...payload,reportHash:"b".repeat(64)}},pem));
 assert.throws(()=>verifyPublishedSignature(envelope,generateKeyPairSync("ed25519").publicKey.export({type:"spki",format:"pem"})));
});
