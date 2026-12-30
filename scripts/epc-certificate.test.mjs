import test from "node:test";
import assert from "node:assert/strict";
import {generateKeyPairSync,createHash,sign} from "node:crypto";
import {canonicalJson} from "./research-lib.mjs";
import {verifyEpcCertificateEnvelope,assertEpcNewSignReplay,validateEpcCertificatePayload} from "./epc-certificate.mjs";

test("synthetic v1.1 Ed25519 extension; actual production signing stays disabled",()=>{
 const {publicKey,privateKey}=generateKeyPairSync("ed25519");
 const h="a".repeat(64),hashes=Object.fromEntries(["packageHash","manifestHash","profileHash","sourceHash","reportHash","policyHash","verifierCodeHash","evidenceHash","recomputeHash","checksHash","reviewRecordHash","promptSha256","responseSha256"].map(k=>[k,h]));
 const epcBinding=Object.fromEntries(["epcSourceReceiptHash","epcScopeHash","epcUnitPlanHash","extractorCodeManifestHash","sourceContextHash","configuredProfileHash","routeTelemetryHash","epcExtensionHash"].map(k=>[k,h]));
 Object.assign(epcBinding,{completedBatches:2,epcUnitCount:1,epcReferenceCount:2,reviewReasoningEffort:"max",reviewRoutePolicy:"research-routing-pilot-v1",requestedServiceTier:"priority",observedServiceTier:null});
 const payload={schemaVersion:"1.1.0",packageSchemaVersion:"1.1.0",policyVersion:"1.1.0-epc-formal",slug:"synthetic-report",status:"PASS",deterministicStatus:"PASS",modelInvoked:true,model:"gpt-6-luna",reviewProvider:"codex-primary",assuranceLevel:"internal-primary-review",fallbackReason:"",agyVersion:"",reviewerVersion:"codex-cli 1.2.3",reviewedAtUtc:"2026-12-01T00:00:00Z",packageVersion:"1.1.0",reportVersion:"1.1.0",asOfDate:"2026-12-01",...hashes,findingCounts:{P0:0,P1:0,P2:0,P3:0},epcBinding};
 const expected={formalSchemaVersion:"1.1.0",slug:payload.slug,packageVersion:payload.packageVersion,reportVersion:payload.reportVersion,asOfDate:payload.asOfDate,hashes,epcBinding};
 function envelope(p){const bytes=Buffer.from(canonicalJson(p));return{schemaVersion:"1.1.0",algorithm:"Ed25519",keyId:"ed25519-"+createHash("sha256").update(publicKey.export({type:"spki",format:"der"})).digest("hex").slice(0,16),payloadHash:createHash("sha256").update(bytes).digest("hex"),payload:p,signature:sign(null,bytes,privateKey).toString("base64")};}
 assert.deepEqual(verifyEpcCertificateEnvelope(envelope(payload),publicKey,expected),{cryptographicallyValid:true,formalReleaseAllowed:false});
 // All generated signatures are ephemeral SYNTHETIC test-only, never stored.
 for(const mutate of [p=>delete p.epcBinding,p=>p.modelInvoked=false,p=>p.deterministicStatus="BLOCKED",p=>p.epcBinding.epcUnitCount=3,p=>p.epcBinding.epcScopeHash="b".repeat(64),p=>p.epcBinding.epcSourceReceiptHash="b".repeat(64),p=>p.reportHash="b".repeat(64),p=>p.findingCounts.P1=1,p=>p.epcBinding.reviewReasoningEffort="high",p=>p.epcBinding.observedServiceTier="standard",p=>p.schemaVersion="1.0.0",p=>p.packageVersion="draft",p=>p.epcBinding.privateBrokerUrl="https://example.invalid/private"]){const q=structuredClone(payload);mutate(q);assert.throws(()=>verifyEpcCertificateEnvelope(envelope(q),publicKey,expected));}
 const tamper=envelope(payload);tamper.payload.status="PASS_WITH_P2";assert.throws(()=>verifyEpcCertificateEnvelope(tamper,publicKey,expected),/ED25519/);
 assert.throws(()=>assertEpcNewSignReplay({}, {}, expected),/FEATURE_OFF/);
});
import {runSignCommand,runVerifyCommand} from "./research-certificate.mjs";
import {mkdtemp,mkdir,writeFile,rm} from "node:fs/promises";
import {join} from "node:path";
import {tmpdir} from "node:os";
test("actual new-sign command rejects v1.1 synthetic draft before key access",async()=>{
 const root=await mkdtemp(join(tmpdir(),"epc-synthetic-sign-"));
 const slug="synthetic-epc";const dir=join(root,"research",slug);await mkdir(dir,{recursive:true});
 try{
   await writeFile(join(dir,"research-package.json"),JSON.stringify({schemaVersion:"1.1.0",report:{status:"draft"}}));
   await assert.rejects(runSignCommand({root,slug,review:"not-present",privateKey:"not-present"}),/EPC v1.1 formal signing feature is disabled/);
   // Fake envelope never becomes a valid certificate just because a public key exists.
   const {publicKey}=generateKeyPairSync("ed25519");const cert=join(dir,"verification-certificate.json");
   await writeFile(cert,JSON.stringify({schemaVersion:"1.1.0",algorithm:"Ed25519"}));
   await assert.rejects(runVerifyCommand({root,slug,certificate:cert,env:{RESEARCH_VERIFICATION_PUBLIC_KEY:publicKey.export({type:"spki",format:"pem"})}}),/EPC v1.1 formal verification feature is disabled/);
 }finally{await rm(root,{recursive:true,force:true})}
});
