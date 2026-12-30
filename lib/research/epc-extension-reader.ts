import { and, eq } from "drizzle-orm";
import type { DrizzleD1Database } from "drizzle-orm/d1";
import * as schema from "@/db/research-schema";
import type { ResearchPackageV11 } from "./package-types";

export const EPC_VERSIONED_READER_ACTIVATION=false;
const fields=["industryProfiles","industryMetrics","segmentGroups","estimateCohorts","priceSnapshots","valuationReferences","reportCoverage","sectionEligibility","publicFindings","brokerCoveragePublic","sourcePrivacy","epcContractRealization"] as const;
export type EpcExtension=Pick<ResearchPackageV11,typeof fields[number]>;
export type ExpectedEpcReadback=
 | {schemaVersion:"1.0.0"}
 | {schemaVersion:"1.1.0";runId:string;reportId:string;reportVersion:string;packageHash:string;reportHash:string;extensionHash:string;certificatePayloadHash:string};

/** Invoke only with the schema/version/hash from a trusted signed artifact
 * registry. Never infer schema from company/industry/report version or a
 * missing D1 extension row. V1 needs no extension query. */
export async function readVersionedResearchExtension(db:DrizzleD1Database<typeof schema>,expected:ExpectedEpcReadback):Promise<EpcExtension|null>{
  if(expected.schemaVersion==="1.0.0")return null;
  if(expected.schemaVersion!=="1.1.0"||!EPC_VERSIONED_READER_ACTIVATION)throw new Error("EPC versioned reader feature off");
  const rows=await db.select({
    runId:schema.researchEpcPublications.runId,reportId:schema.researchEpcPublications.reportId,reportVersion:schema.researchEpcPublications.reportVersion,
    packageHash:schema.researchEpcPublications.packageHash,reportHash:schema.researchEpcPublications.reportHash,
    extensionHash:schema.researchEpcPublications.extensionHash,certificatePayloadHash:schema.researchEpcPublications.certificatePayloadHash,
    schemaVersion:schema.researchPackageExtensions.schemaVersion,epcJson:schema.researchPackageExtensions.epcJson,
    runStatus:schema.researchRuns.status,reportStatus:schema.researchReports.status,publicationStatus:schema.researchEpcPublications.reportStatus,
  }).from(schema.researchEpcPublications)
    .innerJoin(schema.researchPackageExtensions,and(eq(schema.researchEpcPublications.runId,schema.researchPackageExtensions.runId),eq(schema.researchEpcPublications.packageHash,schema.researchPackageExtensions.packageHash)))
    .innerJoin(schema.researchRuns,and(eq(schema.researchRuns.id,schema.researchEpcPublications.runId),eq(schema.researchRuns.packageHash,schema.researchEpcPublications.packageHash),eq(schema.researchRuns.reportHash,schema.researchEpcPublications.reportHash),eq(schema.researchRuns.researchVersion,schema.researchEpcPublications.reportVersion)))
    .innerJoin(schema.researchReports,and(eq(schema.researchReports.id,schema.researchEpcPublications.reportId),eq(schema.researchReports.companyId,schema.researchRuns.companyId),eq(schema.researchReports.version,schema.researchRuns.researchVersion)))
    .where(and(eq(schema.researchEpcPublications.reportId,expected.reportId),eq(schema.researchEpcPublications.runId,expected.runId),eq(schema.researchEpcPublications.reportVersion,expected.reportVersion))).limit(2);
  if(rows.length!==1)throw new Error("EPC exact publication missing or duplicate");
  const row=rows[0];
  if(row.schemaVersion!=="1.1.0"||row.runStatus!=="imported"||row.reportStatus!=="published"||row.publicationStatus!=="published"||row.reportVersion!==expected.reportVersion||(["packageHash","reportHash","extensionHash","certificatePayloadHash"] as const).some(k=>row[k]!==expected[k]))throw new Error("EPC publication identity mismatch");
  const data:unknown=JSON.parse(row.epcJson);
  if(!data||typeof data!=="object"||Array.isArray(data)||Object.keys(data).length!==fields.length||fields.some(k=>!Object.hasOwn(data,k)))throw new Error("EPC extension field coverage mismatch");
  // Importer stores exact canonical JSON. Verify raw bytes against signed hash.
  const digest=await globalThis.crypto.subtle.digest("SHA-256",new TextEncoder().encode(row.epcJson));
  const hex=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,"0")).join("");
  if(hex!==expected.extensionHash)throw new Error("EPC extension SHA mismatch");
  return data as EpcExtension;
}
