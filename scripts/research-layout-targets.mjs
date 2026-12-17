import { execFileSync } from "node:child_process";
import { appendFileSync, existsSync } from "node:fs";
import { pathToFileURL } from "node:url";
import path from "node:path";

const slugPattern = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
export function layoutTargets(files, hasCanonicalProfile = slug => existsSync(path.join("research",slug,"report-profiles.json"))) {
  return [...new Set(files.flatMap(file => {
    const pathMatch = /^research\/([^/]+)\/(?:research-package|report-profiles|verification-certificate)\.json$/.exec(file)
      ?? /^public\/research\/reports\/([^/]+)\.html$/.exec(file);
    if (!pathMatch || !slugPattern.test(pathMatch[1]) || !hasCanonicalProfile(pathMatch[1])) return [];
    return [pathMatch[1]];
  }))].sort();
}

function main(args) {
  if (args[0] === "--check") {
    const slugs = JSON.parse(process.env.REPORTS_JSON ?? "null");
    if (!Array.isArray(slugs) || slugs.some(x => typeof x !== "string" || !slugPattern.test(x)))
      throw new Error("Invalid report targets");
    for (const slug of slugs) execFileSync(process.execPath, ["scripts/report-qc.mjs", slug], {stdio:"inherit"});
    return;
  }
  const base = process.env.BASE_SHA ?? "";
  if (!/^[0-9a-f]{40}$/.test(base) || !process.env.GITHUB_OUTPUT) throw new Error("PR scope not available");
  // Ignore deleted reports; the separate withdrawal workflow checks removal.
  const diff=execFileSync("git",["diff","--diff-filter=ACMRT","--name-only","--no-renames","-z",base+"...HEAD"],{encoding:"utf8"});
  const slugs=layoutTargets(diff.split("\0"));
  appendFileSync(process.env.GITHUB_OUTPUT,"has_reports="+Boolean(slugs.length)+"\nslugs="+JSON.stringify(slugs)+"\n");
}
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) main(process.argv.slice(2));
