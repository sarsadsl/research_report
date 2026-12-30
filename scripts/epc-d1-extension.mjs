import {canonicalJson,sha256} from "./research-lib.mjs";
import {assertPublicResearch,assertNoVerifierMaterial} from "./public-evidence-guard.mjs";
// Proposed additive representation; production research-import remains V1-only.
export const epcV11Fields=Object.freeze(["industryProfiles","industryMetrics","segmentGroups","estimateCohorts","priceSnapshots","valuationReferences","reportCoverage","sectionEligibility","publicFindings","brokerCoveragePublic","sourcePrivacy","epcContractRealization"]);
export function buildEpcExtensionRecord(pkg,run,{localPreview=false}={}){
 if(pkg?.schemaVersion!=="1.1.0"||localPreview!==true||pkg.report?.status!=="draft"||pkg.report?.visibility!=="unlisted")throw new Error("EPC D1 extension preview disabled or not a private draft");
 if(!run?.id||run.packageHash!==sha256(pkg)||run.companyId!==pkg.company?.id)throw new Error("EPC D1 extension run/package binding mismatch");
 assertPublicResearch(pkg);
 const extension=Object.fromEntries(epcV11Fields.map(k=>{if(!Object.hasOwn(pkg,k))throw new Error("EPC extension field absent: "+k);return[k,pkg[k]]}));
 assertNoVerifierMaterial(extension,"EPC D1 public extension");
 return {runId:run.id,schemaVersion:pkg.schemaVersion,packageHash:run.packageHash,epcJson:canonicalJson(extension),previewOnly:true};
}
export function readEpcExtensionRecord(record,expectedPackageHash,{localPreview=false}={}){
 if(localPreview!==true||record?.previewOnly!==true||record.schemaVersion!=="1.1.0"||record.packageHash!==expectedPackageHash)throw new Error("EPC extension reader hash/version gate");
 const data=JSON.parse(record.epcJson);if(Object.keys(data).length!==epcV11Fields.length||epcV11Fields.some(k=>!Object.hasOwn(data,k)))throw new Error("EPC extension coverage mismatch");assertNoVerifierMaterial(data,"EPC extension readback");return data;
}
