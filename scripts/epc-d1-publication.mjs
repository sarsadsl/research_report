import {canonicalJson,sha256} from "./research-lib.mjs";
import {assertPublicResearch,assertNoVerifierMaterial} from "./public-evidence-guard.mjs";
import {epcV11Fields} from "./epc-d1-extension.mjs";
import {verifyEpcCertificateEnvelope,EPC_CERTIFICATE_ACTIVATION} from "./epc-certificate.mjs";

// OFF until genuine current signer and remote migration/replay are authorized.
export const EPC_D1_PUBLICATION_ACTIVATION=false;
// Enable only after the existing remote D1 transport is proved atomic on an isolated database; local SQLite success is not remote evidence.
export const EPC_REMOTE_ATOMIC_IMPORT_CONFIRMED=false;
const H=/^[0-9a-f]{64}$/;
const require=(ok,code)=>{if(!ok)throw new Error(code)};
export function canonicalEpcExtension(pkg){
 require(pkg?.schemaVersion==="1.1.0","EPC_D1_SCHEMA");
 const data=Object.fromEntries(epcV11Fields.map(k=>{require(Object.hasOwn(pkg,k),"EPC_D1_FIELD_MISSING");return[k,pkg[k]]}));
 assertNoVerifierMaterial(data,"EPC versioned extension");
 return {epcJson:canonicalJson(data),extensionHash:sha256(data)};
}
export function validateEpcPublicationReadback(row,expected,{historicalOnly=false}={}){
 require(row&&expected&&expected.schemaVersion==="1.1.0","EPC_D1_EXPECTED_VERSION");
 require(["packageHash","reportHash","extensionHash","certificatePayloadHash"].every(k=>H.test(expected[k])&&row[k]===expected[k])&&row.runId===expected.runId&&row.reportId===expected.reportId&&typeof expected.reportVersion==="string"&&expected.reportVersion.length>0&&row.reportVersion===expected.reportVersion&&row.schemaVersion==="1.1.0"&&row.status==="imported"&&row.reportStatus==="published"&&(historicalOnly||(Number(row.currentRevision)===1&&row.currentReportVersion===expected.reportVersion&&row.currentReportStatus==="published")),"EPC_D1_REPORT_RUN_CERT_BINDING");
 const data=JSON.parse(row.epcJson);
 require(Object.keys(data).length===epcV11Fields.length&&epcV11Fields.every(k=>Object.hasOwn(data,k))&&sha256(data)===expected.extensionHash&&canonicalJson(data)===row.epcJson,"EPC_D1_EXTENSION_HASH_COVERAGE");
 assertNoVerifierMaterial(data,"EPC versioned readback");return {data,verified:true,historicalOnly,publicationAllowed:false};
}
export function buildEpcPublishedExtension(pkg,run,cert,publicKey,expected){
 require(EPC_D1_PUBLICATION_ACTIVATION===true&&EPC_CERTIFICATE_ACTIVATION===true,"EPC_D1_PUBLICATION_FEATURE_OFF");
 require(pkg?.schemaVersion==="1.1.0"&&pkg.report?.status==="published"&&pkg.report?.visibility==="listed"&&run.status==="imported"&&run.companyId===pkg.company.id&&run.researchVersion===pkg.report.version&&run.packageHash===sha256(pkg),"EPC_D1_FORMAL_PACKAGE_RUN_BINDING");
 const checked=verifyEpcCertificateEnvelope(cert,publicKey,expected);require(checked.cryptographicallyValid,"EPC_D1_CERTIFICATE_INVALID");
 const {epcJson,extensionHash}=canonicalEpcExtension(pkg);
 require(cert.payload.packageHash===run.packageHash&&cert.payload.reportHash===run.reportHash&&cert.payload.reportVersion===run.researchVersion&&cert.payload.epcBinding.epcExtensionHash===extensionHash,"EPC_D1_SIGNED_EXTENSION_HASH");
 assertPublicResearch(pkg);
 // Caller must append both SQL statements to the exact existing report import
 // transaction, then require exactly one independent readback row before deployment.
 // This function performs no write and cannot bypass formal certificate activation.
 const record={runId:run.id,reportId:pkg.report.id,reportVersion:pkg.report.version,schemaVersion:"1.1.0",packageHash:run.packageHash,reportHash:run.reportHash,extensionHash,certificatePayloadHash:cert.payloadHash,epcJson};
 return {record,...buildEpcBindingSql(record),requiresAtomicParentImport:true,publicationAllowed:false};
}

const sqlText=v=>"'"+String(v).replaceAll("'","''")+"'";
export function buildEpcBindingSql(record){
 require(record&&record.schemaVersion==="1.1.0"&&["packageHash","reportHash","extensionHash","certificatePayloadHash"].every(k=>H.test(record[k]))&&typeof record.runId==="string"&&record.runId&&typeof record.reportId==="string"&&record.reportId&&typeof record.reportVersion==="string"&&record.reportVersion,"EPC_D1_SQL_BINDING");
 const extension=JSON.parse(record.epcJson);
 require(canonicalJson(extension)===record.epcJson&&sha256(extension)===record.extensionHash&&Object.keys(extension).length===epcV11Fields.length&&epcV11Fields.every(k=>Object.hasOwn(extension,k)),"EPC_D1_SQL_EXTENSION_HASH");
 assertNoVerifierMaterial(extension,"EPC D1 SQL extension");
 const values=[record.runId,record.schemaVersion,record.packageHash,record.epcJson].map(sqlText).join(",");
 const binding=[record.runId,record.reportId,record.reportVersion,"published",record.packageHash,record.reportHash,record.extensionHash,record.certificatePayloadHash].map(sqlText).join(",");
 const insert="INSERT INTO research_package_extensions (run_id,schema_version,package_hash,epc_json) VALUES("+values+") ON CONFLICT(run_id) DO UPDATE SET schema_version=excluded.schema_version,package_hash=excluded.package_hash,epc_json=excluded.epc_json;";
 const publish="INSERT INTO research_package_extension_publications (run_id,report_id,report_version,report_status,package_hash,report_hash,extension_hash,certificate_payload_hash) VALUES("+binding+") ON CONFLICT(run_id) DO UPDATE SET report_id=excluded.report_id,report_version=excluded.report_version,report_status=excluded.report_status,package_hash=excluded.package_hash,report_hash=excluded.report_hash,extension_hash=excluded.extension_hash,certificate_payload_hash=excluded.certificate_payload_hash;";
 const historicalReadback="SELECT p.run_id AS runId,p.report_id AS reportId,p.report_version AS reportVersion,p.package_hash AS packageHash,p.report_hash AS reportHash,p.extension_hash AS extensionHash,p.certificate_payload_hash AS certificatePayloadHash,e.schema_version AS schemaVersion,e.epc_json AS epcJson,r.status AS status,p.report_status AS reportStatus,t.version AS currentReportVersion,t.status AS currentReportStatus,CASE WHEN t.version=p.report_version AND t.status='published' THEN 1 ELSE 0 END AS currentRevision FROM research_package_extension_publications p JOIN research_package_extensions e ON e.run_id=p.run_id AND e.package_hash=p.package_hash JOIN research_runs r ON r.id=p.run_id AND r.package_hash=p.package_hash AND r.report_hash=p.report_hash AND r.research_version=p.report_version JOIN research_reports t ON t.id=p.report_id AND t.company_id=r.company_id WHERE p.run_id="+sqlText(record.runId)+" AND p.report_id="+sqlText(record.reportId)+" AND p.report_version="+sqlText(record.reportVersion);
 const readback=historicalReadback+" AND t.version=p.report_version AND t.status='published';";
 return {sql:insert+"\n"+publish+"\n",readbackSql:readback,historicalReadbackSql:historicalReadback+";"};

}
