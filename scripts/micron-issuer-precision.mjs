// Reviewed precision declaration: same disclosed USD numerator/shares/period, not a generic tolerance escape.
export const MICRON_ISSUER_FY27Q1 = {id:"micron-fy27q1-issuer",url:"https://investors.micron.com/news/press-release/2026/Micron-Technology-Inc--Reports-Record-Results-for-the-First-Quarter-of-Fiscal-2027/default.aspx",sha256:"1f811f2a246899eb6a9a7fc2d0f60391a08db22b806f681b33f73e516d43e52e",rows:{"2027Q1": [47211.0, 1146.0, 41.19], "2026Q4": [37701.0, 1147.0, 32.87], "2026Q1": [5240.0, 1138.0, 4.6]}};
export function micronRoundedEps(record,sources) {
  const c=record.epsCalculation,n=c.numerator,d=c.denominator,source=Array.isArray(sources)?sources.find(s=>s.id===n.sourceId):null;
  const expected=MICRON_ISSUER_FY27Q1.rows[record.period];
  if(!expected || record.currency!=="USD" || record.evidenceClass!=="official" || c.accountingBasis!=="US GAAP consolidated" || c.basis!=="diluted" || c.roundingDecimals!==2 || c.roundingMode!=="half-up" || n.kind!=="dilutedProfitForEPS" || d.kind!=="weightedAverageDilutedShares" || n.scale!=="million" || d.scale!=="million" || n.currency!=="USD" || !Number.isInteger(n.value) || !Number.isInteger(d.value) || n.value<0 || d.value<=.5 || n.sourceId!==MICRON_ISSUER_FY27Q1.id || d.sourceId!==n.sourceId || source?.url!==MICRON_ISSUER_FY27Q1.url || source?.evidenceClass!=="official" || !source?.notes?.includes(MICRON_ISSUER_FY27Q1.sha256) || JSON.stringify([n.value,d.value,record.eps])!==JSON.stringify(expected))return false;
  const low=(n.value-.5)/(d.value+.5),high=(n.value+.5)/(d.value-.5),r=record.eps;
  return r>0 && low>0 && high>=r-.005 && low<=r+.005 && Math.max(Math.abs(low-r),Math.abs(high-r))<=r*.01;
}
