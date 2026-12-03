
// Public outputs have no access to verifier-only evidence. New hosts require an explicit code review.
const publicHosts = new Set([
  "mops.twse.com.tw", "mopsov.twse.com.tw", "openapi.twse.com.tw",
  "www.twse.com.tw", "doc.twse.com.tw", "www.saa-symtek.com", "saa-symtek.com",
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
    if (!url || url.protocol!=="https:" || url.username || url.password || url.port ||
        !publicHosts.has(url.hostname.toLowerCase()) || s.evidenceClass!=="official" || s.attachment ||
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

