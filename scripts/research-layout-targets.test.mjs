import test from "node:test";
import assert from "node:assert/strict";
import {layoutTargets} from "./research-layout-targets.mjs";
import {isVerificationToolingOnly,isResearchCompatibilityOnly} from "./ci-scope.mjs";

test("Linux QC covers all changed canonical and standalone report artifacts once",()=>{
  assert.deepEqual(layoutTargets([
    "research/z-9999/report-profiles.json",
    "public/research/reports/mpi-6223.html",
    "public/research/reports/vpec-2455-experiment.html",
    "research/mpi-6223/verification-certificate.json",
    "research/mpi-6223/raw.pdf",
    "research/../research-package.json",
  ],slug=>["mpi-6223","z-9999"].includes(slug)),["mpi-6223","z-9999"]);
});
test("Adding preflight-only CI cannot implicitly deploy any default report",()=>{
  const files=[".github/workflows/research-linux-layout.yml","scripts/research-layout-targets.mjs","scripts/research-release.mjs","scripts/ci-scope.mjs"];
  assert.equal(isVerificationToolingOnly(files),true);
  assert.equal(isResearchCompatibilityOnly([...files,"scripts/report-renderer.mjs"]),true);
  assert.equal(isResearchCompatibilityOnly([...files,"scripts/report-renderer.mjs","research/mpi-6223/report-profiles.json"]),false);
});

test('generic broker compatibility never selects default report; any real report or app changes still require release',()=>{
  const code=['scripts/report-renderer.mjs','scripts/broker-study-display.mjs','scripts/broker-study-display.test.mjs','scripts/research-lib.mjs','verification/broker_study.py','research_system/schemas/research-package-v1.schema.json'];
  assert.equal(isResearchCompatibilityOnly(code),true);
  assert.equal(isResearchCompatibilityOnly([...code,'research/uis-2404/research-package.json']),false);
  assert.equal(isResearchCompatibilityOnly([...code,'public/research/reports/uis-2404.html']),false);
  assert.equal(isResearchCompatibilityOnly([...code,'app/page.tsx']),false);
  assert.equal(isResearchCompatibilityOnly([...code,'db/schema.sql']),false);
});
