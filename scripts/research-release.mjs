import { createHash, randomUUID } from "node:crypto";
import { spawnSync } from "node:child_process";
import { lstat, mkdir, readFile, realpath, rename, writeFile } from "node:fs/promises";
import { setTimeout as pause } from "node:timers/promises";
import { parseArgs } from "node:util";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { assertSafeSlug, sha256 as canonicalHash } from "./research-lib.mjs";
import { assertReleaseQc } from "./research-publish-lib.mjs";
import { assertSingleRestoreTransition, withdrawalListPath } from "./ci-scope.mjs";
import { runReportQc } from "./report-qc.mjs";
import { defaultValidatorRunner, runCertificateCli, parseCertificateArgs, runSignCommand, resolvePythonCommand, buildValidatorEnv } from "./research-certificate.mjs";

const repo = "sarsadsl/research_report";
const production = "https://research-report.sarsadsl.workers.dev";
const sha256 = bytes => createHash("sha256").update(bytes).digest("hex");

function command(bin, args, { allowBlocked = false, quiet = false, timeout = 45 * 60_000 } = {}) {
  const result = spawnSync(bin, args, {
    encoding: "utf8", shell: false, windowsHide: true, timeout,
    maxBuffer: 16 * 1024 * 1024,
    env: { ...process.env, PYTHONUTF8: "1", GH_PROMPT_DISABLED: "1", GIT_TERMINAL_PROMPT: "0" },
  });
  if (result.error || (result.status !== 0 && !(allowBlocked && result.stdout?.trim()))) {
    throw new Error(`${bin} ${args[0]} failed (exit ${result.status ?? "unknown"}). ${result.stderr?.trim() ?? ""}`);
  }
  if (!quiet && result.stderr) process.stderr.write(result.stderr);
  return result.stdout.trim();
}

const node = (script, args, options) => command(process.execPath, [`scripts/${script}.mjs`, ...args], options);
const git = (...args) => command("git", args);
const gh = (...args) => command("gh", [...args, "-R", repo]);
const readJson = async file => JSON.parse(await readFile(file, "utf8"));
// Micron and Kinsus issuer evidence can take longer than the short default
// subprocess limit. The signing and validation code stays byte-identical;
// only the outer caller's bounded wait changes. No cached validator result.
export function boundedKinsusFinalReviewReplay({ root, slug, review, evidenceDir, env = process.env }, processRunner = spawnSync) {
  assertSafeSlug(slug);
  if (slug !== "kinsus-3189") throw new Error("Kinsus bounded replay scope invalid");
  const { command, prefixArgs } = resolvePythonCommand(env);
  const args = [...prefixArgs, "-m", "verification.codex_primary", slug, "--root", root, "--revalidate-review", review];
  if (evidenceDir) args.push("--evidence-dir", evidenceDir);
  const proc = processRunner(command, args, { cwd: root, env: { ...buildValidatorEnv(env), PYTHONIOENCODING: "utf-8" },
    encoding: "utf8", shell: false, windowsHide: true, timeout: 600_000, maxBuffer: 1024 * 1024 });
  if (proc.error || proc.status !== 0) throw new Error("Private full exact review replay failed before signing");
  let result;
  try { result = JSON.parse(String(proc.stdout ?? "")); }
  catch { throw new Error("Private full exact review replay output invalid"); }
  if (result?.ok !== true || !/^[a-f0-9]{64}$/.test(result.reviewRecordHash ?? "") ||
      !Number.isInteger(result.completedBatches) || result.completedBatches < 1 || result.newTransportCalls !== 0)
    throw new Error("Private full exact review replay output invalid");
  return result;
}

export async function runReleaseCertificate(slug, args, {
  normalRunner = node, certificateCli = runCertificateCli,
  validatorRunner = defaultValidatorRunner, env = process.env,
  signCommand = runSignCommand, finalReviewReplay = boundedKinsusFinalReviewReplay,
} = {}) {
  if (slug !== "mu" && slug !== "kinsus-3189") return JSON.parse(normalRunner("research-certificate", args));
  let stdout = "", stderr = "";
  const options = {
    env: { ...env, PYTHONUTF8: "1", GH_PROMPT_DISABLED: "1", GIT_TERMINAL_PROMPT: "0" },
    stdout: { write: chunk => { stdout += String(chunk); } },
    stderr: { write: chunk => { stderr += String(chunk); } },
    validatorRunner: options => validatorRunner({ ...options, timeoutMs: 10 * 60_000 }),
  };
  let code;
  if (slug === "kinsus-3189" && args[0] === "sign") {
    // Existing parser and signing gate still enforce all package/HTML, raw
    // review hash, exact planned batch count and zero-inference bindings.
    const parsed = parseCertificateArgs(args);
    if (parsed.command !== "sign" || parsed.slug !== slug) throw new Error("Kinsus bounded signing scope invalid");
    await signCommand({ ...parsed, validatorRunner: options.validatorRunner, finalReviewReplay, env: options.env, stdout: options.stdout });
    code = 0;
  } else {
    code = await certificateCli(args, options);
  }
  if (code !== 0) throw new Error(`research-certificate failed (exit ${code}): ${stderr.trim()}`);
  return JSON.parse(stdout);
}


async function applyRepair(dir, auditDir, round, slug) {
  const plan = await readJson(`.research-verification/${slug}/repairs/${round}.json`).catch(error => {
    if (error.code === "ENOENT") return null;
    throw error;
  });
  if (!plan) return null;
  const target = `${dir}/research-package.json`;
  const previous = await readFile(target);
  if (!(await lstat(target)).isFile() || plan.expectedSha256 !== sha256(previous) ||
      plan.package?.company?.slug !== slug || typeof plan.reason !== "string" || !plan.reason.trim()) {
    throw new Error(`Repair ${round} is stale or invalid`);
  }
  const next = Buffer.from(JSON.stringify(plan.package, null, 2) + "\n");
  if (next.equals(previous)) throw new Error(`Repair ${round} did not change the package`);
  await writeFile(`${auditDir}/before-repair-${round}.json`, previous);
  const temporary = `${auditDir}/repair-${round}.tmp`;
  await writeFile(temporary, next);
  await rename(temporary, target);
  return { round, reason: plan.reason, previousSha256: plan.expectedSha256, nextSha256: sha256(next) };
}

async function waitForWorkflow(workflow, sha, event) {
  const until = Date.now() + 20 * 60_000;
  while (Date.now() < until) {
    const runs = JSON.parse(gh("run", "list", "--workflow", workflow, "--commit", sha, "--event", event,
      "--limit", "1", "--json", "databaseId,status,conclusion,url"));
    const run = runs[0];
    if (run?.status === "completed") {
      if (run.conclusion !== "success") throw new Error(`GitHub workflow ${run.conclusion}: ${run.url}`);
      return run.url;
    }
    await pause(10_000);
  }
  throw new Error(`Timed out waiting for ${workflow} for ${sha}`);
}

export async function checkProduction(slug, expectedHash, {
  fetchImpl = fetch, now = Date.now, sleep = pause, timeoutSignal = milliseconds => AbortSignal.timeout(milliseconds), restore = null,
} = {}) {
  assertSafeSlug(slug);
  if (!/^[a-f0-9]{64}$/.test(expectedHash)) throw new Error("Invalid production report SHA-256");
  const reportUrl = `${production}/research/reports/${slug}`;
  const indexUrl = `${production}/research`;
  const deadline = now() + 120_000;
  do {
    try {
      // The archive index may take longer than the static report to render.
      // Preserve the total readback deadline and exact hash/listing checks.
      const remaining = deadline - now();
      if (remaining <= 0) break;
      const get = url => fetchImpl(url, { signal: timeoutSignal(Math.min(45_000, remaining)), cache: "no-store" });
      const [report, index] = await Promise.all([get(reportUrl), get(indexUrl)]);
      if (report.ok && index.ok) {
        const [bytes, html] = await Promise.all([report.arrayBuffer(), index.text()]);
        if (now() <= deadline && sha256(Buffer.from(bytes)) === expectedHash && html.includes(`href="/research/${slug}"`)) {
          if(!restore) return { reportUrl, indexUrl, reportHash: expectedHash };
          const transition=assertSingleRestoreTransition(slug,restore.before,restore.after);
          // Verify the restored dynamic page, exact index entry, and all other
          // held dynamic/static routes before marking the restoration complete.
          const listingCount=html.split(`href="/research/${slug}"`).length-1;
          if(listingCount===1 && transition.after.every(other=>!html.includes(`href="/research/${other}"`))){
            const [dynamic,staticReport,...held]=await Promise.all([
              get(`${production}/research/${slug}`), get(`${reportUrl}.html`),
              ...transition.after.flatMap(other=>[get(`${production}/research/${other}`),get(`${production}/research/reports/${other}.html`)])
            ]);
            if(dynamic.ok&&staticReport.ok&&sha256(Buffer.from(await staticReport.arrayBuffer()))===expectedHash &&
              held.every(response=>[404,410].includes(response.status))&&now()<=deadline)
              return {reportUrl,indexUrl,reportHash:expectedHash,restored:true,otherHoldsVerified:transition.after.length};
          }
        }
      }
    } catch (error) {
      if (!(error instanceof TypeError || error instanceof DOMException)) throw error;
    }
    const remaining = deadline - now();
    if (remaining <= 0) break;
    await sleep(Math.min(5_000, remaining));
  } while (now() < deadline);
  throw new Error(`Production report hash or archive listing could not be verified: ${reportUrl}`);
}

async function publishThroughGitHub({ slug, files, record, save }) {
  const branch = git("branch", "--show-current");
  if (!branch || branch === "main") throw new Error("Use a dedicated release branch");
  const remote = git("remote", "get-url", "origin");
  if (!/^(?:https:\/\/github\.com\/|git@github\.com:)sarsadsl\/research_report(?:\.git)?$/.test(remote)) {
    throw new Error("Origin must be sarsadsl/research_report");
  }
  git("fetch", "origin", "main");
  if (git("merge-base", "origin/main", "HEAD") !== git("rev-parse", "origin/main")) {
    throw new Error("Sync the release branch with origin/main before publishing");
  }
  const assertOnlyReleaseFiles = changed => {
    const outside = changed.split("\0").filter(file => file && !files.includes(file));
    if (outside.length) throw new Error(`Unrelated paths in release branch or index: ${outside.join(", ")}`);
  };
  if(record.restore){
    const verified=assertSingleRestoreTransition(slug,JSON.parse(git("show","origin/main:"+withdrawalListPath)),await readJson(withdrawalListPath));
    if (canonicalHash(verified)!==canonicalHash(record.restore)) throw new Error("Restore list changed since reviewed candidate");
  }
  const branchFiles = git("diff", "--name-only", "-z", "origin/main...HEAD");
  assertOnlyReleaseFiles(branchFiles);
  assertOnlyReleaseFiles(git("diff", "--cached", "--name-only", "-z"));
  git("add", "--", ...files);
  if (git("diff", "--cached", "--name-only", "-z")) git("commit", "--only", "-m", `research: publish ${slug}`, "--", ...files);
  record.commit = git("rev-parse", "HEAD");
  if (record.commit === git("rev-parse", "origin/main")) throw new Error("No new release commit");
  await save();
  git("push", "-u", "origin", `HEAD:refs/heads/${branch}`);
  const prior = JSON.parse(gh("pr", "list", "--head", branch, "--base", "main", "--state", "open", "--json", "number,url"));
  record.pullRequest = prior[0]?.url ?? gh("pr", "create", "--base", "main", "--head", branch,
    "--title", `Publish ${slug} Full Report`, "--body", `Signed Full Report for ${slug}. The production workflow verifies the certificate and QC before importing into D1.`);
  await save();
  record.ci = await waitForWorkflow("research-quality-pr.yml", record.commit, "pull_request");
  record.linuxLayout = await waitForWorkflow("research-linux-layout.yml", record.commit, "pull_request");
  gh("pr", "merge", record.pullRequest, "--merge", "--match-head-commit", record.commit);
  record.mergeCommit = JSON.parse(gh("pr", "view", record.pullRequest, "--json", "mergeCommit")).mergeCommit?.oid;
  if (!record.mergeCommit) throw new Error("GitHub did not confirm the merge commit");
  await save();
  record.deployment = await waitForWorkflow("deploy-cloudflare.yml", record.mergeCommit, "push");
  record.production = await checkProduction(slug, record.qc.reportHash, {restore:record.restore??null});
}

export async function loadVerifiedRelease(root, slug, runId) {
  assertSafeSlug(slug);
  if (typeof runId !== "string" || !/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(runId))
    throw new Error("Expected a local verified release ID");
  const resolved = await realpath(root);
  const base = path.join(resolved, ".research-verification", slug, "releases", runId);
  const file = path.join(base, "release.json");
  if (await realpath(file) !== file || !(await lstat(file)).isFile())
    throw new Error("Verified release receipt must be a regular file in this worktree");
  const previous = await readJson(file);
  const review = previous?.review;
  if (previous?.slug !== slug || previous.status !== "VERIFIED" || !review ||
      review.reviewProvider !== "codex-primary" || review.modelInvoked !== true ||
      !review.hashes?.packageHash || review.findingSummary?.severityCounts?.P0 !== 0 ||
      review.findingSummary?.severityCounts?.P1 !== 0 || review.ok !== true ||
      review.deterministicStatus !== "PASS" || !["PASS", "PASS_WITH_P2"].includes(review.status) ||
      !Number.isInteger(review.findingSummary.totalBatches) || review.findingSummary.totalBatches < 1 ||
      typeof review.recordPath !== "string" || !review.recordPath.trim())
    throw new Error("Receipt is not a completed independent verification of this report");
  const raw = path.resolve(resolved, review.recordPath);
  const rel = path.relative(base, raw);
  if (!rel || rel === ".." || rel.startsWith(".." + path.sep) || path.isAbsolute(rel) ||
      await realpath(raw) !== raw || !(await lstat(raw)).isFile())
    throw new Error("Review record must be the original artifact under the verified release");
  const detailed = await readJson(raw);
  if (detailed.slug !== slug || detailed.reviewProvider !== review.reviewProvider ||
      detailed.model !== review.model || detailed.status !== review.status ||
      detailed.reviewedReportHash !== review.reviewedReportHash ||
      canonicalHash(detailed.hashes) !== canonicalHash(review.hashes) ||
      !Array.isArray(detailed.batches) || detailed.batches.length !== review.findingSummary.totalBatches ||
      detailed.batches.some((b,i)=>b.wrapperStatus!=="CODEX_SUCCESS" || b.batchIndex!==i+1))
    throw new Error("Verified release is missing exact original batch evidence");
  assertReleaseQc(previous.qc, {reportHash: review.reviewedReportHash, expectedPages: previous.qc?.expectedPages});
  return previous;
}

async function main() {
  const { positionals, values } = parseArgs({ allowPositionals: true, options: {
    publish: { type: "boolean" }, "restore-withdrawn": {type:"boolean"}, "from-verified-run": { type: "string" }, "evidence-dir": { type: "string" }, "codex-model": { type: "string" }, "max-review-calls": { type: "string" },
  } });
  const [slug] = positionals;
  const maxCalls = values["max-review-calls"];
  if (maxCalls !== undefined && (!/^(?:0|[1-9][0-9]?)$/.test(maxCalls) || Number(maxCalls) > 20 || values.publish))
    throw new Error("--max-review-calls requires a dry-run and 0..20 new transport calls (0 is exact replay only)");
  if (values["from-verified-run"] && (!values.publish || values["codex-model"]))
    throw new Error("--from-verified-run requires --publish and uses the recorded model");
  if (positionals.length !== 1) throw new Error("Usage: npm run research:release -- <slug> [--evidence-dir DIR] [--codex-model MODEL] [--restore-withdrawn] [--publish [--from-verified-run UUID]]");
  assertSafeSlug(slug);
  let restore=null;
  if(values["restore-withdrawn"]){
    if(values.publish&&!values["from-verified-run"]) throw new Error("Restoration requires a completed verified dry-run before signing");
    const branch=git("branch","--show-current");
    if(!branch||branch==="main") throw new Error("Restoration requires an isolated release branch");
    git("fetch","origin","main");
    if(git("merge-base","origin/main","HEAD")!==git("rev-parse","origin/main")) throw new Error("Restore candidate must be based on current approved main");
    restore=assertSingleRestoreTransition(slug,JSON.parse(git("show","origin/main:"+withdrawalListPath)),await readJson(withdrawalListPath));
  }
  const dir = `research/${slug}`;
  const releases = `.research-verification/${slug}/releases`;
  const auditDir = `${releases}/${randomUUID()}`;
  await mkdir(auditDir, { recursive: true });
  const record = { slug, status: "BLOCKED", reviews: [], repairs: [], ...(restore?{restore}:{}) };
  const save = () => writeFile(`${auditDir}/release.json`, JSON.stringify(record, null, 2) + "\n");
  const validationArgs = values["evidence-dir"] ? ["--evidence-dir", values["evidence-dir"]] : [];
  const modelArgs = values["codex-model"] ? ["--model", values["codex-model"]] : [];
  const budgetArgs = maxCalls !== undefined ? ["--max-new-calls", maxCalls] : [];
  try {
    let generated;
    if (values["from-verified-run"]) {
      const earlier = await loadVerifiedRelease(process.cwd(), slug, values["from-verified-run"]);
      if(canonicalHash(earlier.restore??null)!==canonicalHash(restore)) throw new Error("Verified receipt does not match the exact restoration transition");
      record.review = earlier.review;
      record.reviewReusedFrom = values["from-verified-run"];
      generated = JSON.parse(node("research-generate", [slug, "--check"]));
    } else for (let round = 0; round <= 2; round++) {
      const attemptDir = `${auditDir}/attempt-${round}`;
      await mkdir(attemptDir);
      // Regenerate after each repair so the public guard and independent reviewer
      // see the exact same HTML and package later used for QC and signing.
      generated = JSON.parse(node("research-generate", [slug]));
      node("materialize-reports", [slug]);
      record.review = JSON.parse(command("python", ["-m", "verification.codex_primary", slug,
        "--output", `${attemptDir}/codex-primary-review.json`, ...validationArgs, ...modelArgs, ...budgetArgs], { allowBlocked: true, timeout: maxCalls !== undefined ? Math.max(15,Number(maxCalls)*5+5)*60_000 : 180*60_000 }));
      record.reviews.push(record.review);
      await save();
      // A bounded review may stop with incomplete coverage. Never repair based
      // on partial findings or discard exact receipts by changing the package.
      if (["CODEX_REVIEW_BUDGET_STOP", "CODEX_QUOTA_EXHAUSTED"].includes(record.review.reviewFailureCode)) {
        record.status = "REVIEW_PAUSED";
        record.reason = record.review.reviewFailureCode;
        return;
      }
      const severities = record.review.findingSummary?.severityCounts ?? {};
      if (maxCalls !== undefined) break; // explicit budget applies to the entire invocation, including retries

      if (record.review.ok || severities.P0 > 0 || round === 2) break;
      if (!(severities.P1 > 0 || severities.P2 > 0 || record.review.deterministicStatus !== "PASS")) break;
      const repair = await applyRepair(dir, auditDir, round + 1, slug);
      if (!repair) break;
      record.repairs.push(repair);
      await save();
    }
    const qc = await runReportQc({ slug });
    const report = `public/research/reports/${slug}.html`;
    assertReleaseQc(qc, { reportHash: sha256(await readFile(report)), expectedPages: qc.expectedPages });
    record.qc = qc;
    const severity = record.review.findingSummary?.severityCounts ?? {};
    if (record.review.ok !== true || record.review.reviewProvider !== "codex-primary" ||
        record.review.deterministicStatus !== "PASS" || record.review.modelInvoked !== true ||
        severity.P0 !== 0 || severity.P1 !== 0 ||
        !["PASS", "PASS_WITH_P2"].includes(record.review.status)) {
      const checks = record.review.deterministicIssues?.map(check => check.id).join(", ");
      const reason = record.review.blockedReasons?.join("; ") || "missing passing review";
      throw new Error(`Review blocked: ${reason}${checks ? ` [${checks}]` : ""}`);
    }
    if (record.review.reviewedReportHash !== qc.reportHash ||
        record.review.hashes?.packageHash !== canonicalHash(await readJson(`${dir}/research-package.json`))) {
      throw new Error("The reviewed package or HTML differs from the QC candidate");
    }
    if (!values.publish) {
      record.status = "VERIFIED";
      return;
    }
    const { report: intended } = await readJson(`${dir}/research-package.json`);
    if (intended.status !== "published" || intended.visibility === "unlisted" || !intended.publishedAt) {
      throw new Error("Set the intended published status and publication date before requesting release");
    }
    const key = process.env.RESEARCH_VERIFICATION_PRIVATE_KEY_PATH;
    if (!key || !process.env.RESEARCH_VERIFICATION_PUBLIC_KEY) throw new Error("Trusted release key configuration is missing");
    const signed = await runReleaseCertificate(slug, [
      "sign", "--root", ".", "--slug", slug, "--review", record.review.recordPath,
      "--private-key", key, ...validationArgs,
    ]);
    const verified = await runReleaseCertificate(slug, ["verify", "--root", ".", "--slug", slug]);
    if (verified.ok !== true || verified.reportHash !== qc.reportHash) throw new Error("Certificate and QC hashes differ");
    record.certificate = verified;
    const files = [`${dir}/manifest.json`, `${dir}/research-package.json`, `${dir}/report-profiles.json`,
      `${dir}/verification-certificate.json`, report, ...generated.targets.map(file => file.replaceAll("\\", "/"))];
    if(restore) files.push(withdrawalListPath);
    if (signed.ok !== true) throw new Error("Signing did not confirm success");
    await save();
    await publishThroughGitHub({ slug, files, record, save });
    record.status = "DEPLOYED";
  } catch (error) {
    if (error.qc) record.qc = error.qc;
    record.reason = error.message;
    throw error;
  } finally {
    await save();
    console.log(`RESULT: ${record.status}\nRelease evidence: ${auditDir}/release.json`);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main().catch(error => { console.error(error.message); process.exitCode = 1; });
}
