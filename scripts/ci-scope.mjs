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

// Staging render/sign compatibility must not republish the default report.
export function isResearchCompatibilityOnly(files) {
  const tools = new Set(["scripts/report-renderer.mjs", "scripts/report-renderer.test.mjs",
    "scripts/public-evidence-guard.mjs", "scripts/public-evidence-guard.test.mjs",
    "scripts/broker-study-display.mjs", "scripts/broker-study-display.test.mjs", "scripts/research-lib.mjs",
    "scripts/earnings-quality.mjs", "scripts/earnings-quality-display.mjs", "scripts/earnings-quality.test.mjs"]);
  return files.some(file=>tools.has(file)) &&
    files.every(file=>tools.has(file)||isVerificationToolingOnly([file]));
}

export function isWithdrawalOnly(files) {
  const list="lib/research/withdrawn-reports.json";
  const allowed=new Set([list,"lib/research/repository.ts","scripts/materialize-reports.mjs","scripts/report-renderer.test.mjs","scripts/research-publish.test.mjs","scripts/research-publish.mjs","scripts/research-certificate-check.mjs","scripts/ci-scope.mjs",".github/workflows/deploy-cloudflare.yml"]);
  return files.includes(list) && files.every(file=>allowed.has(file) || /^public\/research\/reports\/[a-z0-9-]+\.html$/.test(file));
}

export function isEpsSummaryOnly(files) {
  const allowed=new Set(["app/research/research-client.tsx","db/research-schema.ts","db/migrations/0005_research_eps_summary.sql","lib/research/repository.ts","lib/research/types.ts","scripts/research-eps-summary.mjs","scripts/research-eps-summary.test.mjs","scripts/sync-research-eps-summary.mjs","scripts/research-import.mjs","scripts/ci-scope.mjs",".github/workflows/deploy-cloudflare.yml","package.json"]);
  return files.includes("db/migrations/0005_research_eps_summary.sql")&&files.every(f=>allowed.has(f));
}
async function main() {
  let epsSummary=false;
  let withdraw = false;
  let publish = true; // Unknown ranges and manual dispatches must not silently skip release checks.
  let slug = process.env.RESEARCH_SLUG || "vpec-2455";
  if (process.env.GITHUB_EVENT_NAME === "push") {
    const event = JSON.parse(await readFile(process.env.GITHUB_EVENT_PATH, "utf8"));
    if (/^[a-f0-9]{40}$/.test(event.before) && !/^0+$/.test(event.before) && /^[a-f0-9]{40}$/.test(event.after)) {
      const result = spawnSync("git", ["diff", "--name-only", "--no-renames", "-z", event.before, event.after], { encoding: "utf8" });
      if (result.status !== 0) throw new Error("Cannot determine changed paths; refusing to guess deployment scope");
      const files = result.stdout.split("\0").filter(Boolean);
      const slugs = researchSlugs(files);
      if (slugs.length > 1) throw new Error("One release may publish only one research slug: " + slugs.join(", "));
      if (slugs.length === 1) slug = slugs[0];
      if (isWithdrawalOnly(files)) {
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
        withdraw=true;
      }
      epsSummary=isEpsSummaryOnly(files);
      publish = !epsSummary && !withdraw && !isDocumentationOnly(files) && !isVerificationToolingOnly(files) && !isResearchCompatibilityOnly(files);
    }
  }
  if (!process.env.GITHUB_OUTPUT) throw new Error("GITHUB_OUTPUT is required");
  await appendFile(process.env.GITHUB_OUTPUT, "publish=" + publish + "\nslug=" + slug + "\nwithdraw=" + withdraw + "\n" + (epsSummary ? "eps_summary=true\n" : ""));
  console.log(withdraw ? "Withdrawal-only build: no D1 writes" : publish ? "Release validation required for " + slug : "Documentation-only: no remote import or deployment");
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main().catch(error => { console.error(error.message); process.exitCode = 1; });
}
