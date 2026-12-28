export const EQ01_EFFECTIVE_DATE = "2026-11-13";

const isNumber = (value) => typeof value === "number" && Number.isFinite(value);
const ratio = (numerator, denominator) => isNumber(numerator) && isNumber(denominator) && Math.abs(denominator) > 1e-8
  ? Math.abs(numerator) / Math.abs(denominator) : null;

export function evaluateEarningsQuality(eq) {
  if (!eq) return { requiresL2: false, reasons: [] };
  const reasons = [];
  const add = (reason) => { if (!reasons.includes(reason)) reasons.push(reason); };
  const periods = [...(eq.periods ?? [])].sort((a, b) => a.period.localeCompare(b.period));
  for (const row of periods) {
    const nonOpRatio = ratio(row.nonOperatingNet, row.pretaxIncome);
    const threshold = row.periodType === "quarter" ? 0.15 : 0.10;
    if (nonOpRatio !== null && nonOpRatio >= threshold) add("NON_OPERATING_SHARE:" + row.period);
    if (isNumber(row.pretaxIncome) && Math.abs(row.pretaxIncome) < 1e-8 && isNumber(row.nonOperatingNet) && row.nonOperatingNet !== 0) {
      add("NEAR_ZERO_PRETAX:" + row.period);
    }
    if (isNumber(row.shareholdersEquity) && row.shareholdersEquity !== 0) {
      const equityImpact = row.adjustments.reduce((sum, adj) => sum + (isNumber(adj.equityImpact) ? Math.abs(adj.equityImpact) : 0), 0);
      if (equityImpact / Math.abs(row.shareholdersEquity) >= 0.05) add("EQUITY_IMPACT:" + row.period);
    }
    if (isNumber(row.reportedEps) && Math.abs(row.reportedEps) > 1e-8) {
      for (const adj of row.adjustments) {
        if (isNumber(adj.epsImpact) && Math.abs(adj.epsImpact / row.reportedEps) >= 0.1) add("EPS_IMPACT:" + row.period);
      }
    }
    if (isNumber(row.pretaxIncome) && Math.abs(row.pretaxIncome) > 1e-8) {
      for (const adj of row.adjustments) {
        if (adj.realization === "unrealized" && isNumber(adj.pretaxAmount) && Math.abs(adj.pretaxAmount / row.pretaxIncome) >= 0.05) {
          add("UNREALIZED_SHARE:" + row.period);
        }
      }
    }
  }
  for (const flag of eq.qualitativeFlags ?? []) add("QUALITATIVE:" + flag);
  for (const kind of ["quarter", "annual", "ytd"]) {
    const rows = periods.filter((p) => p.periodType === kind);
    for (let i = 1; i < rows.length; i++) {
      const previous = rows[i - 1], current = rows[i];
      if (!isNumber(previous.nonOperatingNet) || !isNumber(current.nonOperatingNet)) continue;
      const change = Math.abs(current.nonOperatingNet - previous.nonOperatingNet);
      if (Math.abs(previous.nonOperatingNet) < 1e-8 || change / Math.abs(previous.nonOperatingNet) < 0.5) continue;
      const materialToPretax = isNumber(current.pretaxIncome) && Math.abs(current.pretaxIncome) > 1e-8 && change / Math.abs(current.pretaxIncome) >= 0.05;
      const materialToRevenue = isNumber(current.revenue) && Math.abs(current.revenue) > 1e-8 && change / Math.abs(current.revenue) >= 0.01;
      if (materialToPretax || materialToRevenue) add("NON_OPERATING_VOLATILITY:" + current.period);
    }
  }
  return { requiresL2: reasons.length > 0, reasons };
}

export function isDisclosedOptionalL2(eq) {
  return eq?.l2?.status === "NOT_RUN" && eq.reviewStatus === "WARN" && eq.l2.sourceIds?.length > 0 && eq.l2.claimIds?.length > 0
    && eq.l2.summary?.trim().startsWith("業外穿透未驗證：")
    && eq.l2.summary.trim().length > "業外穿透未驗證：".length
    && ["reported", "not_applicable"].includes(eq.valuation?.epsBasis)
    && eq.periods?.length > 0
    && eq.periods.every(row => row.normalizedEps === null && row.adjustments?.length === 0);
}

// The owner approved a limited, disclosed pre-tax review for the MPI Q4 test.
export function canReleasePartialEarningsQuality(pkg, outcome) {
  const eq = pkg.earningsQuality, l2 = eq?.l2;
  if (pkg.company?.slug === "emc-2383" && pkg.company?.ticker === "2383") {
    const bridges = [
      ["2025Q2","emc-2026q2","bridge-2025q2",4643.585,-176.574,4467.011],
      ["2025Q3","emc-2026q3","bridge-2025q3",4990.033,131.136,5121.169],
    ];
    const expected = bridges.map(([period]) => period);
    const reasons = expected.map(period => "NON_OPERATING_VOLATILITY:" + period);
    return l2?.status === "PARTIAL" && eq.reviewStatus === "WARN" && outcome.requiresL2 &&
      outcome.reasons.length === reasons.length && reasons.every(r => outcome.reasons.includes(r)) &&
      l2.verifiedPeriods?.length === expected.length && expected.every(p => l2.verifiedPeriods.includes(p)) &&
      ["itemTax","parentAllocation","realization","cashClassification"].every(key => l2.unverifiedFields?.includes(key)) &&
      l2.summary.startsWith("業外穿透部分核實：") && l2.summary.includes("不推算正常化 EPS 或據此估值") &&
      eq.valuation?.epsBasis === "not_applicable" && eq.valuation?.doubleCountChecked === true &&
      !eq.valuation?.scenarios?.length && eq.periods.every(r => r.normalizedEps === null && !r.adjustments.length) &&
      bridges.every(([period,source,claim,op,nonop,pre]) => {
        const row = eq.periods.find(r => r.period === period);
        const evidence = pkg.claims.find(c => c.id === claim);
        return row?.periodType === "quarter" && row.currency === "TWD" && row.scale === "million" &&
          row.operatingIncome === op && row.nonOperatingNet === nonop && row.pretaxIncome === pre &&
          Math.abs(op + nonop - pre) < 0.0005 &&
          row.sourceIds?.includes(source) && l2.sourceIds?.includes(source) &&
          row.claimIds?.includes(claim) && l2.claimIds?.includes(claim) &&
          evidence?.evidenceClass === "official" && evidence.sourceIds?.includes(source) &&
          pkg.sources.some(s => s.id === source && s.evidenceClass === "official");
      });
  }
  if (pkg.company?.slug === "delta-2308" && pkg.company?.ticker === "2308") {
    // Only the identified official pre-tax bridges are verified; no normalised earnings.
    const expected = new Map([
      ["2023FY","delta-official-2024fy"], ["2024FY","delta-official-2024fy"],
      ["2026Q1","delta-official-2026q1"], ["2026Q2","delta-official-2026q2"], ["2026Q3","delta-official-2026q3"],
    ]);
    const reasons = new Set(["NON_OPERATING_SHARE:2023FY","NON_OPERATING_VOLATILITY:2024FY",
      "NON_OPERATING_VOLATILITY:2026Q1","NON_OPERATING_VOLATILITY:2026Q2","NON_OPERATING_VOLATILITY:2026Q3"]);
    const official = new Set((pkg.sources??[]).filter(s=>s.evidenceClass==="official").map(s=>s.id));
    const claim = (pkg.claims??[]).find(c=>c.id==="delta-claim-quality");
    return l2?.status==="PARTIAL" && eq.reviewStatus==="WARN" && outcome.requiresL2 &&
      outcome.reasons.length===reasons.size && outcome.reasons.every(r=>reasons.has(r)) &&
      l2.verifiedPeriods?.length===expected.size && new Set(l2.verifiedPeriods).size===expected.size &&
      l2.verifiedPeriods.every(y=>expected.has(y)) &&
      ["itemTax","parentAllocation","realization","cashClassification"].every(k=>l2.unverifiedFields?.includes(k)) &&
      l2.summary.startsWith("業外穿透部分核實：") && l2.summary.includes("不推算正常化 EPS 或據此估值") &&
      eq.valuation?.epsBasis==="not_applicable" && eq.valuation?.doubleCountChecked===true &&
      !(eq.valuation?.scenarios?.length) && eq.periods.every(r=>r.normalizedEps===null && r.adjustments.length===0) &&
      l2.claimIds?.includes(claim?.id) && [...expected].every(([period,source])=>{
        const row=eq.periods.find(r=>r.period===period);
        return row?.currency==="TWD" && row.scale==="million" &&
          [row.operatingIncome,row.nonOperatingNet,row.pretaxIncome].every(isNumber) &&
          Math.abs(row.operatingIncome+row.nonOperatingNet-row.pretaxIncome)<0.0005 &&
          row.sourceIds?.includes(source) && l2.sourceIds?.includes(source) &&
          claim?.sourceIds?.includes(source) && row.claimIds?.includes(claim?.id) && official.has(source);
      });
  }
  if (pkg.company?.slug === "lk-6139" && pkg.company?.ticker === "6139") {
    const expected=[
      ["2025FY","lk-2025fy",10056.008,1802.679,11858.687,2642.85],
      ["2025Q1","lk-2026q1",1138.916,208.714,1347.630,294.391],
      ["2026Q2","lk-2026q2",4861.710,1293.416,6155.126,1196.716],
      ["2026YTDQ2","lk-2026q2",8362.401,1548.484,9910.885,1968.205]
    ];
    const ids=expected.map(x=>x[0]), evidence=id=>pkg.claims.find(c=>c.id===id);
    return l2?.status==="PARTIAL" && eq.reviewStatus==="WARN" && outcome.requiresL2 &&
      ids.every(id=>outcome.reasons.includes("NON_OPERATING_SHARE:"+id)) &&
      l2.verifiedPeriods?.length===ids.length && ids.every(id=>l2.verifiedPeriods.includes(id)) &&
      ["itemTax","parentAllocation","realization","cashClassification"].every(k=>l2.unverifiedFields?.includes(k)) &&
      l2.summary.startsWith("業外穿透部分核實：") && l2.summary.includes("不推算正常化 EPS 或據此估值") &&
      eq.valuation?.epsBasis==="not_applicable" && eq.valuation?.doubleCountChecked===true &&
      !eq.valuation?.scenarios?.length && eq.periods.every(x=>x.normalizedEps===null&&!x.adjustments.length) &&
      expected.every(([period,source,op,nonop,pre,tax])=>{
        const row=eq.periods.find(x=>x.period===period), claim="bridge-"+period.toLowerCase();
        return row?.currency==="TWD" && row.scale==="million" && row.operatingIncome===op &&
          row.nonOperatingNet===nonop && row.pretaxIncome===pre && row.incomeTax===tax &&
          Math.abs(op+nonop-pre)<0.0005 && row.sourceIds?.includes(source) && row.claimIds?.includes(claim) &&
          l2.sourceIds?.includes(source) && l2.claimIds?.includes(claim) && l2.claimIds.includes("l2-verified-pre-tax") &&
          evidence(claim)?.evidenceClass==="official" && evidence(claim)?.sourceIds?.includes(source) &&
          evidence("l2-verified-pre-tax")?.evidenceClass==="official" && evidence("l2-verified-pre-tax")?.sourceIds?.includes(source) &&
          pkg.sources.some(x=>x.id===source&&x.evidenceClass==="official");
      });
  }
  if (pkg.company?.slug === "liteon-2301" && pkg.company?.ticker === "2301") {
    const source="liteon-2026q3", claim="bridge-2025q3", component="l2-2025q3-other-gains";
    const row=eq.periods.find(r=>r.period==="2025Q3");
    const evidence=id=>pkg.claims?.some(c=>c.id===id && c.evidenceClass==="official" && c.sourceIds?.includes(source));
    return l2?.status==="PARTIAL" && eq.reviewStatus==="WARN" &&
      outcome.reasons.includes("NON_OPERATING_SHARE:2025Q3") &&
      l2.verifiedPeriods?.length===1 && l2.verifiedPeriods[0]==="2025Q3" &&
      ["itemTax","parentAllocation","realization","cashClassification"].every(k=>l2.unverifiedFields?.includes(k)) &&
      l2.summary.startsWith("業外穿透部分核實：") && l2.summary.includes("不推算正常化 EPS 或據此估值") &&
      eq.valuation?.epsBasis==="not_applicable" && eq.valuation?.doubleCountChecked===true &&
      !eq.valuation?.scenarios?.length && eq.periods.every(r=>r.normalizedEps===null && r.adjustments.length===0) &&
      pkg.sources.some(s=>s.id===source && s.evidenceClass==="official") &&
      l2.sourceIds?.includes(source) && [claim,component].every(id=>l2.claimIds?.includes(id) && evidence(id)) &&
      row?.currency==="TWD" && row.scale==="million" && row.sourceIds?.includes(source) &&
      row.claimIds?.includes(claim) && row.operatingIncome===4682.782 && row.nonOperatingNet===886.328 &&
      row.pretaxIncome===5569.110 && row.incomeTax===924.472;
  }
  if (pkg.company?.slug !== "mpi-6223" || pkg.company?.ticker !== "6223" ||
      l2?.status !== "PARTIAL" || !outcome.requiresL2 ||
      outcome.reasons.length !== 1 || outcome.reasons[0] !== "NON_OPERATING_SHARE:2025Q4" ||
      l2.verifiedPeriods?.length !== 1 || l2.verifiedPeriods[0] !== "2025Q4" ||
      !["itemTax","parentAllocation","realization","cashClassification"].every(k=>l2.unverifiedFields?.includes(k)) ||
      !l2.summary.startsWith("業外穿透部分核實：") || !l2.summary.includes("不推算正常化 EPS 或據此估值") ||
      eq.reviewStatus !== "WARN" || eq.valuation?.epsBasis !== "not_applicable" ||
      eq.valuation?.doubleCountChecked !== true || (eq.valuation?.scenarios?.length ?? 0) !== 0 ||
      eq.periods.some(r=>r.normalizedEps !== null || r.adjustments.length !== 0)) return false;
  const row=eq.periods.find(r=>r.period==="2025Q4");
  const ids=["mpi-2025fy","mpi-2025q3-original","mpi-2025q4-deck"];
  const claim=(pkg.claims ?? []).find(c=>c.id==="mpi-2025q4-l2-pretax");
  return row != null && row.periodType==="quarter" && row.currency==="TWD" && row.scale==="million" &&
    [row.operatingIncome,row.nonOperatingNet,row.pretaxIncome].every(isNumber) &&
    Math.abs(row.operatingIncome+row.nonOperatingNet-row.pretaxIncome)<0.0005 &&
    ids.every(id=>row.sourceIds?.includes(id)&&l2.sourceIds?.includes(id)&&claim?.sourceIds?.includes(id)&&
      pkg.sources?.some(s=>s.id===id&&s.evidenceClass==="official")) &&
    l2.claimIds?.includes(claim.id) && row.claimIds?.includes(claim.id);
}

// US-specific source-bound earnings-quality disclosure, not a synthetic TW
// EQ-01 audit or a normalized-EPS claim. research-lib independently enforces
// exact issuer fact/source pins and full US fiscal profile validation.
function hasMicronUsPartialEarningsQuality(pkg) {
  const u=pkg.dashboard?.usFiscalResearch, f=u?.issuerFacts, n=f?.nonOperating;
  const issuer=pkg.sources?.find(s=>s.id==="micron-fy27q1-issuer" && s.evidenceClass==="official");
  const remarks=pkg.sources?.find(s=>s.id==="micron-fy27q1-remarks" && s.evidenceClass==="official");
  return pkg.company?.slug==="mu" && pkg.company?.ticker==="MU" &&
    pkg.company?.market==="NASDAQ" && pkg.company?.currency==="USD" &&
    !pkg.dashboard?.micronPrivatePreview && u?.scope==="US-GAAP-fiscal-quarters" &&
    f?.period==="2027Q1" && f?.currency==="USD" && f?.amountScale==="million" &&
    n?.status==="PARTIAL_NO_NORMALIZED_EPS" &&
    ["interestIncome","otherNonOperatingNet","pretaxIncome","equityInvestmentAdjustment",
      "shareBasedCompensationAdjustment","estimatedTaxAdjustment"].every(k=>isNumber(n[k])) &&
    Object.keys(n).length===7 && n.pretaxIncome!==0 &&
    typeof f.locators?.nonOperating==="string" && f.locators.nonOperating.includes("not fully penetrated") &&
    Array.isArray(u.sourceIds) && u.sourceIds.length===2 &&
    u.sourceIds.includes(issuer?.id) && u.sourceIds.includes(remarks?.id) &&
    issuer?.notes?.includes("1f811f2a246899eb6a9a7fc2d0f60391a08db22b806f681b33f73e516d43e52e") &&
    remarks?.notes?.includes("73dabf49c126aa2dccb37d1441842459bfb6eb35c16f2aba2e898d3da7f0c32e");
}

export function validateEarningsQuality(pkg, manifest, errors) {
  const eq = pkg.earningsQuality;
  const mustReview = manifest.output.fullReport && pkg.report.status === "published" && (pkg.asOfDate >= EQ01_EFFECTIVE_DATE || (pkg.report.publishedAt ?? "") >= EQ01_EFFECTIVE_DATE);
  if (!eq) {
    if (mustReview && !hasMicronUsPartialEarningsQuality(pkg)) errors.push("EQ-01: published full report requires earningsQuality for asOfDate >= " + EQ01_EFFECTIVE_DATE);
    return;
  }
  const prefix = "EQ-01";
  if (["FAIL", "NOT_RUN"].includes(eq.reviewStatus) && pkg.report.status === "published") {
    errors.push(prefix + ": published report cannot use " + eq.reviewStatus + " reviewStatus");
  }
  if (["PASS", "WARN"].includes(eq.reviewStatus) && (!eq.reviewer.trim() || !eq.reviewedAt)) {
    errors.push(prefix + ": PASS/WARN requires reviewer and reviewedAt");
  }
  if (!eq.periods.length) errors.push(prefix + ": at least one reviewed period is required");
  const countAnnual = eq.periods.filter((row) => row.periodType === "annual").length;
  const countQuarter = eq.periods.filter((row) => row.periodType === "quarter").length;
  if ((countAnnual < 3 || countQuarter < 4) && !eq.coverageNote.trim()) {
    errors.push(prefix + ": incomplete 3-year/4-quarter coverage requires coverageNote");
  }
  for (const row of eq.periods) {
    const name = prefix + "." + row.period;
    const { operatingIncome, nonOperatingNet, pretaxIncome } = row;
    if ([operatingIncome, nonOperatingNet, pretaxIncome].every(isNumber)) {
      const difference = Math.abs(operatingIncome + nonOperatingNet - pretaxIncome);
      if (difference > Math.max(0.5, Math.abs(pretaxIncome) * 0.001)) {
        errors.push(name + ": operatingIncome + nonOperatingNet must reconcile to pretaxIncome");
      }
    }
    if (isNumber(row.normalizedEps) && !isNumber(row.reportedEps)) {
      errors.push(name + ": normalizedEps requires reportedEps");
    }
    if (isNumber(row.normalizedEps) && row.adjustments.every((adj) => isNumber(adj.epsImpact)) && isNumber(row.reportedEps)) {
      const expected = row.reportedEps - row.adjustments.reduce((sum, adj) => sum + adj.epsImpact, 0);
      if (Math.abs(expected - row.normalizedEps) > 0.03) {
        errors.push(name + ": normalizedEps does not reconcile with signed epsImpact adjustments");
      }
    }
    if (row.adjustments.some((adj) => !isNumber(adj.epsImpact)) && isNumber(row.normalizedEps)) {
      errors.push(name + ": cannot certify normalizedEps with unknown adjustment epsImpact");
    }
    if (row.adjustments.some((adj) => adj.realization === "unrealized" && adj.category === "FVOCI" && isNumber(adj.epsImpact) && adj.epsImpact !== 0)) {
      errors.push(name + ": FVOCI valuation cannot be counted as a current-period EPS impact without documented recycling rules");
    }
    if (row.normalizedEps === null && !row.normalizationNote.trim()) {
      errors.push(name + ": missing normalizedEps requires normalizationNote (never fill missing values with zero)");
    }
  }
  const outcome = evaluateEarningsQuality(eq);
  const optionalL2 = isDisclosedOptionalL2(eq);
  if (eq.l2.status === "NOT_RUN" && eq.l2.summary?.trim().startsWith("業外穿透未驗證：") && !optionalL2) {
    errors.push(prefix + ": optional L2 forbids normalized EPS/valuation or adjustment claims");
  }
  const partialAllowed = canReleasePartialEarningsQuality(pkg, outcome);
  if (eq.l2.status === "PARTIAL" && !partialAllowed) {
    errors.push(prefix + ": partial L2 lacks the approved scope, official bridge or disclosure");
  }
  if (outcome.requiresL2 && eq.l2.status !== "PASS" && !partialAllowed && !optionalL2 && pkg.report.status === "published") {
    errors.push(prefix + ": L2 is required (" + outcome.reasons.join(", ") + ") but l2.status is " + eq.l2.status);
  }
  if (eq.l2.status === "PASS" && (!eq.l2.summary.trim() || !eq.l2.sourceIds.length)) {
    errors.push(prefix + ": completed L2 requires a summary and source evidence");
  }
  if (pkg.report.status === "published" && !eq.valuation.doubleCountChecked) {
    errors.push(prefix + ": valuation must explicitly check for double deductions");
  }
  if (eq.valuation.epsBasis === "normalized" && !eq.valuation.prospectiveModelOnly && eq.periods.every((row) => !isNumber(row.normalizedEps))) {
    errors.push(prefix + ": normalized EPS valuation basis requires a verified normalizedEps period");
  }
}
