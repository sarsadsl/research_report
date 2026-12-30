import { appendFile, readFile } from "node:fs/promises";
import { spawnSync } from "node:child_process";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

export function isDocumentationOnly(files) {
  return files.length > 0 && files.every(file =>
    ["README.md", "AGENTS.md"].includes(file) || /^research_system\/[^/]+\.md$/.test(file) || /^docs\/.+\.md$/.test(file));
}

export function researchSlugs(files) {
  return [...new Set(files
    .map(file => file.match(/^research\/([a-z0-9]+(?:-[a-z0-9]+)*)\//)?.[1])
    .filter(Boolean))];
}

export function isVerificationToolingOnly(files) {
  // Local CLI/review infrastructure updates do not modify the served website or research rows.
  // Keep the normal release gate for changed research, app, API, renderers, and database schemas.
  return files.length > 0 && files.every(file =>
    /^verification\//.test(file) ||
    /^research_system\/[^/]+\.md$/.test(file) ||
    /^docs\/.+\.md$/.test(file) ||
    /^scripts\/research-(?:certificate(?:-check)?|publish(?:-lib)?|release|import(?:-lib)?)(?:\.test)?\.mjs$/.test(file) ||
    [
      "README.md", "AGENTS.md", ".gitignore", ".gitattributes", "package.json", "requirements-verification.txt",
      "research_system/schemas/research-package-v1.schema.json",
      "scripts/ci-scope.mjs", ".github/workflows/codex-backup-tests.yml",
      "scripts/research-layout-targets.mjs", "scripts/research-layout-targets.test.mjs",
      ".github/workflows/research-linux-layout.yml",
      ".github/workflows/deploy-cloudflare.yml", ".github/workflows/research-quality-pr.yml"
    ].includes(file));
}

// Stage compatibility for the next signed report instead of building/deploying
// the whole site: its normal build materializes all reports, including signed HTML.
// Exact file names cover the history/Acter/MU adapters, not arbitrary app or data changes.
const compatibility = new Set([
  // Exact disabled versioned-EPC adapters and proposed migration files. These
  // may stage code only, never trigger D1, deployment or infer a report slug.
  "db/research-schema.ts", "lib/research/package-types.ts", "lib/research/epc-extension-reader.ts",
  "scripts/report-exporter.mjs", "scripts/epc-preview.mjs", "scripts/epc-preview.test.mjs",
  "scripts/epc-preview-qc.mjs", "scripts/epc-reader-renderer.mjs", "scripts/epc-reader.css", "scripts/epc-reader-qc.mjs", "scripts/epc-reader.test.mjs", "scripts/epc-formal-render.mjs", "scripts/epc-ci-scope.test.mjs",
  "scripts/epc-certificate.mjs", "scripts/epc-certificate.test.mjs",
  "scripts/epc-d1-extension.mjs", "scripts/epc-d1-publication.mjs", "scripts/epc-d1-atomic-transport.mjs", "scripts/epc-d1-publication.test.mjs",
  "research_system/schemas/research-package-v1.1.schema.json", "research_system/schemas/research-certificate-v1.1.schema.json",
  "research_system/schemas/epc-contract-realization.schema.json", "research_system/schemas/industry-metric-registry.json",
  "research_system/schemas/private-qa-v1.1.schema.json",
  "research_system/migrations-proposed/0005_research_package_extensions.sql",
  "research_system/migrations-proposed/0006_research_epc_publication_bindings.sql",
  "scripts/report-renderer.mjs", "scripts/report-renderer.test.mjs",
  "scripts/report-components.mjs", "scripts/report-qc.mjs", "scripts/report-qc.test.mjs",
  "scripts/materialize-reports.mjs", "scripts/signed-report-assets.mjs", "scripts/signed-report-assets.test.mjs",
  "scripts/public-evidence-guard.mjs", "scripts/public-evidence-guard.test.mjs",
  "scripts/semantic-quality.mjs", "scripts/semantic-quality.test.mjs",
  "scripts/broker-study-display.mjs", "scripts/broker-study-display.test.mjs",
  "scripts/research-lib.mjs", "scripts/research-lib.test.mjs",
  "scripts/research-eps-lib.mjs", "scripts/historical-broker-eps.test.mjs",
  "scripts/earnings-quality.mjs", "scripts/earnings-quality-display.mjs", "scripts/earnings-quality.test.mjs",
  "lib/research/types.ts", "lib/research/dashboard.ts", "app/research/[slug]/page.tsx",
  "scripts/micron-history-precision.mjs", "scripts/micron-history-precision.test.mjs",
  "scripts/micron-issuer-adapter.test.mjs", "scripts/micron-issuer-precision.mjs",
  "scripts/fixtures/micron-public-fy27q1-details.json", "scripts/fixtures/micron-public-issuer-facts.json",
  "scripts/fixtures/micron-raw-history-pins.json",
]);
const isStagingPath = file => compatibility.has(file) || isVerificationToolingOnly([file]);
export function isResearchCompatibilityOnly(files) {
  return files.some(file=>compatibility.has(file)) && files.every(isStagingPath);
}

const safeSlug = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const reportArtifacts = ["manifest.json", "research-package.json", "report-profiles.json", "verification-certificate.json"];

export function classifyPush(files) {
  if (!files.length) throw new Error("Empty push range; refusing to guess deployment scope");
  if (isWithdrawalOnly(files)) return { kind:"withdraw", slug:"" };
  if (isDocumentationOnly(files) || isVerificationToolingOnly(files) || isResearchCompatibilityOnly(files))
    return { kind:"staging", slug:"" };
  const slugs = researchSlugs(files);
  if (slugs.length !== 1)
    throw new Error(slugs.length > 1 ? "One release may publish only one research slug: " + slugs.join(", ") : "No explicit changed research slug; refusing to guess a deployment target");
  const slug = slugs[0];
  if (!reportArtifacts.some(name=>files.includes(`research/${slug}/${name}`)))
    throw new Error("No changed canonical report artifact for " + slug);
  return { kind:"publish", slug };
}

export const withdrawalListPath = "lib/research/withdrawn-reports.json";

// Only an already-held selected slug may be removed, in the same signed release.
// All other entries must remain byte-order equivalent as a list; no additions,
// duplicates, skipped holds, or unrelated removals are accepted.
export function assertSingleRestoreTransition(slug, before, after) {
  const valid = list => Array.isArray(list) && list.every(x => typeof x === "string" && safeSlug.test(x)) && new Set(list).size === list.length;
  if (!safeSlug.test(slug) || !valid(before) || !valid(after) || !before.includes(slug) ||
      JSON.stringify(after) !== JSON.stringify(before.filter(x=>x!==slug))) {
    throw new Error("Restore must remove exactly the selected previously withdrawn slug");
  }
  return { before:[...before], after:[...after] };
}

// A signed release must not carry unrelated report assets, seed rows or unknown
// runtime paths. It still runs the complete existing signature/QC/D1 gate.
export function assertSingleReportPaths(files, slug, pkg, profileDocument, restore = null) {
  if (!safeSlug.test(slug) || pkg?.company?.slug !== slug ||
      typeof pkg.company.ticker !== "string" || !/^[A-Za-z0-9][A-Za-z0-9.-]*$/.test(pkg.company.ticker))
    throw new Error("Changed report package identity mismatch: " + slug);
  const expected = new Set(reportArtifacts.map(name=>`research/${slug}/${name}`));
  expected.add(`db/seed/${pkg.company.ticker}.sql`);
  expected.add(`lib/research/generated/${slug}.json`);
  const profileOutputs = {
    "full-research": `public/research/reports/${slug}.html`,
    "full-research-original": `public/research/reports/${slug}-original.html`,
    "experiment-summary": `public/research/reports/${slug}-experiment.html`,
    "template-comparison": `public/research/reports/${slug}-template.html`,
  };
  if (profileDocument?.profiles?.["full-research"]?.output !== profileOutputs["full-research"])
    throw new Error("Missing full report path for " + slug);
  for (const [profileName, profile] of Object.entries(profileDocument.profiles)) {
    // The legacy VPEC variants are known; all unfamiliar output placements must be reviewed.
    if (!Object.hasOwn(profileOutputs, profileName) || profile?.output !== profileOutputs[profileName])
      throw new Error("Report profile output is outside the release slug: " + profile?.output);
    expected.add(profile.output);
  }
  if (restore) {
    assertSingleRestoreTransition(slug,restore.before,restore.after);
    const required = [withdrawalListPath,`research/${slug}/research-package.json`,
      `research/${slug}/manifest.json`,`research/${slug}/verification-certificate.json`,
      `public/research/reports/${slug}.html`,`db/seed/${pkg.company.ticker}.sql`,`lib/research/generated/${slug}.json`];
    if (!required.every(file=>files.includes(file)))
      throw new Error("Restore requires a new signed package, generated data and HTML in the same release");
    expected.add(withdrawalListPath);
  }
  const unrelated = files.filter(file=>!expected.has(file) && (restore || !isStagingPath(file)));
  if (unrelated.length) throw new Error("Unrelated/unknown paths in signed report release: " + unrelated.join(", "));
}

export function isWithdrawalOnly(files) {
  const list="lib/research/withdrawn-reports.json";
  const allowed=new Set([list,"lib/research/repository.ts","scripts/materialize-reports.mjs","scripts/report-renderer.test.mjs","scripts/research-publish.test.mjs","scripts/research-publish.mjs","scripts/research-certificate-check.mjs","scripts/ci-scope.mjs",".github/workflows/deploy-cloudflare.yml"]);
  return files.includes(list) && files.every(file=>allowed.has(file) || /^public\/research\/reports\/[a-z0-9-]+\.html$/.test(file));
}

async function main() {
  let scope;
  if (process.env.GITHUB_EVENT_NAME === "workflow_dispatch") {
    const slug = process.env.RESEARCH_SLUG;
    if (typeof slug !== "string" || !safeSlug.test(slug)) throw new Error("Manual publish requires an explicit research slug");
    scope = { kind:"publish", slug }; // Still requires a verified signature before Cloudflare configuration.
  } else if (process.env.GITHUB_EVENT_NAME === "push") {
    const event = JSON.parse(await readFile(process.env.GITHUB_EVENT_PATH, "utf8"));
    if (!/^[a-f0-9]{40}$/.test(event.before) || /^0+$/.test(event.before) || !/^[a-f0-9]{40}$/.test(event.after) || /^0+$/.test(event.after))
      throw new Error("Invalid push range; refusing to guess deployment scope");
    const head = spawnSync("git", ["rev-parse", "HEAD"], { encoding:"utf8" });
    if (head.status !== 0 || head.stdout.trim() !== event.after) throw new Error("Checkout does not match deployment event");
    const result = spawnSync("git", ["diff", "--name-only", "--no-renames", "-z", event.before, event.after], { encoding:"utf8" });
    if (result.status !== 0) throw new Error("Cannot determine changed paths; refusing to guess deployment scope");
    const files = result.stdout.split("\0").filter(Boolean);
    scope = classifyPush(files);
    if (scope.kind === "withdraw") {
        const list="lib/research/withdrawn-reports.json";
        const existed=spawnSync("git",["ls-tree","--name-only",event.before,"--",list],{encoding:"utf8"});
        if(existed.status!==0) throw new Error("Cannot inspect earlier withdrawal list");
        const prior=existed.stdout.trim()
          ? spawnSync("git",["show",event.before+":"+list],{encoding:"utf8"})
          : {status:0,stdout:"[]"};
        if(prior.status!==0) throw new Error("Cannot read earlier withdrawal list");
        const previous=JSON.parse(prior.stdout);
        const current=JSON.parse(await readFile(list,"utf8"));
        const added=new Set(current.filter(slug=>!previous.includes(slug)));
        const assetChanges=files.filter(file=>file.startsWith("public/research/reports/"));
        const deleted=spawnSync("git",["diff","--name-only","--no-renames","--diff-filter=D","-z",event.before,event.after,"--","public/research/reports/"],{encoding:"utf8"});
        if(deleted.status!==0) throw new Error("Cannot verify removed report assets");
        const deletions=new Set(deleted.stdout.split("\0").filter(Boolean));
        if(!added.size || previous.some(slug=>!current.includes(slug)) ||
          !current.every(slug=>typeof slug==="string"&&/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) ||
          !assetChanges.every(file=>deletions.has(file)&&added.has(file.slice("public/research/reports/".length,-5)))) {
          throw new Error("Withdrawal-only changes must add holds and may only remove newly withdrawn assets");
        }
    } else if (scope.kind === "publish") {
      const pkg = JSON.parse(await readFile(`research/${scope.slug}/research-package.json`, "utf8"));
      const profiles = JSON.parse(await readFile(`research/${scope.slug}/report-profiles.json`, "utf8"));
      let restore=null;
      if(files.includes(withdrawalListPath)){
        const prior=spawnSync("git",["show",event.before+":"+withdrawalListPath],{encoding:"utf8"});
        if(prior.status!==0) throw new Error("Cannot read prior withdrawal list for signed restore");
        restore=assertSingleRestoreTransition(scope.slug,JSON.parse(prior.stdout),JSON.parse(await readFile(withdrawalListPath,"utf8")));
      }
      assertSingleReportPaths(files, scope.slug, pkg, profiles, restore);
    }
  } else {
    throw new Error("Unsupported deployment event; refusing to guess deployment scope");
  }
  if (!process.env.GITHUB_OUTPUT) throw new Error("GITHUB_OUTPUT is required");
  await appendFile(process.env.GITHUB_OUTPUT, "publish=" + (scope.kind === "publish") + "\nslug=" + scope.slug + "\nwithdraw=" + (scope.kind === "withdraw") + "\n");
  console.log(scope.kind === "withdraw" ? "Withdrawal-only build: no D1 writes" : scope.kind === "publish" ? "Release validation required for " + scope.slug : "Compatibility/documentation only: stage for the next signed release; no remote import or deployment");
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main().catch(error => { console.error(error.message); process.exitCode = 1; });
}
