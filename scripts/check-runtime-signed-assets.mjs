import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
const hash = path => createHash("sha256").update(readFileSync(path)).digest("hex");
const withdrawn = new Set(JSON.parse(readFileSync("lib/research/withdrawn-reports.json", "utf8")));
const rows = [];
for (const slug of readdirSync("research", {withFileTypes:true}).filter(x=>x.isDirectory()).map(x=>x.name).sort()) {
  const dir = "research/" + slug;
  if (!existsSync(dir+"/verification-certificate.json") || withdrawn.has(slug)) continue;
  const pkg = JSON.parse(readFileSync(dir+"/research-package.json","utf8"));
  if (pkg.report.status !== "published" || pkg.report.visibility === "unlisted") continue;
  const certificate = JSON.parse(readFileSync(dir+"/verification-certificate.json","utf8"));
  const expected = certificate.payload.reportHash;
  assert.match(expected,/^[a-f0-9]{64}$/);
  const relative = "research/reports/"+slug+".html";
  assert.equal(hash("public/"+relative), expected, slug+" public signed HTML");
  if (process.argv.includes("--built")) assert.equal(hash(".open-next/assets/"+relative),expected,slug+" built signed HTML");
  rows.push({slug,reportHash:expected});
}
assert.ok(rows.some(row=>row.slug==="mu"),"Signed MU report missing");
console.log(JSON.stringify({status:"PASS",signedAssets:rows.length,built:process.argv.includes("--built"),rows}));
