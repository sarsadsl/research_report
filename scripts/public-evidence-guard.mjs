
// Public outputs have no access to verifier-only evidence. New hosts require an explicit code review.
const publicHosts = new Set([
  "mops.twse.com.tw", "mopsov.twse.com.tw", "openapi.twse.com.tw",
  "www.twse.com.tw", "doc.twse.com.tw", "www.saa-symtek.com", "saa-symtek.com",
]);
const mpiIssuerPaths = new Set([
  "/wp-content/uploads/2026/05/%E6%97%BA%E7%9F%BD115.Q1%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E6%AD%A3%E7%A8%BFV2.pdf",
  "/wp-content/uploads/2026/08/%E6%97%BA%E7%9F%BD115.06%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf",
  "/wp-content/uploads/2026/03/%E6%97%BA%E7%9F%BD114.12%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E6%AD%A3%E7%A8%BF.pdf",
  "/wp-content/uploads/2025/03/%E6%97%BA%E7%9F%BD113Q4%E5%90%88%E4%BD%B5%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf",
  "/wp-content/uploads/2026/11/%E6%97%BA%E7%9F%BD115%E7%AC%AC%E4%B8%89%E5%AD%A3%E8%B2%A1%E5%A0%B1%E4%B8%8A%E5%82%B3%E6%9C%AC.pdf",
  "/about/",
  "/investors-relationship/monthly-revenue/",
]);
const restricted = /(?:drive|docs)\.google\.com|drive\.usercontent\.google\.com|file:\/\/|private[-_\s]?evidence|reviewer[-_\s]?only|auditableSourceEvidence|originalSourceExtracts|research-automation[\\/]credentials/i;

export function assertNoVerifierMaterial(value, kind="candidate") {
  // Do not include matched text, source URLs, or private identifiers in error logs.
  const text = String(value ?? "").replace(/\\u002f|&#x0*2f;|&#0*47;/gi,"/").replace(/\\u002e|&#x0*2e;|&#0*46;/gi,".");
  if (restricted.test(text)) throw new Error("Public release blocked: verifier-only material in " + kind);
}

export function assertPublicResearch(pkg) {
  if (!Array.isArray(pkg.sources) || pkg.sources.length === 0)
    throw new Error("Public release blocked: no approved public evidence");
  assertNoVerifierMaterial(JSON.stringify(pkg),"research package");
  const allowed = new Set();
  for (const s of pkg.sources) {
    let url;
    try { url=new URL(s.url); } catch {}
    // Explicit issuer URLs verified against the financial-statements index; no private paths.
    const mpiIssuerSource = pkg.company?.slug === "mpi-6223" && pkg.company?.ticker === "6223" &&
      url?.hostname.toLowerCase() === "www.mpi.com.tw" && !url.search && !url.hash &&
      s.url === url.origin + url.pathname && mpiIssuerPaths.has(url.pathname);
    if (!url || url.protocol!=="https:" || url.username || url.password || url.port ||
        (!publicHosts.has(url.hostname.toLowerCase()) && !mpiIssuerSource) || s.evidenceClass!=="official" || s.attachment ||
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
