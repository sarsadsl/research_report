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
