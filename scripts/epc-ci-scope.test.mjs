import test from "node:test";
import assert from "node:assert/strict";
import {classifyPush} from "./ci-scope.mjs";

test("disabled exact EPC code/schema proposal stages only, never D1 or guessed release",()=>{
 const paths=["db/research-schema.ts","scripts/report-renderer.mjs","scripts/epc-formal-render.mjs","scripts/epc-certificate.mjs","scripts/epc-d1-publication.mjs","scripts/epc-d1-atomic-transport.mjs","research_system/schemas/research-certificate-v1.1.schema.json","research_system/migrations-proposed/0006_research_epc_publication_bindings.sql","verification/epc_formal_approval.py"];
 assert.deepEqual(classifyPush(paths),{kind:"staging",slug:""});
 for(const p of ["db/migrations/9999.sql","scripts/epc-unknown.mjs","research_system/migrations-proposed/unknown.sql","public/research/reports/other.html","db/seed/9999.sql"])assert.throws(()=>classifyPush([...paths,p]));
 assert.deepEqual(classifyPush([...paths,"research/synthetic-9999/research-package.json"]),{kind:"publish",slug:"synthetic-9999"});
});
