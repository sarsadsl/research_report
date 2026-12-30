
// Public outputs have no access to verifier-only evidence. New hosts require an explicit code review.
import { history, micronDetails } from "./micron-history-precision.mjs";
import { MICRON_ISSUER_FY27Q1 } from "./micron-issuer-precision.mjs";
const publicHosts = new Set([
  "mops.twse.com.tw", "mopsov.twse.com.tw", "openapi.twse.com.tw",
  "www.twse.com.tw", "doc.twse.com.tw", "www.saa-symtek.com", "saa-symtek.com",
]);
// Exact issuer and exchange disclosures. This exception grants no host-wide access.
const mpiDisclosures = new Map([
  [
    "mpi-2024fy",
    "https://www.mpi.com.tw/wp-content/uploads/2025/03/%E6%97%BA%E7%9F%BD113Q4%E5%90%88%E4%BD%B5%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf"
  ],
  [
    "mpi-2025fy",
    "https://www.mpi.com.tw/wp-content/uploads/2026/03/%E6%97%BA%E7%9F%BD114.12%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E6%AD%A3%E7%A8%BF.pdf"
  ],
  [
    "mpi-2026q1",
    "https://www.mpi.com.tw/wp-content/uploads/2026/05/%E6%97%BA%E7%9F%BD115.Q1%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E6%AD%A3%E7%A8%BFV2.pdf"
  ],
  [
    "mpi-2026q2",
    "https://www.mpi.com.tw/wp-content/uploads/2026/08/%E6%97%BA%E7%9F%BD115.06%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf"
  ],
  [
    "mpi-2026q3",
    "https://www.mpi.com.tw/wp-content/uploads/2026/11/%E6%97%BA%E7%9F%BD115%E7%AC%AC%E4%B8%89%E5%AD%A3%E8%B2%A1%E5%A0%B1%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf"
  ],
  [
    "official-monthly-tpex",
    "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O"
  ],
  [
    "mpi-2025q1-original",
    "https://www.mpi.com.tw/wp-content/uploads/2025/05/%E6%97%BA%E7%9F%BD114.Q1%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf"
  ],
  [
    "mpi-2025q3-original",
    "https://www.mpi.com.tw/wp-content/uploads/2025/11/%E6%97%BA%E7%9F%BD114.09%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf"
  ],
  [
    "mpi-2026q3-ir",
    "https://www.mpi.com.tw/wp-content/uploads/2026/11/20261117%E9%BA%A5%E6%A0%BC%E7%90%86_MPI_2026-Q3-Results_CH_2pages.pdf"
  ],
  [
    "mpi-history",
    "https://www.mpi.com.tw/about/chronology/"
  ],
  [
    "mpi-audit",
    "https://www.mpi.com.tw/investors-relationship/audit-committee/"
  ],
  [
    "mpi-siph",
    "https://www.mpi.com.tw/ast/engineering-probe-systems/mpi-automated-systems/ts3000-ds-probe-systems/"
  ],
  [
    "mpi-probes-esg",
    "https://www.mpi.com.tw/wp-content/uploads/2025/08/2024-%E6%97%BA%E7%9F%BD%E7%A7%91%E6%8A%80%E6%B0%B8%E7%BA%8C%E5%A0%B1%E5%91%8A%E6%9B%B8.pdf"
  ]
]);
const deltaDisclosures = new Map([
  [
    "delta-official-2025fy",
    "https://filecenter.deltaww.com/ir/download/financial_report/Q4%202025_eng_%20Consolidated%20Financial%20Report.pdf"
  ],
  [
    "delta-official-2026q1",
    "https://filecenter.deltaww.com/ir/download/financial_report/Q1%202026_eng_%20Consolidated%20Financial%20Report.pdf"
  ],
  [
    "delta-official-2026q2",
    "https://filecenter.deltaww.com/ir/download/financial_report/Q22026_chi_Consolidated%20Financial%20Report.pdf"
  ],
  [
    "delta-official-2026q3",
    "https://cdn.financialreports.eu/financialreports/media/filings/52000/2026/RNS/52000_rns_2026-10-29_dbd4c897-07a3-4adf-81df-c2adafe7e370.pdf"
  ],
  [
    "delta-official-2024fy",
    "https://filecenter.deltaww.com/ir/download/financial_report/Q42024_eng_Consolidated%20Financial%20Report.pdf"
  ],
  [
    "delta-official-2025q3-comparative",
    "https://filecenter.deltaww.com/ir/download/financial_report/Q3%202025_chi_%20Consolidated%20Financial%20Report.pdf"
  ],
  [
    "delta-official-q4-deck",
    "https://filecenter.deltaww.com/ir/download/calendar/4Q25_Analyst%20Meeting.pdf"
  ],
  [
    "delta-q3-issuer-release",
    "https://www.deltaww.com/en-US/company/insights-stories/stories/41195"
  ],
  [
    "delta-2026m01",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202601_CH.pdf"
  ],
  [
    "delta-2026m02",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202602_CH.pdf"
  ],
  [
    "delta-2026m03",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202603_CH.pdf"
  ],
  [
    "delta-2026m04",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202604_CH.pdf"
  ],
  [
    "delta-2026m05",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202605_CH.pdf"
  ],
  [
    "delta-2026m06",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202606_CH.pdf"
  ],
  [
    "delta-2026m07",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202607_CH.pdf"
  ],
  [
    "delta-2026m08",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202608_CH.pdf"
  ],
  [
    "delta-2026m09",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202609_CH.pdf"
  ],
  [
    "delta-2026m10",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202610_CH.pdf"
  ],
  [
    "delta-2026m11",
    "https://filecenter.deltaww.com/ir/download/monthly_revenues/202611_CH.pdf"
  ]
]);
// Exact public issuer filings; never allow by host alone.
const emcDisclosures = new Map([
  [
    "emc-2026q1",
    "https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/115/273512_115Q1_%E5%90%88%E4%BD%B5_%E5%AE%8C%E7%A8%BF%E8%B2%A1%E5%A0%B1_IMSv2-%E9%9B%BB%E5%AD%90%E6%9B%B8_IMSv1.pdf"
  ],
  [
    "emc-2025q4",
    "https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/114/2025Q4.pdf"
  ],
  [
    "emc-2024q4",
    "https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/113/2024Q4.pdf"
  ],
  [
    "emc-2023q4",
    "https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/112/2023.pdf"
  ],
  [
    "emc-2026q2",
    "https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/115/273512_115Q2_%E5%90%88%E4%BD%B5_%E5%AE%8C%E7%A8%BF%E8%B2%A1%E5%A0%B1_IMSv1-%E9%9B%BB%E5%AD%90%E6%9B%B8_IMSv1.pdf"
  ],
  [
    "emc-2026q3",
    "https://www.emctw.com/upload/media/New_Investors/Financial_Information/Quarterly_Results/Consolidated/CH/115/115Q3_%E5%90%88%E4%BD%B5_%E5%AE%8C%E7%A8%BF%E8%B2%A1%E5%A0%B1_IMSv2-%E9%9B%BB%E5%AD%90%E6%9B%B8.pdf"
  ]
]);
const liteonDisclosures = new Map([
  [
    "liteon-2023fy",
    "https://www.liteon.com/upload/media/FS%20Report/LIT074A4202304-IFRS%E5%90%88%E4%BD%B5%E8%B2%A1%E5%8B%99%E5%A0%B1%E5%91%8A-S.pdf"
  ],
  [
    "liteon-2024fy",
    "https://www.liteon.com/upload/media/FS%20Report/2024Q4%E5%85%89%E5%AF%B6%E5%90%88%E4%BD%B5%E8%B2%A1%E5%8B%99%E5%A0%B1%E5%91%8A.pdf"
  ],
  [
    "liteon-2025fy",
    "https://www.liteon.com/upload/media/FS%20Report/%E5%85%89%E5%AF%B62025Q4%20IFRS%E5%90%88%E4%BD%B5%E8%B2%A1%E5%8B%99%E5%A0%B1%E5%91%8A.pdf"
  ],
  [
    "liteon-2025q3",
    "https://www.liteon.com/upload/media/202503_2301_AI1_20251031_170602.pdf"
  ],
  [
    "liteon-2026q3",
    "https://www.liteon.com/upload/media/%E8%B2%A1%E5%A0%B1/%E5%85%89%E5%AF%B62026Q3%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1.pdf"
  ],
  [
    "liteon-2026q2",
    "https://www.liteon.com/upload/media/ir/monthly/2026/202602_2301_AI1_20260803_130806.pdf"
  ],
  [
    "liteon-2026q1",
    "https://www.liteon.com/upload/media/%E5%85%89%E5%AF%B62026Q1IFRS%E5%90%88%E4%BD%B5%E8%B2%A1%E5%8B%99%E5%A0%B1%E5%91%8A.pdf"
  ]
]);
const lkDisclosures = new Map([["lk-2023fy-consolidated","https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2023/QuartRP2023A.pdf"],["lk-2024fy-consolidated","https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2024/QuartRP2024A.pdf"],["lk-2025fy","https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2025/QuartRP202504.pdf"],["lk-2025q3","https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2025/QuartRP202503.pdf"],["lk-2026q1","https://cdn.financialreports.eu/financialreports/media/filings/52509/2026/RNS/52509_rns_2026-05-14_450d5710-724f-4fae-8a02-3ee798423208.pdf"],["lk-2026q2","https://cdn.financialreports.eu/financialreports/media/filings/52509/2026/RNS/52509_rns_2026-08-13_07df9cdb-9b71-44f5-9d32-903db325f7ff.pdf"],["lk-2026q3","https://cdn.financialreports.eu/financialreports/media/filings/52509/2026/RNS/52509_rns_2026-11-12_25cdcac3-0577-4751-bfc1-4ec3353da09e.pdf"]]);
lkDisclosures.set("lk-investor-20260723", "https://cdn.financialreports.eu/financialreports/media/filings/52509/2026/RNS/52509_rns_2026-07-23_b5eed271-95f7-4165-bbb8-fbbf2c95ad9d.pdf");
const uisDisclosures = new Map([["uis-2025q3","https://cdn.financialreports.eu/financialreports/media/filings/52058/2025/RNS/52058_rns_2025-11-13_6005ce33-03a0-43eb-bdca-8d60c1b3bedd.pdf"],["uis-2026q2","https://cdn.financialreports.eu/financialreports/media/filings/52058/2026/RNS/52058_rns_2026-08-13_913aa750-411e-4da0-a521-7205564966c7.pdf"],["uis-2026q3","https://cdn.financialreports.eu/financialreports/media/filings/52058/2026/RNS/52058_rns_2026-11-13_d6de315e-5132-437a-a347-d54b887a4d23.pdf"],["uis-2023fy","https://www.uisco.com.tw/112-4.pdf"],["uis-2024fy","https://www.uisco.com.tw/113-4.pdf"],["uis-2025fy","https://www.uisco.com.tw/114-4.pdf"],["uis-2026q1","https://www.uisco.com.tw/115-1.pdf"],["uis-investor-20260611","https://www.uisco.com.tw/UIS_introduction-2026.pdf"]]);
// Additional exact historical official consolidated statements (issuer 2404 only).
uisDisclosures.set("official-113-1", "https://www.uisco.com.tw/113-1.pdf");
uisDisclosures.set("official-113-2", "https://www.uisco.com.tw/113-2.pdf");
uisDisclosures.set("official-113-3", "https://www.uisco.com.tw/113-3.pdf");
// Exact official Acter consolidated statements, ticker/slug-bound only.
const acterDisclosures = new Map([
  [
    "acter-2025q3",
    "https://www.acter.com.tw/investors/financial-report/report/download/nZR/%E8%81%96%E6%9A%89114Q3_%E5%90%88%E4%BD%B5_%E5%AE%8C%E7%A8%BF%E8%B2%A1%E5%A0%B1.pdf"
  ],
  [
    "acter-2026q1",
    "https://www.acter.com.tw/investors/financial-report/report/download/qj2/%E8%81%96%E6%9A%89115Q1%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-FINAL.pdf"
  ],
  [
    "acter-2026q2",
    "https://www.acter.com.tw/investors/financial-report/report/download/r0E/%E8%81%96%E6%9A%89115Q2%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-FINAL.pdf"
  ],
  [
    "acter-2026q3",
    "https://www.acter.com.tw/investors/financial-report/report/download/vgm/%E8%81%96%E6%9A%89115Q3%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-FINAL%28KP%E5%8E%9F%E6%AA%94%E7%84%A1%E6%B3%95%E8%A4%87%E8%A3%BD%E5%85%A7%E5%AE%B9%29.pdf"
  ],
  [
    "acter-2023fy",
    "https://www.acter.com.tw/investors/financial-report/report/download/73j/%E8%81%96%E6%9A%89112%E5%B9%B4%E5%BA%A6%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-%E4%B8%8A%E5%82%B3%E7%89%88.pdf"
  ],
  [
    "acter-2024fy",
    "https://www.acter.com.tw/investors/financial-report/report/download/k55/%E8%81%96%E6%9A%89113Q4%E5%90%88%E4%BD%B5_%E5%AE%8C%E7%A8%BF%E8%B2%A1%E5%A0%B1-%E7%94%A8%E5%8D%B0.pdf"
  ],
  [
    "acter-2025fy",
    "https://www.acter.com.tw/investors/financial-report/report/download/pg2/%E8%81%96%E6%9A%89114Q4%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-FINAL.pdf"
  ]
]);
acterDisclosures.set("acter-2024q1", "https://www.acter.com.tw/investors/financial-report/report/download/9rx/%E8%81%96%E6%9A%89113Q1%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-%E7%94%A8%E5%8D%B0%E4%B8%8A%E5%82%B3%E7%89%88.pdf");
acterDisclosures.set("acter-2024q2", "https://www.acter.com.tw/investors/financial-report/report/download/0Rv/%E8%81%96%E6%9A%89113Q2%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-%E7%94%A8%E5%8D%B0.pdf");
acterDisclosures.set("acter-2024q4-news", "https://www.acter.com.tw/news/ojz");
acterDisclosures.set("acter-2025q4-news", "https://www.acter.com.tw/news/D8Y");

// Exact official supplier/issuer documents, scoped to the two public issuers.
const kinsusRestoreDisclosures = new Map([
  [
    "113Q4",
    "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q4.pdf"
  ],
  [
    "114Q4",
    "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q4.pdf"
  ],
  [
    "115Q1",
    "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q1.pdf"
  ],
  [
    "115Q2",
    "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q2.pdf"
  ],
  [
    "115Q3",
    "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q3.pdf"
  ],
  [
    "ks-month",
    "https://www.kinsus.com.tw/zh-tw/annual/monthly_revenue"
  ],
  [
    "ks-expansion",
    "https://www.kinsus.com.tw/zh-tw/news/newsroom/detail/news_category1/news_20261118"
  ],
  [
    "ks-nvidia",
    "https://blogs.nvidia.com.tw/blog/nvidia-expands-commitments-with-supply-chain-partners-to-support-ai-infrastructure-buildout/"
  ]
]);
const nanyaPcbRestoreDisclosures = new Map([
  [
    "npc-src-company-profile",
    "https://www.nanyapcb.com.tw/nypcb/Chinese/AboutNanYaPCB/CompanyProfile/Company"
  ],
  [
    "npc-src-company-ir",
    "https://www.nanyapcb.com.tw/nypcb/Chinese/InvestorRelations/FinancialReports"
  ],
  [
    "npc-src-annual-2025",
    "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/114Q4.pdf"
  ],
  [
    "npc-src-annual-2024",
    "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/113Q4.pdf"
  ],
  [
    "npc-src-q1-2026",
    "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/115Q1.pdf"
  ],
  [
    "npc-src-q2-2026",
    "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/115Q2.pdf"
  ],
  [
    "npc-src-q3-2026",
    "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/115Q3.pdf"
  ],
  [
    "npc-src-ir-presentation-2026h1",
    "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/NYPCBCH20260506.pdf"
  ],
  [
    "npc-nov-forum",
    "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/NYPCBCH20261126.pdf"
  ]
]);
kinsusRestoreDisclosures.set("kinsus-3189-official-2024fy", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q4.pdf");
kinsusRestoreDisclosures.set("kinsus-3189-official-2025fy", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q4.pdf");
kinsusRestoreDisclosures.set("kinsus-3189-official-2026q1", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q1.pdf");
kinsusRestoreDisclosures.set("kinsus-3189-official-2026q2", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q2.pdf");
kinsusRestoreDisclosures.set("kinsus-3189-official-2026q3", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q3.pdf");
kinsusRestoreDisclosures.set("kinsus-3189-official-2025q1", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q1.pdf");
kinsusRestoreDisclosures.set("kinsus-3189-official-2025q2", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q2.pdf");
kinsusRestoreDisclosures.set("kinsus-3189-official-2025q3", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q3.pdf");
kinsusRestoreDisclosures.set("kinsus-3189-official-2024q1", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q1.pdf");
kinsusRestoreDisclosures.set("kinsus-3189-official-2024q2", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q2.pdf");
kinsusRestoreDisclosures.set("kinsus-3189-official-2024q3", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q3.pdf");
nanyaPcbRestoreDisclosures.set("nanya-pcb-8046-official-2025q3", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/114Q3.pdf");
nanyaPcbRestoreDisclosures.set("nanya-pcb-8046-official-2025q2", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/114Q2.pdf");
nanyaPcbRestoreDisclosures.set("nanya-pcb-8046-official-2025q1", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/114Q1.pdf");
nanyaPcbRestoreDisclosures.set("nanya-pcb-8046-official-2024q3", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/113Q3.pdf");
nanyaPcbRestoreDisclosures.set("nanya-pcb-8046-official-2024q2", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/113Q2.pdf");
nanyaPcbRestoreDisclosures.set("nanya-pcb-8046-official-2024q1", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/113Q1.pdf");
const restricted = /(?:drive|docs)\.google\.com|drive\.usercontent\.google\.com|file:\/\/|private[-_\s]?evidence|reviewer[-_\s]?only|auditableSourceEvidence|originalSourceExtracts|research-automation[\\/]credentials/i;

export function assertNoVerifierMaterial(value, kind="candidate") {
  // Do not include matched text, source URLs, or private identifiers in error logs.
  const text = String(value ?? "").replace(/\\u002f|&#x0*2f;|&#0*47;/gi,"/").replace(/\\u002e|&#x0*2e;|&#0*46;/gi,".");
  // Public prose must not expose internal-reading labels; decode ordinary JSON/HTML
  // escapes so both embedded metadata and visible content are checked.
  const normalized = text.replace(/\\+u([0-9a-f]{4})|&#x([0-9a-f]+);|&#([0-9]+);/gi, (m, j, x, d) => {
    const code = j || x ? parseInt(j || x,16) : Number(d);
    return Number.isSafeInteger(code) && code >= 0 && code <= 0x10ffff ? String.fromCodePoint(code) : m;
  });
  const internalReading = /(?:限(?:供)?|僅供)\s*內部(?:人員)?\s*(?:閱覽|閱讀|使用)/u;
  if (restricted.test(normalized) || internalReading.test(normalized)) throw new Error("Public release blocked: verifier-only material in " + kind);
}

const nanyaRestorationDisclosures = new Map([["nanya-1303-2023q3-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20231214161226321.pdf"], ["nanya-1303-2023fy-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20240326103928752.pdf"], ["nanya-1303-2023q2-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20230823172417860.pdf"], ["nanya-1303-2023q1-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20230626134454162.pdf"], ["nanya-1303-2024q3-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20241210145339296.pdf"], ["nanya-1303-2024fy-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20250328112718932.pdf"], ["nanya-1303-2024q2-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20240815092038145.pdf"], ["nanya-1303-2024q1-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20240603091157369.pdf"], ["nanya-1303-2025q3-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20251209084901877.pdf"], ["nanya-1303-2025fy-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20260313154410477.pdf"], ["nanya-1303-2025q2-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20250821103545936.pdf"], ["nanya-1303-2025q1-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20250619173841556.pdf"], ["nanya-1303-2026q3-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20261210164521772.pdf"], ["nanya-1303-2026q2-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20260814172944001.pdf"], ["nanya-1303-2026q1-consolidated", "https://www.npc.com.tw/npcfile/public/report/finreport/20260520103455482.pdf"], ["nanya-1303-monthly-issuer-2023", "https://www.npc.com.tw/j2npc/zhtw/investor/Monthly%20Revenue?yr=2023"]]);

// Exact independently acquired V1.1 EPC issuer/market source identity; no V1 or host-wide permission.
const epcV11OfficialAliases=[["lk-6139","6139","lk-2024q1-official","https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2024/QuartRP202401.pdf","b2dc8f6ab8a2aa66a50d65f668341a3228e98788c8d8e164d66d712933d80185","2026-12-30",null,["2023Q1","2024Q1"]],["lk-6139","6139","lk-2024q2-official","https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2024/QuartRP202402.pdf","af28a205efcfdd74150789c6c9083ebf8f97136469e01e6705c43130614695ee","2026-12-30",null,["2023Q2","2024Q2","2023YTDQ2","2024YTDQ2"]],["lk-6139","6139","lk-2024q3-official","https://www.lkeng.com.tw/uploads/images/InvestorRelations/QuartRP/2024/QuartRP202403.pdf","606498fde82d68a96fe35812144f45c15201dbdcd3474996b6da335ae298f9f4","2026-12-30",null,["2023Q3","2024Q3","2023YTDQ3","2024YTDQ3"]],["lk-6139","6139","lk-investor-20261224","https://www.lkeng.com.tw/uploads/images/InvestorRelations/InvestorConference/IC_20261224.pdf","809ba2d259ae89c270cd4b9e423eb24a58b009eca7f329e17295bf3d8f348e6d","2026-12-30","2026-12-24",["2026YTDQ3","2026-11","2026-12-24"]],["acter-5536","5536","acter-5536-acter-2024q3","https://www.acter.com.tw/investors/financial-report/report/download/g5Y/%E8%81%96%E6%9A%89113Q3%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1%E7%94%A8%E5%8D%B0.pdf","4345ba7d0ea10067f903eb1345af694c2105ee0e4a7b2cfec8cdccd3426a2711","2026-12-30",null,["2023Q3","2024Q3","2023YTDQ3","2024YTDQ3"]],["acter-5536","5536","acter-5536-official-close-2026-12-29","https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes","ceedf1a44c7cb3b00799153686a660981788611104286f42d20098ecd16d3dca","2026-12-30",null,["2026-12-29"]],["acter-5536","5536","acter-5536-official-pe-2026-12-29","https://www.tpex.org.tw/openapi/v1/tpex_mainboard_peratio_analysis","a9dc7f23460bbbb5eaa0f4154e0fa112e87e7505231db722bdf1c02dbdaed952","2026-12-30",null,["2026-12-29"]],["lk-6139","6139","lk-6139-issuer-monthly-2025-reconciliation","https://www.lkeng.com.tw/tw/finance/month/2025%E5%B9%B4","0a8e6ecf8000b72d42a8946f122774af70b595008972ce5b321ecbbc4b016fcc","2026-12-30",null,["2025-01","2025-02","2025-03","2025-04","2025-05","2025-06","2025-07","2025-08","2025-09","2025-10","2025-11","2025-12","2025FY"]],["lk-6139","6139","lk-6139-fy2025-board-revenue-confirmation","https://www.lkeng.com.tw/tw/news/content/%E5%85%AC%E5%91%8A%E6%9C%AC%E5%85%AC%E5%8F%B8114%E5%B9%B4%E7%AC%AC4%E5%AD%A3%E5%90%88%E4%BD%B5%E8%B2%A1%E5%8B%99%E5%A0%B1%E5%91%8A%E6%A5%AD%E7%B6%93%E6%8F%90%E5%A0%B1%E8%91%A3%E4%BA%8B%E6%9C%83%E9%80%9A%E9%81%8E","2ad03b09d97717b4f00137aa041fe7c8d9d03831a5c2581a220adf258279dff6","2026-12-30","2026-03-13",["2025FY"]]];
function epcV11OfficialSource(pkg,s){
  if(pkg.schemaVersion!=="1.1.0")return false;
  const tokens=String(s.notes??"").match(/(?<![a-f0-9])[a-f0-9]{64}(?![a-f0-9])/g)??[];
  return epcV11OfficialAliases.some(([slug,ticker,id,url,hash,accessed,published,periods])=>pkg.company?.slug===slug&&pkg.company?.ticker===ticker&&s.id===id&&s.url===url&&tokens.includes(hash)&&s.accessedDate===accessed&&(s.publishedDate??null)===published&&JSON.stringify(s.coveredPeriods)===JSON.stringify(periods));
}

export function assertPublicResearch(pkg) {
  if(pkg.dashboard?.micronPrivatePreview)throw new Error("Public release blocked: MU unreviewed private preview");
  if (!Array.isArray(pkg.sources) || pkg.sources.length === 0)
    throw new Error("Public release blocked: no approved public evidence");
  assertNoVerifierMaterial(JSON.stringify(pkg),"research package");
  // Legacy free-form brokerReview arrays have no verifiable anonymous-attribution
  // contract. New publication must migrate them to source-bound anonymous broker
  // studies, rather than assume that changing a heading sanitizes the body.
  if (Array.isArray(pkg.dashboard?.brokerReview) && pkg.dashboard.brokerReview.length)
    throw new Error("Public release blocked: legacy broker-review prose requires anonymous source migration");
  const allowed = new Set();
  for (const s of pkg.sources) {
    let url;
    try { url=new URL(s.url); } catch {}
    if (!url || url.protocol!=="https:" || url.username || url.password || url.port ||
        !(((["micron-mu","mu"].includes(pkg.company?.slug)) && pkg.company?.ticker === "MU" && pkg.company?.market === "NASDAQ" && ((s.id === MICRON_ISSUER_FY27Q1.id && s.url === MICRON_ISSUER_FY27Q1.url)||(history.sources[s.id]?.url===s.url && s.notes?.includes(history.sources[s.id].sha256))||(s.id===micronDetails.source.id&&s.url===micronDetails.source.url&&s.notes?.includes(micronDetails.source.sha256)))) || publicHosts.has(url.hostname.toLowerCase()) || s.url === "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O" ||
          epcV11OfficialSource(pkg,s) ||
          (pkg.company?.slug === "kinsus-3189" && pkg.company?.ticker === "3189" && kinsusRestoreDisclosures.get(s.id) === s.url) ||
          (pkg.company?.slug === "nanya-1303" && pkg.company?.ticker === "1303" && nanyaRestorationDisclosures.get(s.id) === s.url) ||
          (pkg.company?.slug === "nanya-pcb-8046" && pkg.company?.ticker === "8046" && nanyaPcbRestoreDisclosures.get(s.id) === s.url) ||
          (pkg.company?.slug === "mpi-6223" && pkg.company?.ticker === "6223" && mpiDisclosures.get(s.id) === s.url) ||
          (pkg.company?.slug === "delta-2308" && pkg.company?.ticker === "2308" && deltaDisclosures.get(s.id) === s.url) ||
          (pkg.company?.slug === "emc-2383" && pkg.company?.ticker === "2383" && emcDisclosures.get(s.id) === s.url) ||
          (pkg.company?.slug === "liteon-2301" && pkg.company?.ticker === "2301" && liteonDisclosures.get(s.id) === s.url) ||
          (pkg.company?.slug === "lk-6139" && pkg.company?.ticker === "6139" && lkDisclosures.get(s.id) === s.url) ||
          (pkg.company?.slug === "acter-5536" && pkg.company?.ticker === "5536" && (acterDisclosures.get(s.id) === s.url || (s.id.startsWith("acter-5536-") && acterDisclosures.get(s.id.slice("acter-5536-".length)) === s.url))) ||
          (pkg.company?.slug === "uis-2404" && pkg.company?.ticker === "2404" && (uisDisclosures.get(s.id) === s.url || (s.id.startsWith("uis-2404-") && uisDisclosures.get(s.id.slice("uis-2404-".length)) === s.url)))) || s.evidenceClass!=="official" || s.attachment ||
        s.visibility==="private" || s.visibility==="verifier-only") {
      throw new Error("Public release blocked: a source is not on the public evidence allowlist");
    }
    allowed.add(s.id);
  }
  const check=(value)=>{
    if (!value || typeof value!=="object") return;
    if (Object.hasOwn(value,"sourceIds") &&
        (!Array.isArray(value.sourceIds)||value.sourceIds.some(id=>!allowed.has(id))))
      throw new Error("Public release blocked: an item references unapproved sources");
    if (["private","verifier-only","restricted"].includes(value.visibility)||value.verifierOnly===true)
      throw new Error("Public release blocked: a candidate field is marked private");
    Object.values(value).forEach(check);
  };
  check(pkg);
}



