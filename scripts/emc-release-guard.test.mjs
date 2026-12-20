import { readFile } from "node:fs/promises";
import assert from "node:assert/strict";
import { test } from "node:test";
import { assertPublicResearch, assertNoVerifierMaterial } from "./public-evidence-guard.mjs";
import { evaluateEarningsQuality, canReleasePartialEarningsQuality } from "./earnings-quality.mjs";

const load = async () => JSON.parse(await readFile(new URL("../research/emc-2383/research-package.json", import.meta.url), "utf8"));
test("EMC allows only the specific official issuer filings", async () => {
  const source = await load();
  assert.doesNotThrow(() => assertPublicResearch(source));
  const mutate = [
    p => p.sources[0].url += "?download=1",
    p => p.sources[0].id = "other",
    p => p.sources[0].visibility = "private",
    p => p.sources[0].url = "https://drive.google.com/example",
    p => p.company.slug = "unrelated",
  ];
  for (const fn of mutate) {
    const p = structuredClone(source);
    fn(p);
    assert.throws(() => assertPublicResearch(p));
  }
});
test("EMC partial L2 cannot cover unverified periods, altered bridges, or normalized EPS", async () => {
  const source = await load();
  const outcome = evaluateEarningsQuality(source.earningsQuality);
  assert.equal(canReleasePartialEarningsQuality(source,outcome), true);
  const mutate = [
    p => p.earningsQuality.periods.find(r=>r.period==="2025Q2").pretaxIncome += 0.001,
    p => p.earningsQuality.periods.find(r=>r.period==="2025Q3").normalizedEps = 2,
    p => p.earningsQuality.l2.verifiedPeriods[1] = "2024FY",
    p => p.earningsQuality.l2.unverifiedFields.pop(),
    p => p.earningsQuality.l2.claimIds = ["bridge-2025q2"],
  ];
  for (const fn of mutate) {
    const p = structuredClone(source);
    fn(p);
    assert.equal(canReleasePartialEarningsQuality(p,outcome), false);
  }
});
test("EMC compiled report has chart and nine-cell scenario grid, not reviewer material", async () => {
  const h = await readFile(new URL("../public/research/reports/emc-2383.html", import.meta.url), "utf8");
  assertNoVerifierMaterial(h,"HTML");
  assert.match(h,/broker-eps-title/);
  const table = h.match(/<table[^>]*broker-eps-sensitivity[^>]*>([\s\S]*?)<\/table>/);
  assert.ok(table);
  assert.equal((table[1].match(/<td>/g)||[]).length,12);
  assert.match(table[1],/4,774\.95/);
});
