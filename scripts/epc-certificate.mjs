import {createHash,verify as edVerify} from "node:crypto";
import {canonicalJson,sha256} from "./research-lib.mjs";
import {assertNoVerifierMaterial} from "./public-evidence-guard.mjs";

export const EPC_CERTIFICATE_ACTIVATION=false;
export const EPC_CERTIFICATE_SCHEMA_VERSION="1.1.0";
export const EPC_FORMAL_POLICY_VERSION="1.1.0-epc-formal";
const H=/^[a-f0-9]{64}$/;
const HASH_FIELDS=["packageHash","manifestHash","profileHash","sourceHash","reportHash","policyHash","verifierCodeHash","evidenceHash","recomputeHash","checksHash","reviewRecordHash","promptSha256","responseSha256"];
const EPC_HASHES=["epcSourceReceiptHash","epcScopeHash","epcUnitPlanHash","extractorCodeManifestHash","sourceContextHash","configuredProfileHash","routeTelemetryHash","epcExtensionHash"];
const ALL_FIELDS=["schemaVersion","packageSchemaVersion","policyVersion","slug","status","deterministicStatus","modelInvoked","model","reviewProvider","assuranceLevel","fallbackReason","agyVersion","reviewerVersion","reviewedAtUtc","packageVersion","reportVersion","asOfDate",...HASH_FIELDS,"findingCounts","epcBinding"];
const exactKeys=(value,keys)=>value&&typeof value==="object"&&!Array.isArray(value)&&Object.keys(value).length===keys.length&&keys.every(k=>Object.hasOwn(value,k));
const require=(ok,code)=>{if(!ok)throw new Error(code)};
const count=(n)=>Number.isInteger(n)&&n>=0;
const positive=(n)=>count(n)&&n>0;

export function validateEpcCertificatePayload(payload,expected){
 require(exactKeys(payload,ALL_FIELDS),"EPC_CERTIFICATE_PAYLOAD_FIELDS");
 require(payload.schemaVersion===EPC_CERTIFICATE_SCHEMA_VERSION&&payload.packageSchemaVersion==="1.1.0"&&payload.policyVersion===EPC_FORMAL_POLICY_VERSION,"EPC_CERTIFICATE_VERSION");
 require(/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(payload.slug)&&["PASS","PASS_WITH_P2"].includes(payload.status)&&payload.deterministicStatus==="PASS"&&payload.modelInvoked===true&&payload.model==="gpt-6-luna"&&payload.reviewProvider==="codex-primary"&&payload.assuranceLevel==="internal-primary-review"&&payload.fallbackReason===""&&payload.agyVersion===""&&/^codex(?:-cli)? [0-9][a-zA-Z0-9.+-]*$/.test(payload.reviewerVersion),"EPC_CERTIFICATE_REVIEW_PROVENANCE");
 require(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$/.test(payload.reviewedAtUtc)&&Number.isFinite(Date.parse(payload.reviewedAtUtc))&&/^\d{4}-\d{2}-\d{2}$/.test(payload.asOfDate)&&[payload.packageVersion,payload.reportVersion].every(v=>typeof v==="string"&&v.length>0&&!/draft|preview/i.test(v)),"EPC_CERTIFICATE_FORMAL_VERSION_DATE");
 require(HASH_FIELDS.every(k=>H.test(payload[k])),"EPC_CERTIFICATE_HASH_FIELDS");
 const counts=payload.findingCounts;
 require(exactKeys(counts,["P0","P1","P2","P3"])&&Object.values(counts).every(count)&&counts.P0===0&&counts.P1===0&&(payload.status==="PASS"?counts.P2===0:counts.P2>0),"EPC_CERTIFICATE_FINDING_POLICY");
 const b=payload.epcBinding;
 require(exactKeys(b,[...EPC_HASHES,"completedBatches","epcUnitCount","epcReferenceCount","reviewReasoningEffort","reviewRoutePolicy","requestedServiceTier","observedServiceTier"])&&EPC_HASHES.every(k=>H.test(b[k]))&&positive(b.completedBatches)&&positive(b.epcUnitCount)&&b.completedBatches>=b.epcUnitCount&&positive(b.epcReferenceCount)&&b.reviewReasoningEffort==="max"&&b.reviewRoutePolicy==="research-routing-pilot-v1"&&b.requestedServiceTier==="priority"&&(b.observedServiceTier===null||b.observedServiceTier==="priority"),"EPC_CERTIFICATE_TYPED_REVIEW_BINDING");
 // The expected object is built independently by the future controller from
 // actual exact package/HTML/current review and no-inference revalidation.
 require(expected&&expected.formalSchemaVersion==="1.1.0"&&expected.slug===payload.slug&&expected.packageVersion===payload.packageVersion&&expected.reportVersion===payload.reportVersion&&expected.asOfDate===payload.asOfDate&&HASH_FIELDS.every(k=>payload[k]===expected.hashes?.[k])&&EPC_HASHES.every(k=>b[k]===expected.epcBinding?.[k])&&["completedBatches","epcUnitCount","epcReferenceCount","reviewReasoningEffort","reviewRoutePolicy","requestedServiceTier","observedServiceTier"].every(k=>b[k]===expected.epcBinding?.[k]),"EPC_CERTIFICATE_CURRENT_ARTIFACT_BINDING");
 assertNoVerifierMaterial(payload,"EPC certificate public hash-only payload");
 return {valid:true,formalReleaseAllowed:false};
}
export function verifyEpcCertificateEnvelope(cert,publicKey,expected){
 require(exactKeys(cert,["schemaVersion","algorithm","keyId","payloadHash","payload","signature"])&&cert.schemaVersion===EPC_CERTIFICATE_SCHEMA_VERSION&&cert.algorithm==="Ed25519"&&publicKey?.asymmetricKeyType==="ed25519","EPC_CERTIFICATE_ENVELOPE");
 const keyId="ed25519-"+createHash("sha256").update(publicKey.export({type:"spki",format:"der"})).digest("hex").slice(0,16);
 require(cert.keyId===keyId&&H.test(cert.payloadHash),"EPC_CERTIFICATE_TRUSTED_KEY");
 const bytes=Buffer.from(canonicalJson(cert.payload),"utf8"),sig=Buffer.from(String(cert.signature),"base64");
 require(createHash("sha256").update(bytes).digest("hex")===cert.payloadHash&&sig.length===64&&edVerify(null,bytes,publicKey,sig),"EPC_CERTIFICATE_ED25519");
 validateEpcCertificatePayload(cert.payload,expected);
 return {cryptographicallyValid:true,formalReleaseAllowed:false};
}
export function assertEpcNewSignReplay(review,replay,expected){
 require(EPC_CERTIFICATE_ACTIVATION===true,"EPC_CERTIFICATE_FORMAL_FEATURE_OFF");
 require(review?.schemaVersion==="1.1.0"&&review.modelInvoked===true&&review.reviewProvider==="codex-primary"&&review.model==="gpt-6-luna"&&["PASS","PASS_WITH_P2"].includes(review.status)&&review.deterministicStatus==="PASS","EPC_CERTIFICATE_ACTUAL_REVIEW_REQUIRED");
 require(replay?.ok===true&&replay.newTransportCalls===0&&replay.reviewRecordHash===expected.hashes.reviewRecordHash&&replay.completedBatches===expected.epcBinding.completedBatches&&review.reviewExecution?.plannedBatches===replay.completedBatches&&review.reviewExecution?.completedBatches===replay.completedBatches&&replay.epcScopeHash===expected.epcBinding.epcScopeHash&&replay.epcReceiptHash===expected.epcBinding.epcSourceReceiptHash&&replay.epcUnitCount===expected.epcBinding.epcUnitCount,"EPC_CERTIFICATE_EXACT_REPLAY_REQUIRED");
 require(review.findingSummary?.P0===0&&review.findingSummary?.P1===0&&review.hashes?.packageHash===expected.hashes.packageHash&&review.reviewedReportHash===expected.hashes.reportHash&&review.hashes?.epcScopeHash===expected.epcBinding.epcScopeHash&&review.hashes?.epcReceiptHash===expected.epcBinding.epcSourceReceiptHash&&review.promptSha256===expected.hashes.promptSha256&&review.responseSha256===expected.hashes.responseSha256,"EPC_CERTIFICATE_CURRENT_REVIEW_BINDING");
 return {verified:true,signingAllowed:false};
}
