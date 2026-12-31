import assert from "node:assert/strict";
import { createPrivateKey, sign as cryptoSign } from "node:crypto";
import { mkdir, mkdtemp, readFile, rm, symlink, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import test from "node:test";
import { canonicalJson, sha256 } from "./research-lib.mjs";
import { runReleaseCertificate, boundedKinsusFinalReviewReplay } from "./research-release.mjs";
import {
  CERTIFICATE_FILENAME,
  PUBLIC_KEY_ENV_VAR,
  PYTHON_ENV_VAR,
  buildValidatorEnv,
  defaultValidatorRunner,
  parseCertificateArgs,
  resolvePythonCommand,
  runCertificateCli,
  runKeygenCommand,
  runSignCommand,
  runVerifyCommand,
  sha256Bytes,
} from "./research-certificate.mjs";

const SLUG = "acme-2300";

function makeHex(seed) {
  return sha256(String(seed));
}

function captureIo() {
  let out = "";
  let err = "";
  return {
    stdout: { write: (chunk) => { out += String(chunk); } },
    stderr: { write: (chunk) => { err += String(chunk); } },
    getStdout: () => out,
    getStderr: () => err,
  };
}

async function createTempFixture(t) {
  const baseDir = await mkdtemp(path.join(tmpdir(), "research-cert-test-"));
  t.after(() => rm(baseDir, { recursive: true, force: true }));

  const repoRoot = path.join(baseDir, "repo");
  const keysDir = path.join(baseDir, "keys");
  const outsideDir = path.join(baseDir, "outside");
  await mkdir(path.join(repoRoot, "research", SLUG), { recursive: true });
  await mkdir(path.join(repoRoot, "public", "research", "reports"), { recursive: true });
  await mkdir(path.join(repoRoot, ".research-verification", SLUG), { recursive: true });
  await mkdir(keysDir, { recursive: true });
  await mkdir(outsideDir, { recursive: true });

  const manifest = {
    schemaVersion: "1.0.0",
    slug: SLUG,
    ticker: "2300",
    market: "TWSE",
    reportVersion: "v1.0",
  };
  const pkg = {
    schemaVersion: "1.0.0",
    packageVersion: "1.0.0",
    asOfDate: "2026-11-14",
    company: { slug: SLUG, ticker: "2300", market: "TWSE", name: "Acme Corp" },
    report: { slug: SLUG, version: "v1.0", status: "published" },
    sources: [
      { id: "src-mops-1", evidenceClass: "official", provider: "MOPS", title: "Q3 Financial Report", url:"https://mopsov.twse.com.tw/example" },
    ],
  };
  const profilesDoc = {
    schemaVersion: "1.0.0",
    profiles: {
      "full-research": {
        kind: "generated",
        output: `public/research/reports/${SLUG}.html`,
        layout: "research-standard-v2",
        expectedPages: 14,
      },
    },
  };
  const reportHtml = "<!doctype html><html><body><section class='page'>Acme Report</section></body></html>\n";

  const manifestPath = path.join(repoRoot, "research", SLUG, "manifest.json");
  const pkgPath = path.join(repoRoot, "research", SLUG, "research-package.json");
  const profilesPath = path.join(repoRoot, "research", SLUG, "report-profiles.json");
  const reportPath = path.join(repoRoot, "public", "research", "reports", `${SLUG}.html`);

  await writeFile(manifestPath, JSON.stringify(manifest, null, 2) + "\n", "utf8");
  await writeFile(pkgPath, JSON.stringify(pkg, null, 2) + "\n", "utf8");
  await writeFile(profilesPath, JSON.stringify(profilesDoc, null, 2) + "\n", "utf8");
  await writeFile(reportPath, reportHtml, "utf8");

  const computeValidatorOutput = async (overrides = {}) => {
    const curManifest = JSON.parse(await readFile(manifestPath, "utf8"));
    const curPkg = JSON.parse(await readFile(pkgPath, "utf8"));
    const curProfilesBytes = await readFile(profilesPath);
    const hashes = {
      packageHash: sha256(curPkg),
      manifestHash: sha256(curManifest),
      profileHash: sha256Bytes(curProfilesBytes),
      evidenceHash: makeHex("evidence-v1"),
      recomputeHash: makeHex("recompute-v1"),
      policyHash: makeHex("policy-v1"),
      verifierCodeHash: makeHex("verifier-code-v1"),
      checksHash: makeHex("checks-v1"),
      ...(overrides.hashes ?? {}),
    };
    const status = overrides.status ?? "PASS";
    const counts = {
      total: 1,
      PASS: status === "PASS" ? 1 : 0,
      BLOCKED: status === "BLOCKED" ? 1 : 0,
      NOT_VERIFIED: status === "NOT_VERIFIED" ? 1 : 0,
    };
    return {
      exitCode: status === "PASS" ? 0 : status === "NOT_VERIFIED" ? 1 : 2,
      result: {
        schemaVersion: "1.0.0",
        slug: overrides.slug ?? SLUG,
        status,
        ok: status === "PASS",
        counts,
        blockedIds: status === "BLOCKED" ? ["synthetic.blocked"] : [],
        checks: status === "PASS" ? [] : [
          { id: "synthetic.status", category: status === "BLOCKED" ? "schema" : "source_evidence", status },
        ],
        policyVersion: overrides.policyVersion ?? "1.1.0",
        packageVersion: overrides.packageVersion ?? curPkg.packageVersion,
        reportVersion: overrides.reportVersion ?? curPkg.report.version,
        asOfDate: overrides.asOfDate ?? curPkg.asOfDate,
        ...hashes,
        hashes,
      },
    };
  };

  let validatorState = await computeValidatorOutput();
  const validatorRunner = async () => structuredClone(validatorState);

  const buildReviewRecord = (overrides = {}) => {
    const h = validatorState.result.hashes;
    return {
      schemaVersion: "1.0.0",
      policyVersion: "1.1.0",
      slug: SLUG,
      status: "PASS",
      ok: true,
      deterministicStatus: "PASS",
      model: "gpt-6-luna",
      reviewProvider:"codex-primary",
      assuranceLevel:"internal-primary-review",
      fallbackReason:"",
      reviewerVersion:"codex-cli 1.0.0-test",
      reviewedReportHash:sha256Bytes(Buffer.from(reportHtml,"utf8")),
      reviewExecution:{plannedBatches:1},
      agyVersion:"",
      modelInvoked: true,
      startedAtUtc: "2026-11-14T10:00:00Z",
      completedAtUtc: "2026-11-14T10:01:00Z",
      ...h,
      hashes: { ...h },
      promptSha256: makeHex("prompt-1"),
      responseSha256: makeHex("response-1"),
      findingSummary: {
        totalBatches: 1,
        totalFindings: 0,
        severityCounts: { P0: 0, P1: 0, P2: 0, P3: 0 },
        p3Count: 0,
      },
      blockedReasons: [],
      restrictedSourceIds: [],
      unavailableSourceIds: [],
      sourceEvidenceSummary: [
        { sourceId: "src-mops-1", available: true, hasExcerpt: true },
      ],
      findings: [],
      p3Notes: [{ note: "minor wording suggestion" }],
      batches: [
        {
          batchId: "batch-1",
          prompt: "SENSITIVE_PROMPT_TEXT_DO_NOT_LEAK",
          rawStdout: "SENSITIVE_RAW_STDOUT_DO_NOT_LEAK",
          excerpt: "SENSITIVE_EXCERPT_DO_NOT_LEAK",
        },
      ],
      ...overrides,
    };
  };

  const reviewPath = path.join(repoRoot, ".research-verification", SLUG, "gemini-review.json");
  await writeFile(reviewPath, JSON.stringify(buildReviewRecord(), null, 2) + "\n", "utf8");

  const privateKeyPath = path.join(keysDir, "ed25519-private.pem");
  const publicKeyPath = path.join(keysDir, "ed25519-public.pem");
  const keygenIo = captureIo();
  const { publicKeyPem, keyId } = await runKeygenCommand({
    privateKeyPath,
    stdout: keygenIo.stdout,
  });
  await writeFile(publicKeyPath, publicKeyPem, "utf8");

  return {
    baseDir,
    repoRoot,
    keysDir,
    outsideDir,
    manifestPath,
    pkgPath,
    profilesPath,
    reportPath,
    reviewPath,
    privateKeyPath,
    publicKeyPath,
    publicKeyPem,
    keyId,
    validatorRunner,
    setValidatorState: (next) => { validatorState = next; },
    computeValidatorOutput,
    buildReviewRecord,
  };
}

// Explicit temp-key test fixture only. The actual production CLI cannot inject
// a synthetic replay callback. All new signing policy still runs.
async function signSyntheticFixture(options){
  const raw=await readFile(options.review);
  const record=JSON.parse(raw);
  const proof={ok:true,reviewRecordHash:sha256Bytes(raw),completedBatches:record.reviewExecution?.plannedBatches,newTransportCalls:0};
  return runSignCommand({...options,finalReviewReplay:()=>proof});
}

test("resolvePythonCommand uses RESEARCH_VERIFICATION_PYTHON or platform default", () => {
  assert.deepEqual(
    resolvePythonCommand({ [PYTHON_ENV_VAR]: "/opt/custom/python" }, "win32"),
    { command: "/opt/custom/python", prefixArgs: [] },
  );
  assert.deepEqual(
    resolvePythonCommand({}, "win32"),
    { command: "py", prefixArgs: ["-3"] },
  );
  assert.deepEqual(
    resolvePythonCommand({}, "linux"),
    { command: "python3", prefixArgs: [] },
  );
});

test("validator subprocess receives only its environment allowlist", () => {
  const env = buildValidatorEnv({
    PATH: "trusted-path",
    PYTHONPATH: "untrusted-module-path",
    RESEARCH_VERIFICATION_PYTHON: "python3",
    GITHUB_TOKEN: "never-forward",
    CLOUDFLARE_API_TOKEN: "never-forward",
    AWS_SECRET_ACCESS_KEY: "never-forward",
    RESEARCH_VERIFICATION_PUBLIC_KEY: "not-needed-by-validator",
  });
  assert.deepEqual(env, {
    PATH: "trusted-path",
    RESEARCH_VERIFICATION_PYTHON: "python3",
  });
});

test("validator subprocess writes UTF-8 JSON, regardless of parent encoding", async (t) => {
  const root = await mkdtemp(path.join(tmpdir(), "research-validator-utf8-"));
  t.after(() => rm(root, { recursive: true, force: true }));
  const mod = path.join(root, "verification");
  await mkdir(mod);
  await writeFile(path.join(mod, "__init__.py"), "");
  await writeFile(path.join(mod, "__main__.py"),
    'import json, os\nassert not os.getenv("GITHUB_TOKEN")\nprint(json.dumps({"inequality": chr(0x2264)}, ensure_ascii=False))\n');
  const result = defaultValidatorRunner({
    root, slug: SLUG, env: { ...process.env, PYTHONIOENCODING: "ascii", GITHUB_TOKEN: "do-not-forward" },
  });
  assert.deepEqual(result.result, { inequality: "\u2264" });
  assert.equal(result.exitCode, 0);
});

test("keygen creates Ed25519 keypair, prints only public PEM, and refuses overwrite", async (t) => {
  const fx = await createTempFixture(t);
  const newPrivPath = path.join(fx.keysDir, "second-private.pem");
  const io = captureIo();
  const res = await runKeygenCommand({ privateKeyPath: newPrivPath, stdout: io.stdout });

  assert.match(io.getStdout(), /^-----BEGIN PUBLIC KEY-----/);
  assert.equal(io.getStdout().includes("PRIVATE KEY"), false);
  assert.equal(res.publicKeyPem, io.getStdout());

  const savedPriv = await readFile(newPrivPath, "utf8");
  assert.match(savedPriv, /^-----BEGIN PRIVATE KEY-----/);

  await assert.rejects(
    runKeygenCommand({ privateKeyPath: newPrivPath, stdout: io.stdout }),
    /overwrite/i,
  );

  await assert.rejects(
    runKeygenCommand({ privateKeyPath: path.join(process.cwd(), ".research-verification-test-private.pem"), stdout: io.stdout }),
    /inside the current project/i,
  );
});

test("CLI rejects inline PEM material in arguments", () => {
  assert.throws(
    () => parseCertificateArgs(["keygen", "--private-key", "-----BEGIN PRIVATE KEY-----\nAAA"]),
    /raw key material/i,
  );
  assert.throws(
    () => parseCertificateArgs(["verify", "--root", ".", "--slug", SLUG, "--public-key", "-----BEGIN PUBLIC KEY-----"]),
    /raw key material/i,
  );
});

test("sign and verify happy path with PASS and no raw sensitive review fields in certificate", async (t) => {
  const fx = await createTempFixture(t);
  const signIo = captureIo();
  const signCode = await runCertificateCli(
    [
      "sign",
      "--root",
      fx.repoRoot,
      "--slug",
      SLUG,
      "--review",
      ".research-verification/acme-2300/gemini-review.json",
      "--private-key",
      fx.privateKeyPath,
    ],
    { stdout: signIo.stdout, stderr: signIo.stderr, validatorRunner: fx.validatorRunner },
  );
  assert.notEqual(signCode, 0, "CLI must refuse synthetic review without genuine private replay");
  await signSyntheticFixture({root:fx.repoRoot,slug:SLUG,review:fx.reviewPath,privateKey:fx.privateKeyPath,validatorRunner:fx.validatorRunner,stdout:captureIo().stdout});

  const certPath = path.join(fx.repoRoot, "research", SLUG, CERTIFICATE_FILENAME);
  const certRaw = await readFile(certPath, "utf8");
  const certDoc = JSON.parse(certRaw);

  assert.equal(certDoc.schemaVersion, "1.0.0");
  assert.equal(certDoc.algorithm, "Ed25519");
  assert.equal(certDoc.payload.slug, SLUG);
  assert.equal(certDoc.payload.policyVersion, "1.1.0");
  assert.equal(certDoc.payload.status, "PASS");
  assert.equal(certDoc.payload.model, "gpt-6-luna");
  assert.equal(certDoc.payload.modelInvoked, true);
  assert.equal(certDoc.payload.reviewRecordHash, sha256Bytes(await readFile(fx.reviewPath)));

  // Ensure no raw sensitive fields or text leaked into certificate
  for (const forbidden of [
    "SENSITIVE_PROMPT_TEXT_DO_NOT_LEAK",
    "SENSITIVE_RAW_STDOUT_DO_NOT_LEAK",
    "SENSITIVE_EXCERPT_DO_NOT_LEAK",
    "batches",
    "findings",
    "p3Notes",
    "sourceEvidence",
    "sourceEvidenceSummary",
    "rawStdout",
    "excerpt",
  ]) {
    assert.equal(certRaw.includes(forbidden), false, `Certificate must not contain ${forbidden}`);
  }

  // Verify via --public-key file
  const verifyIo = captureIo();
  const verifyCode = await runCertificateCli(
    ["verify", "--root", fx.repoRoot, "--slug", SLUG, "--public-key", fx.publicKeyPath],
    { stdout: verifyIo.stdout, stderr: verifyIo.stderr, validatorRunner: fx.validatorRunner },
  );
  assert.equal(verifyCode, 0, verifyIo.getStderr());

  // Verify via RESEARCH_VERIFICATION_PUBLIC_KEY env var
  const envIo = captureIo();
  const envVerifyCode = await runCertificateCli(
    ["verify", "--root", fx.repoRoot, "--slug", SLUG],
    {
      stdout: envIo.stdout,
      stderr: envIo.stderr,
      env: { [PUBLIC_KEY_ENV_VAR]: fx.publicKeyPem },
      validatorRunner: fx.validatorRunner,
    },
  );
  assert.equal(envVerifyCode, 0, envIo.getStderr());
});

test("PASS_WITH_P2 is permitted when P2 >= 1 and P0/P1 are 0", async (t) => {
  const fx = await createTempFixture(t);
  const p2Review = fx.buildReviewRecord({
    status: "PASS_WITH_P2",

    findingSummary: {
      totalBatches: 1,
      totalFindings: 1,
      severityCounts: { P0: 0, P1: 0, P2: 1, P3: 2 },
      p3Count: 2,
    },
    findings: [{ severity: "P2", disclosureVerified: true, message: "Minor disclosure note" }],
  });
  await writeFile(fx.reviewPath, JSON.stringify(p2Review, null, 2) + "\n", "utf8");

  const { certificate } = await signSyntheticFixture({
    root: fx.repoRoot,
    slug: SLUG,
    review: fx.reviewPath,
    privateKey: fx.privateKeyPath,
    validatorRunner: fx.validatorRunner,
    stdout: captureIo().stdout,
  });
  assert.equal(certificate.payload.status, "PASS_WITH_P2");
  assert.deepEqual(certificate.payload.findingCounts, { P0: 0, P1: 0, P2: 1, P3: 2 });

  const verifyRes = await runVerifyCommand({
    root: fx.repoRoot,
    slug: SLUG,
    publicKey: fx.publicKeyPath,
    validatorRunner: fx.validatorRunner,
    stdout: captureIo().stdout,
  });
  assert.equal(verifyRes.ok, true);
});

test("sign rejects invalid review status, modelInvoked=false, disallowed model, missing reviewer version, or hash mismatch", async (t) => {
  const fx = await createTempFixture(t);

  const badCases = [
    { name: "obsolete policy cannot be newly signed", patch: { policyVersion: "1.0.0" } },
    { name: "status BLOCKED", patch: { status: "BLOCKED", ok: false } },
    { name: "status NOT_VERIFIED", patch: { status: "NOT_VERIFIED", ok: false } },
    { name: "deterministicStatus BLOCKED", patch: { deterministicStatus: "BLOCKED" } },
    { name: "modelInvoked false", patch: { modelInvoked: false } },
    { name: "disallowed model", patch: { model: "gemini-2.5-pro", agyMetadata: { model: "gemini-2.5-pro", agyVersion: "1.0" } } },
    { name: "missing reviewerVersion", patch: { reviewerVersion:"" } },
    { name: "mismatched evidenceHash", patch: { evidenceHash: makeHex("wrong"), hashes: { ...(await fx.validatorRunner()).result.hashes, evidenceHash: makeHex("wrong") } } },
  ];

  for (const tc of badCases) {
    await t.test(tc.name, async () => {
      await writeFile(fx.reviewPath, JSON.stringify(fx.buildReviewRecord(tc.patch), null, 2), "utf8");
      await assert.rejects(
        runSignCommand({
          root: fx.repoRoot,
          slug: SLUG,
          review: fx.reviewPath,
          privateKey: fx.privateKeyPath,
          validatorRunner: fx.validatorRunner,
          stdout: captureIo().stdout,
        }),
      );
    });
  }

  await t.test("validator current status NOT_VERIFIED blocks signing", async () => {
    await writeFile(fx.reviewPath, JSON.stringify(fx.buildReviewRecord(), null, 2), "utf8");
    fx.setValidatorState(await fx.computeValidatorOutput({ status: "NOT_VERIFIED" }));
    await assert.rejects(
      runSignCommand({
        root: fx.repoRoot,
        slug: SLUG,
        review: fx.reviewPath,
        privateKey: fx.privateKeyPath,
        validatorRunner: fx.validatorRunner,
        stdout: captureIo().stdout,
      }),
      /must be PASS/i,
    );
    fx.setValidatorState(await fx.computeValidatorOutput());
  });

  await t.test("P2 without a verified disclosure location cannot be signed", async () => {
    const review = fx.buildReviewRecord({
      status: "PASS_WITH_P2",
      findingSummary: {
        totalBatches: 1,
        totalFindings: 1,
        severityCounts: { P0: 0, P1: 0, P2: 1, P3: 0 },
        p3Count: 0,
      },
      findings: [{ severity: "P2", disclosureVerified: false }],
    });
    await writeFile(fx.reviewPath, JSON.stringify(review, null, 2), "utf8");
    await assert.rejects(
      runSignCommand({
        root: fx.repoRoot,
        slug: SLUG,
        review: fx.reviewPath,
        privateKey: fx.privateKeyPath,
        validatorRunner: fx.validatorRunner,
        stdout: captureIo().stdout,
      }),
      /disclosure location/i,
    );
  });
});

test("verify rejects missing public key, tampered signature/payload, wrong slug, non-PASS validator, and stale hashes", async (t) => {
  const fx = await createTempFixture(t);
  await signSyntheticFixture({
    root: fx.repoRoot,
    slug: SLUG,
    review: fx.reviewPath,
    privateKey: fx.privateKeyPath,
    validatorRunner: fx.validatorRunner,
    stdout: captureIo().stdout,
  });
  const certPath = path.join(fx.repoRoot, "research", SLUG, CERTIFICATE_FILENAME);
  const originalCert = JSON.parse(await readFile(certPath, "utf8"));

  await t.test("missing public key fails closed", async () => {
    const code = await runCertificateCli(
      ["verify", "--root", fx.repoRoot, "--slug", SLUG],
      { env: {}, validatorRunner: fx.validatorRunner, stdout: captureIo().stdout, stderr: captureIo().stderr },
    );
    assert.notEqual(code, 0);
  });

  await t.test("tampered signature fails", async () => {
    const badSig = structuredClone(originalCert);
    const buf = Buffer.from(badSig.signature, "base64");
    buf[0] ^= 0xff;
    badSig.signature = buf.toString("base64");
    await writeFile(certPath, JSON.stringify(badSig, null, 2), "utf8");
    await assert.rejects(
      runVerifyCommand({
        root: fx.repoRoot,
        slug: SLUG,
        publicKey: fx.publicKeyPath,
        validatorRunner: fx.validatorRunner,
        stdout: captureIo().stdout,
      }),
      /signature/i,
    );
    await writeFile(certPath, JSON.stringify(originalCert, null, 2), "utf8");
  });

  await t.test("keyId cannot be relabeled to another trusted-key identity", async () => {
    const relabeled = structuredClone(originalCert);
    relabeled.keyId = "ed25519-0000000000000000";
    await writeFile(certPath, JSON.stringify(relabeled, null, 2), "utf8");
    await assert.rejects(
      runVerifyCommand({
        root: fx.repoRoot,
        slug: SLUG,
        publicKey: fx.publicKeyPath,
        validatorRunner: fx.validatorRunner,
        stdout: captureIo().stdout,
      }),
      /keyId does not match/i,
    );
    await writeFile(certPath, JSON.stringify(originalCert, null, 2), "utf8");
  });

  await t.test("tampered payload fails", async () => {
    const badPayload = structuredClone(originalCert);
    badPayload.payload.agyVersion = "agy 9.9.9";
    badPayload.payloadHash = sha256Bytes(Buffer.from(canonicalJson(badPayload.payload), "utf8"));
    await writeFile(certPath, JSON.stringify(badPayload, null, 2), "utf8");
    await assert.rejects(
      runVerifyCommand({
        root: fx.repoRoot,
        slug: SLUG,
        publicKey: fx.publicKeyPath,
        validatorRunner: fx.validatorRunner,
        stdout: captureIo().stdout,
      }),
      /signature/i,
    );
    await writeFile(certPath, JSON.stringify(originalCert, null, 2), "utf8");
  });

  await t.test("wrong slug fails", async () => {
    const otherSlug = "other-9999";
    await mkdir(path.join(fx.repoRoot, "research", otherSlug), { recursive: true });
    await writeFile(
      path.join(fx.repoRoot, "research", otherSlug, CERTIFICATE_FILENAME),
      JSON.stringify(originalCert, null, 2),
      "utf8",
    );
    await assert.rejects(
      runVerifyCommand({
        root: fx.repoRoot,
        slug: otherSlug,
        publicKey: fx.publicKeyPath,
        validatorRunner: fx.validatorRunner,
        stdout: captureIo().stdout,
      }),
      /slug/i,
    );
  });

  await t.test("stale report HTML fails", async () => {
    const origReport = await readFile(fx.reportPath, "utf8");
    await writeFile(fx.reportPath, origReport + "<!-- modified -->\n", "utf8");
    await assert.rejects(
      runVerifyCommand({
        root: fx.repoRoot,
        slug: SLUG,
        publicKey: fx.publicKeyPath,
        validatorRunner: fx.validatorRunner,
        stdout: captureIo().stdout,
      }),
      /reportHash/i,
    );
    await writeFile(fx.reportPath, origReport, "utf8");
  });

  await t.test("stale package sources (sourceHash) fails", async () => {
    const origPkg = JSON.parse(await readFile(fx.pkgPath, "utf8"));
    const modifiedPkg = structuredClone(origPkg);
    modifiedPkg.sources.push({ id: "src-2", evidenceClass: "official", provider: "TWSE", title: "Extra", url:"https://www.twse.com.tw/example" });
    await writeFile(fx.pkgPath, JSON.stringify(modifiedPkg, null, 2), "utf8");
    await assert.rejects(
      runVerifyCommand({
        root: fx.repoRoot,
        slug: SLUG,
        publicKey: fx.publicKeyPath,
        validatorRunner: fx.validatorRunner,
        stdout: captureIo().stdout,
      }),
      /sourceHash/i,
    );
    await writeFile(fx.pkgPath, JSON.stringify(origPkg, null, 2), "utf8");
  });

  for (const staleKey of ["packageHash", "profileHash", "verifierCodeHash", "policyHash"]) {
    await t.test(`stale ${staleKey} from validator fails`, async () => {
      fx.setValidatorState(
        await fx.computeValidatorOutput({ hashes: { [staleKey]: makeHex(`stale-${staleKey}`) } }),
      );
      await assert.rejects(
        runVerifyCommand({
          root: fx.repoRoot,
          slug: SLUG,
          publicKey: fx.publicKeyPath,
          validatorRunner: fx.validatorRunner,
          stdout: captureIo().stdout,
        }),
        new RegExp(staleKey),
      );
      fx.setValidatorState(await fx.computeValidatorOutput());
    });
  }

  await t.test("current validator BLOCKED fails closed", async () => {
    fx.setValidatorState(await fx.computeValidatorOutput({ status: "BLOCKED" }));
    const code = await runCertificateCli(
      ["verify", "--root", fx.repoRoot, "--slug", SLUG, "--public-key", fx.publicKeyPath],
      { validatorRunner: fx.validatorRunner, stdout: captureIo().stdout, stderr: captureIo().stderr },
    );
    assert.notEqual(code, 0);
    fx.setValidatorState(await fx.computeValidatorOutput());
  });

  await t.test("NOT_VERIFIED due only to absent local evidence still verifies the signed package", async () => {
    fx.setValidatorState(await fx.computeValidatorOutput({
      status: "NOT_VERIFIED",
      hashes: {
        evidenceHash: makeHex("evidence-unavailable"),
        recomputeHash: makeHex("recompute-unavailable"),
        checksHash: makeHex("checks-unavailable"),
      },
    }));
    const io = captureIo();
    const code = await runCertificateCli(
      ["verify", "--root", fx.repoRoot, "--slug", SLUG, "--public-key", fx.publicKeyPath],
      { validatorRunner: fx.validatorRunner, stdout: io.stdout, stderr: io.stderr },
    );
    assert.equal(code, 0, io.getStderr());
    assert.equal(JSON.parse(io.getStdout()).currentValidationStatus, "NOT_VERIFIED");
    fx.setValidatorState(await fx.computeValidatorOutput());
  });

  await t.test("NOT_VERIFIED with a blocking check is rejected", async () => {
    const nv = await fx.computeValidatorOutput({ status: "NOT_VERIFIED" });
    nv.result.checks.push({ id: "synthetic.blocked", category: "eps_recompute", status: "BLOCKED" });
    nv.result.counts.BLOCKED = 1;
    nv.result.blockedIds = ["synthetic.blocked"];
    fx.setValidatorState(nv);
    const code = await runCertificateCli(
      ["verify", "--root", fx.repoRoot, "--slug", SLUG, "--public-key", fx.publicKeyPath],
      { validatorRunner: fx.validatorRunner, stdout: captureIo().stdout, stderr: captureIo().stderr },
    );
    assert.notEqual(code, 0);
    fx.setValidatorState(await fx.computeValidatorOutput());
  });
});

test("path boundary checks reject review/output/private-key escapes and symlinks", async (t) => {
  const fx = await createTempFixture(t);

  // 1. Private key inside repoRoot must be rejected
  const keyInRepo = path.join(fx.repoRoot, "inside-private.pem");
  await writeFile(keyInRepo, await readFile(fx.privateKeyPath, "utf8"), "utf8");
  await assert.rejects(
    runSignCommand({
      root: fx.repoRoot,
      slug: SLUG,
      review: fx.reviewPath,
      privateKey: keyInRepo,
      validatorRunner: fx.validatorRunner,
      stdout: captureIo().stdout,
    }),
    /private-key path inside repository root/i,
  );

  // 2. Review path outside <root>/.research-verification/ must be rejected
  const outsideReview = path.join(fx.repoRoot, "research", SLUG, "review.json");
  await writeFile(outsideReview, await readFile(fx.reviewPath, "utf8"), "utf8");
  await assert.rejects(
    runSignCommand({
      root: fx.repoRoot,
      slug: SLUG,
      review: outsideReview,
      privateKey: fx.privateKeyPath,
      validatorRunner: fx.validatorRunner,
      stdout: captureIo().stdout,
    }),
    /\.research-verification/i,
  );

  // 3. Output path outside <root>/research/<slug>/verification-certificate.json must be rejected
  for (const badOut of [
    path.join(fx.outsideDir, CERTIFICATE_FILENAME),
    path.join(fx.repoRoot, "research", SLUG, "wrong-name.json"),
    path.join(fx.repoRoot, "research", CertificateTraversalPath()),
  ]) {
    await assert.rejects(
      runSignCommand({
        root: fx.repoRoot,
        slug: SLUG,
        review: fx.reviewPath,
        privateKey: fx.privateKeyPath,
        output: badOut,
        validatorRunner: fx.validatorRunner,
        stdout: captureIo().stdout,
      }),
    );
  }

  // 4. Symlink escape on review record (if OS allows creating symlinks)
  const extReview = path.join(fx.outsideDir, "ext-review.json");
  await writeFile(extReview, await readFile(fx.reviewPath, "utf8"), "utf8");
  const symReview = path.join(fx.repoRoot, ".research-verification", SLUG, "symlink-review.json");
  let symlinkCreated = false;
  try {
    await symlink(extReview, symReview);
    symlinkCreated = true;
  } catch {
    symlinkCreated = false;
  }
  if (symlinkCreated) {
    await assert.rejects(
      runSignCommand({
        root: fx.repoRoot,
        slug: SLUG,
        review: symReview,
        privateKey: fx.privateKeyPath,
        validatorRunner: fx.validatorRunner,
        stdout: captureIo().stdout,
      }),
      /symbolic link/i,
    );
  }
});

function CertificateTraversalPath() {
  return `../${CERTIFICATE_FILENAME}`;
}


test("new signing rejects legacy providers, historical legacy synthetic certificates remain verifiable", async (t) => {
  const fx=await createTempFixture(t);
  const sign={root:fx.repoRoot,slug:SLUG,review:fx.reviewPath,privateKey:fx.privateKeyPath,validatorRunner:fx.validatorRunner,stdout:captureIo().stdout};
  const verify={root:fx.repoRoot,slug:SLUG,publicKey:fx.publicKeyPath,validatorRunner:fx.validatorRunner,stdout:captureIo().stdout};
  const primary=fx.buildReviewRecord();
  const {certificate}=await signSyntheticFixture(sign);
  const legacyPatches=[
    {reviewProvider:"agy-gemini",assuranceLevel:"independent-model-review",fallbackReason:"",model:"gemini-4-argon-low",agyVersion:"agy 1.2.3",reviewerVersion:undefined},
    {reviewProvider:"codex-fallback",assuranceLevel:"internal-fallback-review",fallbackReason:"AGY_NOT_FOUND",model:"codex-cli-default",agyVersion:"codex-cli 1.0.0-test",reviewerVersion:undefined}
  ];
  for(const legacy of legacyPatches){
    const review={...primary,...legacy,agyMetadata:{model:legacy.model,agyVersion:legacy.agyVersion}};
    await writeFile(fx.reviewPath,JSON.stringify(review));
    await assert.rejects(signSyntheticFixture(sign),/legacy provider disabled/);
    // Construct historical envelope solely in the temp fixture with its fresh test key.
    // No legacy production signing API/flag exists. Signature verifier stays compatible.
    const payload={...certificate.payload,...legacy,reviewRecordHash:sha256Bytes(await readFile(fx.reviewPath))};
    delete payload.reviewerVersion;
    const bytes=Buffer.from(canonicalJson(payload),"utf8");
    const syntheticLegacy={...certificate,payload,payloadHash:sha256Bytes(bytes),
      signature:cryptoSign(null,bytes,createPrivateKey(await readFile(fx.privateKeyPath))).toString("base64")};
    await writeFile(path.join(fx.repoRoot,"research",SLUG,CERTIFICATE_FILENAME),JSON.stringify(syntheticLegacy));
    const verified=await runVerifyCommand(verify);
    assert.equal(verified.ok,true);assert.equal(verified.certificate.payload.reviewProvider,legacy.reviewProvider);
  }
  await writeFile(fx.reviewPath,JSON.stringify({...primary,model:"gpt-6.2-sol"}));
  await assert.rejects(signSyntheticFixture(sign),/legacy provider disabled/);
});

test("Codex primary issues a labelled certificate and binds exactly the reviewed public HTML", async (t) => {
  const f=await createTempFixture(t);
  const pkg=JSON.parse(await readFile(f.pkgPath,"utf8"));
  pkg.sources[0].url="https://mopsov.twse.com.tw/example";
  await writeFile(f.pkgPath,JSON.stringify(pkg));
  f.setValidatorState(await f.computeValidatorOutput());
  const reviewedReportHash=sha256Bytes(await readFile(f.reportPath));
  const primary=f.buildReviewRecord({
    model:"gpt-6-luna", reviewProvider:"codex-primary", assuranceLevel:"internal-primary-review",
    reviewExecution:{plannedBatches:3},
    agyVersion:"", agyMetadata:undefined, reviewerVersion:"codex-cli 1.0.0-test", fallbackReason:"", reviewedReportHash,
  });
  const verify={root:f.repoRoot,slug:SLUG,publicKey:f.publicKeyPath,validatorRunner:f.validatorRunner,stdout:captureIo().stdout};
  const sign={root:f.repoRoot,slug:SLUG,review:f.reviewPath,privateKey:f.privateKeyPath,validatorRunner:f.validatorRunner,stdout:captureIo().stdout};
  for(const wrong of [{...primary,fallbackReason:"AGY_NOT_FOUND"},{...primary,agyVersion:"agy 1.0"},{...primary,reviewedReportHash:makeHex("different HTML")}]) {
    await writeFile(f.reviewPath,JSON.stringify(wrong));
    await assert.rejects(runSignCommand(sign),/provenance|HTML hash/);
  }
  await writeFile(f.reviewPath,JSON.stringify(primary));
  // This fixture has no real private receipts; the real signer must refuse.
  await assert.rejects(runSignCommand(sign),/Private full exact review replay/);
  const proof={ok:true,reviewRecordHash:sha256Bytes(await readFile(f.reviewPath)),completedBatches:3,newTransportCalls:0};
  for(const bad of [{...proof,reviewRecordHash:makeHex("wrong")},{...proof,completedBatches:2},{...proof,newTransportCalls:1},{...proof,ok:false}]) {
    await assert.rejects(runSignCommand({...sign,finalReviewReplay:()=>bad}),/replay binding failed/);
  }
  // Synthetic fixture signature only; production CLI cannot inject replay function.
  await runSignCommand({...sign,finalReviewReplay:()=>proof});
  const decoded=await runVerifyCommand(verify);
  assert.equal(decoded.certificate.payload.reviewProvider,"codex-primary");
  assert.equal(decoded.certificate.payload.reviewerVersion,"codex-cli 1.0.0-test");
  assert.equal(decoded.certificate.payload.agyVersion,"");
  await writeFile(f.reportPath,"<article>modified</article>");
  await assert.rejects(runVerifyCommand(verify),/mismatched reportHash/);
});

test("MU release certificate uses same validator with bounded longer timeout for sign and verify", async () => {
  const calls = [];
  const original = { root: "root", slug: "mu", evidenceDir: "evidence", env: {} };
  const validatorOutput = { status: "PASS" };
  const validatorRunner = opts => { calls.push(opts); return validatorOutput; };
  for (const cmd of ["sign", "verify"]) {
    const args = [cmd, "--slug", "mu"];
    const result = await runReleaseCertificate("mu", args, {
      env: {}, validatorRunner,
      normalRunner() { throw new Error("unexpected default runner"); },
      certificateCli: async (actual, io) => {
        assert.deepEqual(actual, args);
        assert.equal(io.validatorRunner(original), validatorOutput);
        io.stdout.write(JSON.stringify({ ok: true, command: cmd }));
        return 0;
      },
    });
    assert.deepEqual(result, { ok: true, command: cmd });
  }
  assert.deepEqual(calls, [{ ...original, timeoutMs: 600000 }, { ...original, timeoutMs: 600000 }]);
});

test("MU certificate timeout/nonzero fails closed; other releases keep previous path", async () => {
  await assert.rejects(runReleaseCertificate("mu", ["sign"], {
    certificateCli: async (_a, io) => { io.stderr.write("ETIMEDOUT"); return 1; },
  }), /ETIMEDOUT/);
  assert.deepEqual(await runReleaseCertificate("other", ["verify"], {
    normalRunner: (script, args) => {
      assert.equal(script, "research-certificate");
      assert.deepEqual(args, ["verify"]);
      return '{"ok":true}';
    },
    certificateCli: () => { throw new Error("unexpected MU runner"); },
  }), { ok: true });
});

test("Kinsus release uses original signer and validator with mandatory bounded full replay", async () => {
  const calls = [], replayCalls = [];
  const options = { root: "root", slug: "kinsus-3189", evidenceDir: "evidence", env: {} };
  const output = { exitCode: 0, result: { status: "PASS" } };
  const replay = { ok: true, reviewRecordHash: "a".repeat(64), completedBatches: 149, newTransportCalls: 0 };
  const args = ["sign", "--root", "root", "--slug", "kinsus-3189", "--review", "review.json", "--private-key", "fixture.pem", "--evidence-dir", "evidence"];
  const r = await runReleaseCertificate("kinsus-3189", args, {
    env: {}, normalRunner() { throw new Error("unexpected default runner"); },
    certificateCli() { throw new Error("unexpected CLI sign route"); },
    validatorRunner: opts => { calls.push(opts); return output; },
    finalReviewReplay: opts => { replayCalls.push(opts); return replay; },
    signCommand: async io => {
      assert.equal(io.command, "sign"); assert.equal(io.slug, "kinsus-3189"); assert.equal(io.review, "review.json");
      assert.equal(io.validatorRunner(options), output);
      assert.equal(io.finalReviewReplay({ ...options, review: "review.json" }), replay);
      io.stdout.write(JSON.stringify({ ok: true, command: "sign" }));
    },
  });
  assert.deepEqual(r, { ok: true, command: "sign" });
  assert.deepEqual(replayCalls, [{ ...options, review: "review.json" }]);
  const v = await runReleaseCertificate("kinsus-3189", ["verify", "--slug", "kinsus-3189"], {
    env: {}, validatorRunner: opts => { calls.push(opts); return output; },
    certificateCli: async (actual, io) => { assert.deepEqual(actual, ["verify", "--slug", "kinsus-3189"]); assert.equal(io.validatorRunner(options), output); io.stdout.write('{"ok":true}'); return 0; },
  });
  assert.deepEqual(v, { ok: true });
  assert.deepEqual(calls, [{ ...options, timeoutMs: 600000 }, { ...options, timeoutMs: 600000 }]);
  await assert.rejects(runReleaseCertificate("kinsus-3189", args, { signCommand: async () => { throw new Error("ETIMEDOUT"); } }), /ETIMEDOUT/);
  await assert.rejects(runReleaseCertificate("kinsus-3189", args.map(x => x === "kinsus-3189" ? "mu" : x), { signCommand() { throw new Error("must not sign"); } }), /scope invalid/);
  for (const slug of ["kinsus", "kinsus-3189-other", "acter-5536"]) {
    assert.deepEqual(await runReleaseCertificate(slug, ["verify"], {
      normalRunner: (script, args) => { assert.equal(script, "research-certificate"); assert.deepEqual(args, ["verify"]); return '{"ok":true}'; },
      certificateCli() { throw new Error("unexpected long runner"); },
    }), { ok: true });
  }
});

test("Kinsus bounded replay is exact original command with fail-closed outputs", () => {
  const options = { root: "root", slug: "kinsus-3189", review: "review.json", evidenceDir: "evidence", env: { PATH: "test", PRIVATE_SECRET: "omit" } };
  const valid = { ok: true, reviewRecordHash: "a".repeat(64), completedBatches: 149, newTransportCalls: 0 };
  const ok = boundedKinsusFinalReviewReplay(options, (command, args, proc) => {
    assert.ok(command); assert.equal(args.at(-9), "-m"); assert.deepEqual(args.slice(-8), ["verification.codex_primary", "kinsus-3189", "--root", "root", "--revalidate-review", "review.json", "--evidence-dir", "evidence"]);
    assert.equal(proc.timeout, 600000); assert.equal(proc.maxBuffer, 1024 * 1024); assert.equal(proc.shell, false);
    assert.deepEqual(proc.env, { PATH: "test", PYTHONIOENCODING: "utf-8" });
    return { status: 0, stdout: JSON.stringify(valid) };
  });
  assert.deepEqual(ok, valid);
  for (const result of [ { error: new Error("ETIMEDOUT"),status:null }, {status:1}, {status:0,stdout:"not json"},
      ...[{ok:false},{reviewRecordHash:"bad"},{completedBatches:0},{completedBatches:1.5},{newTransportCalls:1}].map(x=>({status:0,stdout:JSON.stringify({...valid,...x})})) ])
    assert.throws(() => boundedKinsusFinalReviewReplay(options, () => result), /replay/);
  assert.throws(() => boundedKinsusFinalReviewReplay({...options,slug:"mu"}, () => { throw new Error("must not run"); }), /scope invalid/);
});
