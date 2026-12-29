// Bulk website builds must not invalidate the signatures of already-published reports.
import { createHash } from "node:crypto";
import { readFile, readdir } from "node:fs/promises";
import { join } from "node:path";
import { assertSafeSlug } from "./research-lib.mjs";
const digest = bytes => createHash("sha256").update(bytes).digest("hex");
const readJson = async file => JSON.parse(await readFile(file,"utf8"));

export async function signedReportAssetPins(root) {
  const withdrawn = await readJson(join(root,"lib/research/withdrawn-reports.json"));
  if (!Array.isArray(withdrawn)) throw new Error("Invalid withdrawn report list");
  const pins = new Map();
  for (const dir of await readdir(join(root,"research"),{withFileTypes:true})) {
    if (!dir.isDirectory() || withdrawn.includes(dir.name)) continue;
    const slug=dir.name, base=join(root,"research",slug);
    let certificate;
    try { certificate=await readJson(join(base,"verification-certificate.json")); }
    catch(error){if(error.code==="ENOENT")continue;throw error;}
    assertSafeSlug(slug);
    const payload=certificate?.payload;
    const profile=await readJson(join(base,"report-profiles.json"));
    const output=`public/research/reports/${slug}.html`;
    if(payload?.slug!==slug || !/^[a-f0-9]{64}$/.test(payload?.reportHash??"") || profile?.profiles?.["full-research"]?.output!==output)throw new Error(`Invalid signed report asset identity: ${slug}`);
    for(const item of Object.values(profile.profiles)) {
      const file=item.output;
      // Profile artifacts are confined to their canonical report family.
      if(typeof file!=="string" || ![output,`public/research/reports/${slug}-original.html`,`public/research/reports/${slug}-experiment.html`,`public/research/reports/${slug}-template.html`].includes(file))throw new Error(`Unknown signed report output: ${slug}`);
      const hash=digest(await readFile(join(root,file)));
      if(file===output&&hash!==payload.reportHash)throw new Error(`Signed report asset hash mismatch: ${slug}`);
      if(pins.has(file))throw new Error(`Duplicate signed report output: ${file}`);
      pins.set(file,{slug,hash});
    }
  }
  return pins;
}

export async function assertSignedReportAssets(root,pins,{built=false}={}) {
  for(const [file,{slug,hash}] of pins) {
    if(digest(await readFile(join(root,file)))!==hash)throw new Error(`Signed report asset changed during bulk build: ${slug}`);
    if(built&&digest(await readFile(join(root,".open-next/assets",file.slice("public/".length))))!==hash)throw new Error(`Signed report built asset mismatch: ${slug}`);
  }
}
