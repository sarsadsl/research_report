import assert from "node:assert/strict";
import test from "node:test";
import { mkdtemp, mkdir, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { createHash } from "node:crypto";
import { signedReportAssetPins, assertSignedReportAssets } from "./signed-report-assets.mjs";
import { checkProduction } from "./research-release.mjs";
import { assertUnchanged, executeRelease, parsePublishArgs } from "./research-publish-lib.mjs";
import { expectedReportPages, hashFiles, parseDeployment, treeFiles } from "./research-publish.mjs";
import { assertSingleRestoreTransition, withdrawalListPath, assertSingleReportPaths, classifyPush, isDocumentationOnly, isWithdrawalOnly, researchSlugs } from "./ci-scope.mjs";

const candidate = { reportHash: "report-sha", expectedPages: 14, buildHash: "build-sha" };
const qcResult = () => ({
  websiteParity: true, reportHash: "report-sha",
  results: ["desktop", "laptop", "mobile"].map(name => ({
    name, version: "p1.6-layout-qc", pages: 14, dots: 14, profile: "full-research",
    fallbacks: 0, overflows: [], overlaps: [], clippings: [], horizontalOverflow: 0,
    viewport: name === "desktop" ? {width:1440,height:1000} : name === "laptop" ? {width:1024,height:768} : {width:390,height:844}, runtimeErrors: [],
  })),
});

test("publisher distinguishes canonical source pages from rendered page target", () => {
  const baseline = '<section class="page"></section>'.repeat(8);
  assert.equal(expectedReportPages(baseline,{sourcePages:8,expectedPages:14}),14);
  assert.equal(expectedReportPages(baseline,{}),8);
});

function harness(overrides = {}) {
  const effects = [], snapshots = [];
  const record = { status: "RUNNING", stages: {} };
  const actions = {
    save: async value => snapshots.push(structuredClone(value)),
    validate: async () => "source-sha",
    sourceHash: async () => "source-sha",
    build: async () => effects.push("build"),
    candidate: async () => structuredClone(candidate),
    qc: async () => qcResult(),
    verify: async () => {},
    verifyCertificate: async () => {
      effects.push("verify-certificate");
      return { status: "PASS", currentValidationStatus: "NOT_VERIFIED", payloadHash: "signed-payload" };
    },
    archive: async () => effects.push("archive"),
    import: async () => { effects.push("remote-import"); return { runId: "run-1" }; },
    deploy: async () => { effects.push("remote-deploy"); return { status: "SUCCESS", versionId: "version-1" }; },
    ...overrides,
  };
  return { record, effects, snapshots, actions };
}

test("publish defaults to validation only and accepts any safe research slug", () => {
  assert.equal(parsePublishArgs(["vpec-2455"]).remote, false);
  assert.equal(parsePublishArgs(["vpec-2455", "--dry-run"]).remote, false);
  assert.equal(parsePublishArgs(["vpec-2455", "--remote"]).remote, true);
  assert.equal(parsePublishArgs(["other-company"]).slug,"other-company");
  assert.equal(parsePublishArgs(["delta-2308","--remote","--public-preview"]).publicPreview,true);
  assert.throws(()=>parsePublishArgs(["delta-2308","--public-preview"]), /requires --remote/);
  for (const args of [[], ["../x"], ["vpec-2455", "--remote", "--dry-run"], ["vpec-2455", "--skip-qc"]]) {
    assert.throws(() => parsePublishArgs(args));
  }
});

test("dry-run completes QC and archives evidence without any external effect", async () => {
  const h = harness();
  const record = await executeRelease({ remote: false }, h.actions, h.record);
  assert.equal(record.status, "VALIDATED_NOT_DEPLOYED");
  assert.deepEqual(h.effects, ["build", "archive"]);
  assert.equal(record.stages.qc.status, "PASS");
  assert.equal(record.import, undefined);
});

test("successful release imports and deploys only after QC and archiving", async () => {
  const h = harness();
  const record = await executeRelease({ remote: true }, h.actions, h.record);
  assert.deepEqual(h.effects, ["build", "archive", "verify-certificate", "remote-import", "remote-deploy"]);
  assert.equal(record.status, "DEPLOYED");
  assert.equal(record.stages.certificate.status, "PASS");
  assert.equal(record.certificateVerification.status, "PASS");
  assert.equal(record.import.runId, "run-1");
  assert.equal(record.deployment.versionId, "version-1");
  assert.ok(h.snapshots.some(snapshot => snapshot.stages.import?.status === "RUNNING" && snapshot.stages.certificate.status === "PASS"));
});

test("every pre-release failure prevents both D1 and deployment and saves failure evidence", async t => {
  for (const action of ["validate", "build", "candidate", "qc", "archive", "verify", "verifyCertificate"]) {
    await t.test(action, async () => {
      const h = harness({ [action]: async () => { throw new Error("deliberate failure"); } });
      await assert.rejects(executeRelease({ remote: true }, h.actions, h.record), /deliberate failure/);
      assert.equal(h.effects.includes("remote-import"), false);
      assert.equal(h.effects.includes("remote-deploy"), false);
      assert.equal(h.snapshots.at(-1).status, "FAILED");
      assert.ok(h.record.failedStage);
    });
  }
});

test("missing/failed/mismatched QC never becomes a passing release", async t => {
  const corruptions = {
    overflow: qc => qc.results[0].overflows.push({ page: 3, pixels: 10 }),
    missingArray: qc => delete qc.results[0].overlaps,
    missingHorizontal: qc => delete qc.results[0].horizontalOverflow,
    missingMobile: qc => qc.results.pop(),
    duplicateViewport: qc => qc.results[1].name = "desktop",
    staleReport: qc => qc.reportHash = "old-report",
    parityFailure: qc => qc.websiteParity = false,
    wrongViewport: qc => qc.results[1].viewport.width = 500,
    runtimeError: qc => qc.results[1].runtimeErrors.push("uncaught error"),
  };
  for (const [name, corrupt] of Object.entries(corruptions)) {
    await t.test(name, async () => {
      const h = harness({ qc: async () => { const qc = qcResult(); corrupt(qc); return qc; } });
      await assert.rejects(executeRelease({ remote: true }, h.actions, h.record));
      assert.deepEqual(h.effects, ["build"]);
      assert.equal(h.record.failedStage, "qc");
      assert.ok(h.record.qc, "failed QC diagnostics must be retained");
    });
  }
});

test("source changes during build block the release before QC/import", async () => {
  const h = harness({ sourceHash: async () => "changed-source" });
  await assert.rejects(executeRelease({ remote: true }, h.actions, h.record), /changed/);
  assert.deepEqual(h.effects, ["build"]);
});

test("drift immediately before import is blocked", async () => {
  let checks = 0;
  const h = harness({ verify: async () => { if (++checks === 2) throw new Error("changed before import"); } });
  await assert.rejects(executeRelease({ remote: true }, h.actions, h.record), /changed before import/);
  assert.equal(h.effects.includes("remote-import"), false);
});

test("import failure or post-import drift blocks deployment without pretending to roll D1 back", async t => {
  await t.test("import failure", async () => {
    const h = harness({ import: async () => { throw new Error("verification failed"); } });
    await assert.rejects(executeRelease({ remote: true }, h.actions, h.record), /verification failed/);
    assert.equal(h.effects.includes("remote-deploy"), false);
    assert.equal(h.record.stages.import.status, "FAIL");
  });
  await t.test("drift after import", async () => {
    let checks = 0;
    const h = harness({ verify: async () => { if (++checks === 3) throw new Error("changed after import"); } });
    await assert.rejects(executeRelease({ remote: true }, h.actions, h.record), /changed after import/);
    assert.equal(h.record.stages.import.status, "PASS");
    assert.equal(h.effects.includes("remote-deploy"), false);
    assert.match(h.record.error, /not rolled back/);
  });
});

test("deployment failure retains verified import and QC evidence", async () => {
  const h = harness({ deploy: async () => { throw new Error("deploy failed"); } });
  await assert.rejects(executeRelease({ remote: true }, h.actions, h.record));
  assert.equal(h.record.stages.import.status, "PASS");
  assert.equal(h.record.qc.reportHash, "report-sha");
  assert.equal(h.record.status, "FAILED");
});

test("built artifact digest detects modified, added and removed files", async t => {
  const root = await mkdtemp(join(tmpdir(), "research-release-test-"));
  t.after(() => rm(root, { recursive: true, force: true }));
  await mkdir(join(root, "build"));
  const file = join(root, "build", "worker.js");
  await writeFile(file, "accepted");
  const digest = () => treeFiles(root, "build").then(files => hashFiles(root, files));
  const accepted = await digest();
  await writeFile(file, "changed");
  assert.throws(() => assertUnchanged(accepted, "other"), /changed/);
  assert.notEqual(await digest(), accepted);
  await writeFile(file, "accepted");
  await writeFile(join(root, "build", "extra.js"), "extra");
  assert.notEqual(await digest(), accepted);
  await rm(file);
  assert.notEqual(await digest(), accepted);
});

test("deployment metadata includes the actual version ID and public URL", () => {
  assert.deepEqual(parseDeployment("https://research-report.example.workers.dev\nCurrent Version ID: 8bd92a8e-4064-4138-93e4-7cd7f25d7544"), {
    status: "SUCCESS", versionId: "8bd92a8e-4064-4138-93e4-7cd7f25d7544", urls: ["https://research-report.example.workers.dev"],
  });
});

test("only an explicit documentation allowlist skips publishing", () => {
  assert.equal(isDocumentationOnly(["README.md", "research_system/RESEARCH_QC.md", "docs/guide.md"]), true);
  for (const files of [[], ["README.md", "app/page.tsx"], ["research/x/notes.md"], ["research_system/schemas/a.json"], ["public/README.md"], [".github/workflows/deploy-cloudflare.yml"]]) {
    assert.equal(isDocumentationOnly(files), false);
  }
});

test("CI scope resolves a single research slug from changed package paths", () => {
  assert.deepEqual(researchSlugs(["research/jingu-8358/research-package.json", "research/jingu-8358/manifest.json"]), ["jingu-8358"]);
  assert.deepEqual(researchSlugs(["app/page.tsx", "public/research/reports/jingu-8358.html"]), []);
});

test("CI scope uses the whole push range and catches renames out of runtime paths", async t => {
  const root = await mkdtemp(join(tmpdir(), "research-scope-test-"));
  t.after(() => rm(root, { recursive: true, force: true }));
  const git = args => {
    const result = spawnSync("git", args, { cwd: root, encoding: "utf8" });
    assert.equal(result.status, 0, result.stderr);
    return result.stdout.trim();
  };
  git(["init"]);
  await mkdir(join(root, "public"));
  await writeFile(join(root, "public", "note.md"), "visible content\n");
  git(["add", "."]);
  const commit = () => git(["-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "fixture"]);
  commit();
  const before = git(["rev-parse", "HEAD"]);
  git(["mv", "public/note.md", "README.md"]);
  commit();
  const event = join(root, "event.json"), output = join(root, "output.txt");
  await writeFile(event, JSON.stringify({ before, after: git(["rev-parse", "HEAD"]) }));
  const script = fileURLToPath(new URL("./ci-scope.mjs", import.meta.url));
  const result = spawnSync(process.execPath, [script], { cwd: root, encoding: "utf8", env: { ...process.env, GITHUB_EVENT_NAME: "push", GITHUB_EVENT_PATH: event, GITHUB_OUTPUT: output } });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /No explicit changed research slug/);
  await assert.rejects(readFile(output, "utf8"), {code:"ENOENT"});
});

test("withdrawals cannot carry a package or unrelated app changes", () => {
  const list="lib/research/withdrawn-reports.json";
  assert.equal(isWithdrawalOnly([list,"public/research/reports/saa-6438.html"]),true);
  assert.equal(isWithdrawalOnly([list,"research/saa-6438/manifest.json"]),false);
  assert.equal(isWithdrawalOnly([list,"app/page.tsx"]),false);
  assert.equal(isWithdrawalOnly(["public/research/reports/saa-6438.html"]),false);
});

// Exact path sets from the three successful PR merges whose DEPLOY jobs failed.
const compatibilityHistory = {
  "380391547ae151b77cb3aa5d9ba8608143f68287": [
    "lib/research/types.ts", "research_system/schemas/research-package-v1.schema.json", "scripts/broker-study-display.mjs",
    "scripts/public-evidence-guard.mjs", "scripts/report-renderer.mjs", "scripts/report-renderer.test.mjs", "scripts/research-lib.mjs",
    "scripts/research-lib.test.mjs", "verification/broker_study.py", "verification/gemini_review.py", "verification/generic_review_context.py", "verification/test_gemini_review.py",
  ],
  "9165923753473698db908c90c936bc5d7b2edb09": ["scripts/historical-broker-eps.test.mjs", "scripts/public-evidence-guard.mjs"],
  "e808a2b74ce6fe524de6d595bb116254e615b1ff": [
    "app/research/[slug]/page.tsx", "lib/research/dashboard.ts", "lib/research/types.ts", "package.json", "research_system/schemas/research-package-v1.schema.json",
    "scripts/fixtures/micron-public-fy27q1-details.json", "scripts/fixtures/micron-public-issuer-facts.json", "scripts/fixtures/micron-raw-history-pins.json",
    "scripts/micron-history-precision.mjs", "scripts/micron-history-precision.test.mjs", "scripts/micron-issuer-adapter.test.mjs", "scripts/micron-issuer-precision.mjs",
    "scripts/public-evidence-guard.mjs", "scripts/report-renderer.mjs", "scripts/research-eps-lib.mjs", "scripts/research-lib.mjs", "verification/recompute.py",
    "verification/test_micron_history_precision.py", "verification/test_micron_precision.py",
  ],
};

test("all three previously failed push ranges stage compatibility without any publish slug", () => {
  for (const [merge, files] of Object.entries(compatibilityHistory)) {
    // Verify fixtures against actual merge history when available; source-only worker copies
    // still test the same immutable path list rather than depend on Git history being present.
    const available = spawnSync("git", ["cat-file", "-e", merge+"^1"], {encoding:"utf8"});
    if (available.status === 0) {
      const diff = spawnSync("git", ["diff", "--name-only", "--no-renames", "-z", merge+"^1", merge], {encoding:"utf8"});
      assert.equal(diff.status, 0, diff.stderr);
      assert.deepEqual(diff.stdout.split("\0").filter(Boolean).sort(), [...files].sort());
    }
    assert.deepEqual(classifyPush(files), {kind:"staging", slug:""});
  }
});

test("compatibility plus unknown paths, seed, generated data or report assets without canonical slug fails closed", () => {
  const code = compatibilityHistory["e808a2b74ce6fe524de6d595bb116254e615b1ff"];
  for (const path of ["app/page.tsx", "app/api/research/route.ts", "scripts/fixtures/private.json", "db/schema.sql", "db/seed/2404.sql", "lib/research/generated/uis-2404.json", "public/research/reports/uis-2404.html"]) {
    assert.throws(()=>classifyPush([...code,path]), /No explicit changed research slug/);
  }
  assert.throws(()=>classifyPush(["research/uis-2404/research-package.json", "research/mu/manifest.json"]), /only one research slug/);
  assert.throws(()=>classifyPush(["research/uis-2404/notes.md"]), /No changed canonical report artifact/);
  assert.throws(()=>classifyPush([]), /Empty push range/);
});

test("signed release paths are limited to the single selected report and known compatibility code", () => {
  const release = ["research/uis-2404/research-package.json", "research/uis-2404/manifest.json", "research/uis-2404/report-profiles.json", "research/uis-2404/verification-certificate.json", "db/seed/2404.sql", "lib/research/generated/uis-2404.json", "public/research/reports/uis-2404.html"];
  const pkg = {company:{slug:"uis-2404", ticker:"2404"}};
  const profiles = {profiles:{"full-research":{output:"public/research/reports/uis-2404.html"}}};
  assert.deepEqual(classifyPush(release), {kind:"publish", slug:"uis-2404"});
  assert.doesNotThrow(()=>assertSingleReportPaths([...release,"scripts/report-renderer.mjs"], "uis-2404", pkg, profiles));
  for (const path of ["db/seed/MU.sql", "lib/research/generated/avc-3017.json", "public/research/reports/mu.html", "lib/research/withdrawn-reports.json", "app/page.tsx", "db/schema.sql", "research/uis-2404/source-secret.json"]) {
    assert.throws(()=>assertSingleReportPaths([...release,path],"uis-2404",pkg,profiles), /Unrelated\/unknown paths/);
  }
  assert.throws(()=>assertSingleReportPaths(release,"uis-2404",pkg,{profiles:{...profiles.profiles,other:{output:"public/research/reports/mu.html"}}}), /outside the release slug/);
  assert.throws(()=>assertSingleReportPaths(release,"uis-2404",{company:{slug:"mu",ticker:"MU"}},profiles), /identity mismatch/);
  assert.throws(()=>assertSingleReportPaths(release,"uis-2404",pkg,{profiles:{...profiles.profiles,other:{output:"public/research/reports/uis-2404-unrelated.html"}}}), /outside the release slug/);
});

test("CI entrypoint stages compatibility, gates explicit report and rejects missing range/manual slug", async t => {
  const root=await mkdtemp(join(tmpdir(),"research-explicit-scope-"));
  t.after(()=>rm(root,{recursive:true,force:true}));
  const git=args=>{
    const result=spawnSync("git",args,{cwd:root,encoding:"utf8"});
    assert.equal(result.status,0,result.stderr);
    return result.stdout.trim();
  };
  const commit=()=>{git(["add","."]);git(["-c","user.name=Test","-c","user.email=test@example.invalid","commit","-m","fixture"]);return git(["rev-parse","HEAD"]);};
  const file=async(path,contents)=>{await mkdir(join(root,...path.split("/").slice(0,-1)),{recursive:true});await writeFile(join(root,path),contents);};
  git(["init"]);await file("README.md","fixture");const base=commit();
  for (const path of compatibilityHistory["e808a2b74ce6fe524de6d595bb116254e615b1ff"]) await file(path,"staged change");
  const staged=commit();
  const event=join(root,"../",`scope-event-${root.split(/[\\/]/).at(-1)}.json`), output=event+".out";
  t.after(async()=>{await rm(event,{force:true});await rm(output,{force:true});});
  const run=async(eventName, slug, before, after)=>{
    await rm(output,{force:true});await writeFile(event,JSON.stringify({before,after}));
    return spawnSync(process.execPath,[fileURLToPath(new URL("./ci-scope.mjs",import.meta.url))],{cwd:root,encoding:"utf8",env:{...process.env,GITHUB_EVENT_NAME:eventName,GITHUB_EVENT_PATH:event,GITHUB_OUTPUT:output,RESEARCH_SLUG:slug}});
  };
  let result=await run("push","vpec-2455",base,staged);
  assert.equal(result.status,0,result.stderr);
  assert.equal(await readFile(output,"utf8"),"publish=false\nslug=\nwithdraw=false\n");
  await file("research/mu/research-package.json",JSON.stringify({company:{slug:"mu",ticker:"MU"}}));
  await file("research/mu/report-profiles.json",JSON.stringify({profiles:{"full-research":{output:"public/research/reports/mu.html"}}}));
  await file("public/research/reports/mu.html","signed release candidate");
  await file("db/seed/MU.sql","-- seed");
  await file("lib/research/generated/mu.json","{}");
  const release=commit();
  result=await run("push","vpec-2455",staged,release);
  assert.equal(result.status,0,result.stderr);
  assert.equal(await readFile(output,"utf8"),"publish=true\nslug=mu\nwithdraw=false\n");
  result=await run("push","vpec-2455","0".repeat(40),release);
  assert.notEqual(result.status,0);assert.match(result.stderr,/Invalid push range/);await assert.rejects(readFile(output,"utf8"),{code:"ENOENT"});
  result=await run("push","vpec-2455",base,staged);
  assert.notEqual(result.status,0);assert.match(result.stderr,/Checkout does not match/);
  for (const slug of ["", "../vpec-2455", "mu\nwithdraw=true"]) {
    result=await run("workflow_dispatch",slug,undefined,undefined);
    assert.notEqual(result.status,0);assert.match(result.stderr,/explicit research slug/);
    await assert.rejects(readFile(output,"utf8"),{code:"ENOENT"});
  }
  result=await run("workflow_dispatch","mu",undefined,undefined);
  assert.equal(result.status,0,result.stderr);
  assert.equal(await readFile(output,"utf8"),"publish=true\nslug=mu\nwithdraw=false\n");
});

// The classifier's staging/no-op output cannot reach a credentialed build or import step.
test("Cloudflare workflow keeps signature and remote steps gated by classifier outputs", async () => {
  const workflow=(await readFile(new URL("../.github/workflows/deploy-cloudflare.yml",import.meta.url),"utf8")).replaceAll("\r\n","\n");
  assert.doesNotMatch(workflow,/default:\s*vpec-2455/);
  const byStep=name=>workflow.split(`      - name: ${name}\n`)[1]?.split("      - name:")[0] ?? "";
  assert.match(byStep("Verify signed research certificate before Cloudflare configuration"),/if: steps\.scope\.outputs\.publish == 'true'/);
  assert.match(byStep("Validate, build, QC, import and deploy"),/if: steps\.scope\.outputs\.publish == 'true'/);
  assert.match(byStep("Deploy withdrawal without touching D1"),/if: steps\.scope\.outputs\.withdraw == 'true'/);
  assert.match(byStep("Generate Wrangler config"),/if: steps\.scope\.outputs\.publish == 'true' \|\| steps\.scope\.outputs\.withdraw == 'true'/);
});


test("production readback tolerates slow archive index but keeps exact report hash and bounded deadline", async () => {
  const body = "synthetic signed report";
  const hash = createHash("sha256").update(body).digest("hex");
  let time = 0;
  const timeouts = [];
  const result = await checkProduction("test-1234", hash, {
    now: () => time, sleep: async ms => { time += ms; },
    timeoutSignal: ms => { timeouts.push(ms); return { budget: ms }; },
    fetchImpl: async (url, { signal, cache }) => {
      assert.equal(cache,"no-store");
      if (url.endsWith("/research")) {
        assert.ok(signal.budget >= 16_638);
        time += 16_638;
        return new Response('<a href="/research/test-1234">Report</a>');
      }
      return new Response(body);
    },
  });
  assert.equal(result.reportHash, hash);
  assert.deepEqual(timeouts,[45_000,45_000]);
});

test("production readback exhausts its 120 second budget without accepting wrong HTML", async () => {
  const hash = createHash("sha256").update("correct").digest("hex");
  let time = 0;
  const timeouts = [];
  await assert.rejects(checkProduction("test-1234", hash, {
    now: () => time, sleep: async ms => { time += ms; },
    timeoutSignal: ms => { timeouts.push(ms); return { budget: ms }; },
    fetchImpl: async (url, { signal }) => {
      if (url.endsWith("/research")) {
        time += signal.budget;
        return new Response('<a href="/research/test-1234">Report</a>');
      }
      return new Response("wrong");
    },
  }), /Production report hash or archive listing could not be verified/);
  assert.equal(time,120_000);
  assert.deepEqual(timeouts,[45_000,45_000,45_000,45_000,20_000,20_000]);
});

test("production readback retries a timeout but never accepts an absent archive listing", async () => {
  const body = "signed report";
  const hash = createHash("sha256").update(body).digest("hex");
  let time = 0, indexCalls = 0;
  await assert.rejects(checkProduction("test-1234",hash,{
    now: () => time, sleep: async ms => { time += ms; },
    timeoutSignal: ms => ({budget: ms}),
    fetchImpl: async (url,{signal}) => {
      if (url.endsWith("/research")) {
        indexCalls++;
        time += signal.budget;
        if (indexCalls === 1) throw new DOMException("synthetic timeout", "TimeoutError");
        return new Response('<a href="/research/other-9999">Other report</a>');
      }
      return new Response(body);
    },
  }), /Production report hash or archive listing could not be verified/);
  assert.equal(indexCalls,3);
  assert.equal(time,120_000);
});

test("actual seeded MU quarterly dashboard is accepted without fabricating monthly revenue or EPS consensus", async () => {
  const { DatabaseSync } = await import("node:sqlite");
  const { transpileModule, ModuleKind, ScriptTarget } = await import("typescript");
  const source = await readFile(new URL("../lib/research/dashboard-config.ts", import.meta.url), "utf8");
  const js = transpileModule(source, { compilerOptions: { module: ModuleKind.ESNext, target: ScriptTarget.ES2022 } }).outputText;
  const mod = await import("data:text/javascript;base64," + Buffer.from(js).toString("base64"));
  const db = new DatabaseSync(":memory:");
  try {
    for (const file of ["0001_research_p0.sql", "0002_research_runs.sql", "0003_research_earnings_quality.sql", "0004_research_earnings_quality_partial.sql"]) {
      db.exec(await readFile(new URL("../db/migrations/" + file, import.meta.url), "utf8"));
    }
    db.exec(await readFile(new URL("../db/seed/MU.sql", import.meta.url), "utf8"));
    const company = db.prepare("SELECT market,currency FROM research_companies WHERE id=?").get("mu");
    const row = db.prepare("SELECT content_json FROM research_report_sections WHERE report_id=? AND section_key=?").get("mu-draft", "dashboard-config");
    const actual = JSON.parse(row.content_json);
    // Exact prior predicate incorrectly rejected this valid D1 content.
    assert.equal(Boolean(actual.monthlyRevenue), false);
    const config = mod.parseDashboardConfig(row.content_json, company);
    assert.ok(config);
    assert.equal(config.monthlyRevenue, null);
    assert.equal(config.quarterlyRevenue.unitLabel, "USD million");
    assert.equal(mod.headlineForecastYear(config), undefined);
    assert.ok(!mod.forecastRangeLabel(config).includes("Infinity"));
    assert.equal(db.prepare("SELECT count(*) count FROM research_financial_actuals WHERE company_id=?").get("mu").count, 21);
    assert.equal(db.prepare("SELECT count(*) count FROM research_forecasts WHERE company_id=?").get("mu").count, 0);
    assert.equal(db.prepare("SELECT count(*) count FROM research_monthly_revenue WHERE company_id=?").get("mu").count, 0);
    for (const bad of [{...actual, monthlyRevenue:undefined}, {...actual, quarterlyRevenue:undefined}, {...actual, quarterlyRevenue:{...actual.quarterlyRevenue,sourceIds:[]}}, {...actual,headlineForecastYears:[null]}]) {
      assert.equal(mod.parseDashboardConfig(JSON.stringify(bad), company), null);
    }
    assert.equal(mod.parseDashboardConfig(row.content_json, {market:"TW",currency:"TWD"}), null);
    const taiwan = JSON.parse(await readFile(new URL("../research/acter-5536/research-package.json", import.meta.url), "utf8"));
    const tw = mod.parseDashboardConfig(JSON.stringify(taiwan.dashboard), taiwan.company);
    assert.ok(tw);
    assert.equal(mod.headlineForecastYear(tw), undefined);
    const oldTw = JSON.parse(await readFile(new URL("../research/umc-2303/research-package.json", import.meta.url), "utf8"));
    const old = mod.parseDashboardConfig(JSON.stringify(oldTw.dashboard),oldTw.company);
    assert.ok(old);
    assert.equal(mod.headlineForecastYear(old), Math.max(...oldTw.dashboard.headlineForecastYears));
    assert.equal(mod.parseDashboardConfig(JSON.stringify({...taiwan.dashboard,monthlyRevenue:{...taiwan.dashboard.monthlyRevenue,cumulativeThroughMonth:13}}),taiwan.company),null);
  } finally { db.close(); }
});

test("bulk publication pins every nonwithdrawn signed report asset and rejects built tampering", async () => {
  const root=await mkdtemp(join(tmpdir(),"signed-report-pins-"));
  try {
    async function put(file,value){const path=join(root,file);await mkdir(join(path,".."),{recursive:true});await writeFile(path,value);}
    const body="signed bytes",hash=createHash("sha256").update(body).digest("hex");
    await put("lib/research/withdrawn-reports.json",JSON.stringify(["gone-3"]));
    for(const slug of ["alpha-1","beta-2","gone-3"]){
      const file=`public/research/reports/${slug}.html`;
      await put(`research/${slug}/verification-certificate.json`,JSON.stringify({payload:{slug,reportHash:hash}}));
      await put(`research/${slug}/report-profiles.json`,JSON.stringify({profiles:{"full-research":{output:file}}}));
      if(slug!=="gone-3"){await put(file,body);await put(`.open-next/assets/research/reports/${slug}.html`,body);}
    }
    const pins=await signedReportAssetPins(root);
    assert.equal(pins.size,2);
    await assertSignedReportAssets(root,pins,{built:true});
    await put(".open-next/assets/research/reports/beta-2.html","tampered build");
    await assert.rejects(assertSignedReportAssets(root,pins,{built:true}),/built asset mismatch/);
    await put("public/research/reports/alpha-1.html","tampered source");
    await assert.rejects(signedReportAssetPins(root),/asset hash mismatch/);
  }finally{await rm(root,{recursive:true,force:true});}
});

test("matrix code plus signed asset protection is staging-only and never chooses a publish slug",()=>{
  assert.deepEqual(classifyPush(["scripts/report-components.mjs","scripts/report-qc.mjs","scripts/broker-study-display.mjs","scripts/materialize-reports.mjs","scripts/signed-report-assets.mjs","scripts/research-publish.mjs","scripts/research-publish.test.mjs","scripts/ci-scope.mjs"]),{kind:"staging",slug:""});
});
test("single held slug restore requires exact list transition and newly signed report artifacts",()=>{
  const slug="test-1234",pkg={company:{slug,ticker:"1234"}};
  const profile={profiles:{"full-research":{output:`public/research/reports/${slug}.html`}}};
  const before=["older-1111",slug,"held-2222"],after=["older-1111","held-2222"];
  const restore=assertSingleRestoreTransition(slug,before,after);
  const files=[withdrawalListPath,`research/${slug}/manifest.json`,`research/${slug}/research-package.json`,
    `research/${slug}/verification-certificate.json`,`public/research/reports/${slug}.html`,"db/seed/1234.sql",`lib/research/generated/${slug}.json`];
  assert.deepEqual(classifyPush(files),{kind:"publish",slug});
  assert.doesNotThrow(()=>assertSingleReportPaths(files,slug,pkg,profile,restore));
  assert.throws(()=>assertSingleReportPaths(files,slug,pkg,profile),/Unrelated\/unknown paths/);
  for(const bad of [[],before,["held-2222","older-1111"],[...after,"new-3333"],["older-1111"],[...after,"held-2222"]])
    assert.throws(()=>assertSingleRestoreTransition(slug,before,bad),/exactly the selected/);
  assert.throws(()=>assertSingleRestoreTransition(slug,after,after),/exactly the selected/);
  for(const omitted of files)assert.throws(()=>assertSingleReportPaths(files.filter(f=>f!==omitted),slug,pkg,profile,restore),/new signed package/);
  assert.throws(()=>assertSingleReportPaths([...files,"public/research/reports/other-5678.html"],slug,pkg,profile,restore),/Unrelated\/unknown paths/);
  assert.throws(()=>assertSingleReportPaths([...files,"scripts/report-renderer.mjs"],slug,pkg,profile,restore),/Unrelated\/unknown paths/);
});

test("restore readback requires exact signed HTML, selected index entry, dynamic reader and other holds", async()=>{
  const slug="test-1234",body="signed restored report",hash=createHash("sha256").update(body).digest("hex");
  const restore=assertSingleRestoreTransition(slug,["held-2222",slug],["held-2222"]);
  const makeFetch=({heldStatus=404,duplicate=false,staticBody=body,dynamicStatus=200}={})=>async url=>{
    if(url.endsWith("/research")) return new Response('<a href="/research/test-1234">Report</a>'+ (duplicate?'<a href="/research/test-1234">Duplicate</a>':""));
    if(url.endsWith("/research/test-1234")) return new Response("dynamic",{status:dynamicStatus});
    if(url.includes("held-2222")) return new Response("held",{status:heldStatus});
    if(url.endsWith(".html"))return new Response(staticBody);
    return new Response(body);
  };
  let time=0;
  const opts=fetchImpl=>({restore,fetchImpl,now:()=>time,sleep:async ms=>{time+=ms},timeoutSignal:()=>({})});
  const result=await checkProduction(slug,hash,opts(makeFetch()));
  assert.equal(result.restored,true);assert.equal(result.otherHoldsVerified,1);
  for(const bad of [{heldStatus:200},{duplicate:true},{staticBody:"tampered"},{dynamicStatus:404}]){
    time=0;await assert.rejects(checkProduction(slug,hash,opts(makeFetch(bad))),/Production report hash or archive listing/);
  }
});

test("actual CI push gate distinguishes atomic signed restoration from list-only or multi-hold changes", async t=>{
  const root=await mkdtemp(join(tmpdir(),"restore-scope-"));
  t.after(()=>rm(root,{recursive:true,force:true}));
  const git=args=>{const x=spawnSync("git",args,{cwd:root,encoding:"utf8"});assert.equal(x.status,0,x.stderr);return x.stdout.trim();};
  const put=async(file,body)=>{await mkdir(join(root,...file.split("/").slice(0,-1)),{recursive:true});await writeFile(join(root,file),body);};
  const commit=()=>{git(["add","."]);git(["-c","user.name=Test","-c","user.email=test@example.invalid","commit","-m","fixture"]);return git(["rev-parse","HEAD"]);};
  git(["init"]);const slug="restore-1234";
  await put(withdrawalListPath,JSON.stringify([slug,"held-2222"]));await put("README.md","fixture");
  await put(`research/${slug}/research-package.json`,JSON.stringify({company:{slug,ticker:"1234"},report:{version:"old"}}));
  await put(`research/${slug}/manifest.json`,"old");await put(`research/${slug}/verification-certificate.json`,"old");
  await put(`research/${slug}/report-profiles.json`,JSON.stringify({profiles:{"full-research":{output:`public/research/reports/${slug}.html`}}}));
  const before=commit();
  const event=root+"-event.json",output=root+"-out";t.after(async()=>{await rm(event,{force:true});await rm(output,{force:true});});
  const check=async(after)=>{await rm(output,{force:true});await writeFile(event,JSON.stringify({before,after}));return spawnSync(process.execPath,[fileURLToPath(new URL("./ci-scope.mjs",import.meta.url))],{cwd:root,encoding:"utf8",env:{...process.env,GITHUB_EVENT_NAME:"push",GITHUB_EVENT_PATH:event,GITHUB_OUTPUT:output}});};
  await put(withdrawalListPath,JSON.stringify(["held-2222"]));const listOnly=commit();
  let result=await check(listOnly);assert.notEqual(result.status,0);assert.match(result.stderr,/Withdrawal-only changes/);
  git(["reset","--hard",before]);
  await put(withdrawalListPath,JSON.stringify(["held-2222"]));
  await put(`research/${slug}/research-package.json`,JSON.stringify({company:{slug,ticker:"1234"},report:{version:"new"}}));
  await put(`research/${slug}/manifest.json`,"new");await put(`research/${slug}/verification-certificate.json`,"new signed candidate placeholder");
  await put(`public/research/reports/${slug}.html`,"new candidate");await put("db/seed/1234.sql","-- new seed");await put(`lib/research/generated/${slug}.json`,"{}");
  const restore=commit();result=await check(restore);assert.equal(result.status,0,result.stderr);assert.equal(await readFile(output,"utf8"),`publish=true
slug=${slug}
withdraw=false
`);
  await put(withdrawalListPath,"[]");result=await check(commit());assert.notEqual(result.status,0);assert.match(result.stderr,/exactly the selected/);
});

// Exact combined pilot, privacy and atomic restore tooling must not publish.
test("combined code-only stage cannot select a report or import D1",()=>{
 const files=["package.json","scripts/ci-scope.mjs","scripts/historical-broker-eps.test.mjs","scripts/public-evidence-guard.mjs","scripts/report-components.mjs","scripts/report-qc.mjs","scripts/report-renderer.mjs","scripts/report-renderer.test.mjs","scripts/research-certificate.mjs","scripts/research-certificate.test.mjs","scripts/research-publish.test.mjs","scripts/research-release.mjs","scripts/semantic-quality.mjs","scripts/semantic-quality.test.mjs","verification/canonical_prior.py","verification/cli.py","verification/codex_primary.py","verification/codex_review.py","verification/gemini_review.py","verification/hashing.py","verification/model_route.py","verification/test_model_route.py"];
 assert.deepEqual(classifyPush(files),{kind:"staging",slug:""});
 assert.throws(()=>classifyPush([...files,"lib/research/generated/test.json"]),/No explicit changed research slug/);
 assert.throws(()=>classifyPush([...files,"public/research/reports/test.html"]),/No explicit changed research slug/);
});
