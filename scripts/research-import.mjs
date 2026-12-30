import { spawnSync } from "node:child_process";
import {executeEpcAtomicBatch} from "./epc-d1-atomic-transport.mjs";
import { createPublicKey } from "node:crypto";
import { EPC_D1_PUBLICATION_ACTIVATION,EPC_REMOTE_ATOMIC_IMPORT_CONFIRMED,buildEpcPublishedExtension,validateEpcPublicationReadback } from "./epc-d1-publication.mjs";
import { mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { assertSafeSlug, assertValid, sha256, validateSlug } from "./research-lib.mjs";
import { runVerifyCommand } from "./research-certificate.mjs";
import {
  buildRunMetadata,
  extractWranglerRows,
  micronSourceCollisionSql,
  assertMicronSourceCollisionReadback,
  parseImportArgs,
  requireRemoteCertificate,
  runRecordSql,
  verificationSql,
  verifyImportRow,
} from "./research-import-lib.mjs";

const options = parseImportArgs(process.argv.slice(2));
const { slug } = options;
assertSafeSlug(slug);
const mode = `--${options.target}`;
const { researchPackage: pkg, result } = await validateSlug(slug);
assertValid(result);
const versionedEpc=pkg.schemaVersion==="1.1.0";
if(versionedEpc&&!EPC_D1_PUBLICATION_ACTIVATION)throw new Error("EPC v1.1 formal D1 import feature off");
if(versionedEpc&&options.target==="remote"&&!EPC_REMOTE_ATOMIC_IMPORT_CONFIRMED)throw new Error("EPC remote atomic D1 transport has not been validated");

const generation = spawnSync(process.execPath, ["scripts/research-generate.mjs", slug, "--check"], { stdio: "inherit" });
if (generation.status !== 0) process.exit(generation.status ?? 1);

const database = process.env.RESEARCH_D1_DATABASE || "research-report-db";
const sqlFile = path.join("db", "seed", `${pkg.company.ticker}.sql`);
const wrangler = path.join("node_modules", "wrangler", "bin", "wrangler.js");
const seed = await readFile(sqlFile, "utf8");
const reportFile = path.join("public", "research", "reports", `${slug}.html`);
const report = await readFile(reportFile, "utf8").catch(() => null);
const run = buildRunMetadata(pkg, {
  packageHash: result.packageHash,
  seedHash: sha256(seed),
  reportHash: report ? sha256(report) : null,
  importedAt: new Date().toISOString(),
});

console.log(JSON.stringify({
  research: `${pkg.company.name} ${pkg.company.ticker}`,
  database,
  target: options.target,
  dryRun: options.dryRun,
  applyMigrations: options.applyMigrations,
  run,
}, null, 2));

if (options.dryRun) {
  console.log("DRY RUN: validation passed; D1 was not changed.");
  process.exit(0);
}

let epcImport=null;
if(versionedEpc){
  const verified=await runVerifyCommand({root:process.cwd(),slug,env:process.env});
  if(verified?.ok!==true||verified.certificate?.schemaVersion!=="1.1.0"||!verified.expected)throw new Error("EPC D1 genuine versioned signed certificate required");
  const publicKey=createPublicKey(process.env.RESEARCH_VERIFICATION_PUBLIC_KEY);
  epcImport=buildEpcPublishedExtension(pkg,run,verified.certificate,publicKey,verified.expected);
  if(!epcImport.requiresAtomicParentImport)throw new Error("EPC D1 atomic parent/extension binding required");
}
if (options.target === "remote" && !versionedEpc) {
  const certificate = await requireRemoteCertificate(options, () =>
    runVerifyCommand({ root: process.cwd(), slug, env: process.env }),
  );
  console.log(`Remote D1 gate: signed certificate verified (${certificate.status}).`);
}

function runWrangler(args, spawnOptions = {}) {
  const execution = spawnSync(process.execPath, [wrangler, ...args, "--config", "wrangler.jsonc"], { encoding: "utf8", ...spawnOptions });
  if (execution.status !== 0) {
    if (execution.stdout) process.stdout.write(execution.stdout);
    if (execution.stderr) process.stderr.write(execution.stderr);
    process.exit(execution.status ?? 1);
  }
  return execution;
}

if (versionedEpc&&options.applyMigrations) throw new Error("EPC versioned migrations must be applied separately to an explicitly approved target");
if (options.applyMigrations) {
  console.log(`Applying pending D1 migrations (${options.target})`);
  runWrangler(["d1", "migrations", "apply", database, mode], { stdio: "inherit", encoding: undefined });
}

const micronCollisionQuery=micronSourceCollisionSql(pkg);
if (micronCollisionQuery) {
  const readback=runWrangler(["d1","execute",database,mode,"--json",`--command=${micronCollisionQuery}`]);
  assertMicronSourceCollisionReadback(extractWranglerRows(readback.stdout));
  console.log("MU stable official source ID ownership verified: 20 exact IDs, zero cross-company collisions.");
}

const temporaryDirectory = await mkdtemp(path.join(tmpdir(), "research-import-"));
try {
  const importFile = path.join(temporaryDirectory, `${slug}.sql`);
  const importSql = `${seed}\n\n-- Record a successful canonical import.\n${runRecordSql(run,{immutableVersioned:versionedEpc})}${epcImport?"\n"+epcImport.sql:""}`;
  console.log(`Importing ${pkg.company.name} ${pkg.company.ticker} into ${database} (${options.target})`);
  if(versionedEpc&&options.target==="remote"){
    const config=JSON.parse(await readFile("wrangler.jsonc","utf8"));
    await executeEpcAtomicBatch({sql:importSql,database,config,env:process.env});
  }else{
    await writeFile(importFile,importSql);
  runWrangler(["d1", "execute", database, mode, "--yes", `--file=${importFile}`], { stdio: "inherit", encoding: undefined });
  }

  const verification = runWrangler([
    "d1", "execute", database, mode, "--json", `--command=${verificationSql(run)}`,
  ]);
  const row = extractWranglerRows(verification.stdout)[0];
  const checked = verifyImportRow(row, run);
  if (!checked.ok) throw new Error(["D1 post-import verification failed:", ...checked.errors.map((error) => `- ${error}`)].join("\n"));
  if(epcImport){
    const reply=runWrangler(["d1","execute",database,mode,"--json","--command="+epcImport.readbackSql]);
    const extensionRows=extractWranglerRows(reply.stdout);
    if(extensionRows.length!==1)throw new Error("EPC D1 exact extension readback missing or duplicate");
    validateEpcPublicationReadback(extensionRows[0],epcImport.record);
  }
  console.log(`D1 import verified: ${run.id}`);
  console.log("RESULT: IMPORTED");
} finally {
  await rm(temporaryDirectory, { recursive: true, force: true });
}
