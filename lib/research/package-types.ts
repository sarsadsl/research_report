export type EvidenceClass = "official" | "third_party_fact" | "market_consensus" | "research_inference";
export type Confidence = "high" | "medium" | "low";
export type SignalStatus = "green" | "yellow" | "red";
export type ReportStatus = "draft" | "review" | "published" | "archived";
export type MoneyScale = "unit" | "thousand" | "million" | "billion";

export interface Provenance {
  evidenceClass: EvidenceClass;
  sourceIds: string[];
  claimIds?: string[];
}

export interface ResearchManifest {
  schemaVersion: "1.0.0";
  ticker: string;
  market: string;
  slug: string;
  reportVersion: string;
  output: { dashboard: boolean; fullReport: boolean; standalone: boolean };
  quality: {
    checkOverflow: boolean;
    checkOverlap: boolean;
    checkSources: boolean;
    desktopTest: boolean;
    mobileTest: boolean;
    offlineStandaloneTest: boolean;
  };
}

export interface ResearchSource {
  id: string;
  evidenceClass: EvidenceClass;
  provider: string;
  title: string;
  url?: string;
  attachment?: string;
  publishedDate?: string;
  accessedDate: string;
  coveredPeriods: string[];
  confidence: Confidence;
  notes?: string;
}

export interface ResearchClaim {
  id: string;
  text: string;
  evidenceClass: EvidenceClass;
  sourceIds: string[];
  inputClaimIds: string[];
  method: string;
  confidence: Confidence;
  notes?: string;
}

export interface ResearchSection {
  id: string;
  type: "summary" | "kpi-grid" | "financial-table" | "bar-chart" | "line-chart" | "bridge" | "scenario-table" | "capacity" | "signals" | "catalysts-risks" | "sources" | "conclusion";
  title: string;
  sortOrder: number;
  payloadRefs: string[];
  showSources: boolean;
}

export interface ResearchPackage {
  schemaVersion: "1.0.0";
  packageVersion: string;
  asOfDate: string;
  company: Record<string, unknown> & { id: string; ticker: string; market: string; name: string; slug: string; currency: string };
  report: Record<string, unknown> & { id: string; title: string; slug: string; status: ReportStatus; version: string };
  thesis: { summary: string; coreChain: string[]; claimIds: string[] };
  dashboard: Record<string, unknown>;
  actuals: Array<Record<string, unknown> & Provenance>;
  monthlyRevenue: Array<Record<string, unknown> & Provenance>;
  segments: Array<Record<string, unknown> & Provenance>;
  forecasts: Array<Record<string, unknown> & Provenance>;
  capacity: Array<Record<string, unknown> & Provenance>;
  catalysts: Array<Record<string, unknown> & Provenance>;
  risks: Array<Record<string, unknown> & Provenance>;
  signalRules: Array<Record<string, unknown> & Provenance>;
  signalSnapshots: Array<Record<string, unknown> & Provenance>;
  earningsQuality?: Record<string, unknown>;
  sections: ResearchSection[];
  sources: ResearchSource[];
  claims: ResearchClaim[];
}

/** Staged additive V1.1 representation. Existing V1 API and reader remain unchanged.
 * Strict canonical schema is research-package-v1.1.schema.json; typed reader is
 * not publication-authorized until independent release feature activation. */
export interface ResearchPackageV11 extends Omit<ResearchPackage, "schemaVersion"> {
  schemaVersion: "1.1.0";
  industryProfiles: Array<Record<string, unknown>>;
  industryMetrics: Array<Record<string, unknown>>;
  segmentGroups: Array<Record<string, unknown>>;
  estimateCohorts: Array<Record<string, unknown>>;
  priceSnapshots: Array<Record<string, unknown>>;
  valuationReferences: Array<Record<string, unknown>>;
  reportCoverage: Array<Record<string, unknown>>;
  sectionEligibility: Array<Record<string, unknown>>;
  publicFindings: Array<Record<string, unknown>>;
  brokerCoveragePublic: Record<string, unknown>;
  sourcePrivacy: Array<Record<string, unknown>>;
  epcContractRealization: Record<string, unknown>;
}
export type VersionedResearchPackage = ResearchPackage | ResearchPackageV11;
