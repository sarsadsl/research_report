import { existsSync } from "node:fs";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { launch } from "puppeteer-core";
import { tmpdir } from "node:os";
import { basename, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { quarterlyEpsGrid } from "./report-renderer.mjs";
import { exportStandaloneReport } from "./report-exporter.mjs";

const profiles = [
  { name: "desktop", width: 1440, height: 1000 },
  { name: "laptop", width: 1024, height: 768 },
  { name: "mobile", width: 390, height: 844 },
];

export function chromeCandidates(env = process.env, platform = process.platform) {
  const explicit = env.RESEARCH_CHROME_PATH ? [env.RESEARCH_CHROME_PATH] : [];
  if (platform === "win32") return [...explicit,
    join(env.PROGRAMFILES ?? "C:\\Program Files", "Google/Chrome/Application/chrome.exe"),
    join(env["PROGRAMFILES(X86)"] ?? "C:\\Program Files (x86)", "Google/Chrome/Application/chrome.exe"),
    join(env.LOCALAPPDATA ?? "", "Google/Chrome/Application/chrome.exe"),
    join(env.PROGRAMFILES ?? "C:\\Program Files", "Microsoft/Edge/Application/msedge.exe"),
    join(env["PROGRAMFILES(X86)"] ?? "C:\\Program Files (x86)", "Microsoft/Edge/Application/msedge.exe"),
  ];
  if (platform === "darwin") return [...explicit, "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"];
  return [...explicit, "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/microsoft-edge"];
}

export function findChrome(options = {}) {
  const candidate = chromeCandidates(options.env, options.platform).find((path) => path && existsSync(path));
  if (!candidate) throw new Error("Chrome/Edge not found. Set RESEARCH_CHROME_PATH to the browser executable.");
  return candidate;
}

export function parseQcResult(html) {
  const match = html.match(/<([a-z0-9]+)\b[^>]*\bid=["']research-qc-result["'][^>]*>([\s\S]*?)<\/\1>/i);
  if (!match) throw new Error("research-qc-result was not produced");
  try { return JSON.parse(match[2]); } catch { throw new Error("research-qc-result is invalid JSON"); }
}

export function assertQcResult(result, { expectedPages, profile }) {
  const errors=[];
  if (!result || typeof result !== "object") throw new Error("Rendered report QC result is missing");
  if (!Number.isInteger(expectedPages) || expectedPages < 1) errors.push("invalid expected page count");
  for (const key of ["overflows", "overlaps", "clippings"]) {
    if (!Array.isArray(result[key])) errors.push(`missing or invalid ${key}`);
  }
  if (!Number.isFinite(result.horizontalOverflow) || result.horizontalOverflow < 0) errors.push("invalid horizontal overflow");
  if(result.version!=="p1.6-layout-qc")errors.push(`unexpected QC version ${result.version}`);
  if(result.pages!==expectedPages)errors.push(`pages ${result.pages}/${expectedPages}`);
  if(result.dots!==expectedPages)errors.push(`navigation dots ${result.dots}/${expectedPages}`);
  if(result.profile!==profile)errors.push(`profile ${result.profile}/${profile}`);
  if(result.fallbacks!==0)errors.push(`layout fallbacks ${result.fallbacks}`);
  if(result.overflows?.length)errors.push(`overflow ${result.overflows.length}`);
  if(result.overlaps?.length)errors.push(`overlap ${result.overlaps.length}`);
  if(result.clippings?.length)errors.push(`clipping ${result.clippings.length}`);
  if(result.horizontalOverflow>1)errors.push(`horizontal overflow ${result.horizontalOverflow}px`);
  if(errors.length)throw new Error(["Rendered report QC failed:",...errors.map(error=>`- ${error}`)].join("\n"));
  return true;
}

export async function runHeadlessQc({ chromePath, htmlPath, viewport, expectedPages, profile, slug, brokerExpectations, historicalExpectations }) {
  const userDataDir=await mkdtemp(join(tmpdir(),"research-qc-"));
  let browser;
  try{
    browser=await launch({executablePath:chromePath,headless:true,userDataDir,timeout:30000,
      defaultViewport:{width:viewport.width,height:viewport.height,deviceScaleFactor:1},
      args:["--disable-gpu","--disable-extensions","--no-first-run","--no-default-browser-check"]});
    const page=await browser.newPage();
    const runtimeErrors=[];
    page.on("pageerror",error=>runtimeErrors.push(String(error)));
    await page.goto(pathToFileURL(htmlPath).href,{waitUntil:"load",timeout:30000});
    await page.waitForFunction(()=>Boolean(window.__researchLayout?.collectQc),{timeout:10000});
    await page.evaluate(async()=>{await document.fonts.ready;await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));});
    if (viewport.width >= 768) {
      const initial=await page.evaluate(()=>{
        const stage=document.getElementById("stage"),wrap=document.getElementById("wrap");
        const fit=document.querySelector('[data-z="fit"]');
        return {fit:fit?.classList.contains("active")&&fit.getAttribute("aria-pressed")==="true",
          label:document.getElementById("zoom-value")?.textContent,
          stageOverflowX:stage.scrollWidth-stage.clientWidth,stageOverflowY:stage.scrollHeight-stage.clientHeight,
          canvasWidth:wrap.getBoundingClientRect().width};
      });
      if(!initial.fit||initial.label!=="FIT"||initial.stageOverflowX>2||initial.stageOverflowY>2){
        throw new Error("Desktop FIT initial viewport failed: "+JSON.stringify(initial));
      }
      await page.keyboard.press("ArrowRight");
      if(await page.evaluate(()=>window.__researchLayout.activePage())!==2)throw new Error("ArrowRight navigation failed");
      await page.keyboard.press("Home");
      if(await page.evaluate(()=>window.__researchLayout.activePage())!==1)throw new Error("Home navigation failed");
      await page.setViewport({width:viewport.width-80,height:viewport.height-80,deviceScaleFactor:1});
      await page.evaluate(async()=>{await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))});
      const resized=await page.evaluate(()=>({fit:document.querySelector('[data-z="fit"]')?.classList.contains("active"),
        width:document.getElementById("wrap").getBoundingClientRect().width}));
      if(!resized.fit||resized.width>=initial.canvasWidth){
        throw new Error("FIT resize did not recalculate and preserve mode: "+JSON.stringify({initial,resized}));
      }
      await page.setViewport({width:viewport.width,height:viewport.height,deviceScaleFactor:1});
      await page.evaluate(async()=>{await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))});
    }
    if(["emc-2383","liteon-2301"].includes(slug)){
      for (const [number,selector,cells] of [[9,"table.emc-eps-range",3],[10,"table.broker-eps-sensitivity",4]]){
        await page.evaluate(n=>document.querySelectorAll(".dot")[n-1]?.click(),number);
        const populated=await page.evaluate(({number,selector,cells})=>{
          const active=document.querySelector(`.page.active[data-page="${number}"]`);
          const rows=[...(active?.querySelectorAll(`${selector} tbody tr`)??[])];
          return rows.length===3&&rows.every(row=>row.cells.length===cells&&
            [...row.cells].every(cell=>cell.textContent.trim().length>0&&cell.getBoundingClientRect().height>0));
        },{number,selector,cells});
        if(!populated)throw new Error(`Chapter ${number} is missing its visible scenario rows`);
      }
    }
    if(slug==="liteon-2301"){
      await page.evaluate(()=>document.querySelectorAll(".dot")[11]?.click());
      const signal=await page.evaluate(()=>document.querySelector('.page.active[data-page="12"]')?.innerText??"");
      if(!signal.includes("財報核實完整度")||!signal.includes("黃燈")||
         !signal.includes("已實現／未實現分類")||/undefined|evidence_completeness/.test(signal)){
        throw new Error("Chapter 12 is missing the reader-facing signal or shows an internal placeholder");
      }
    }
    // Every valuation sensitivity matrix must fit all nine numbers without horizontal scrolling.
    const matrixSelector='table[aria-label="EPS × P/E 九格"],table[aria-label="EPS × 本益比估值敏感度矩陣"],table.broker-eps-sensitivity';
    const matrixPages=await page.evaluate(selector=>[...document.querySelectorAll(selector)].map(t=>Number(t.closest(".page")?.dataset.page)),matrixSelector);
    for(const pageNumber of new Set(matrixPages)){
      if(!Number.isInteger(pageNumber)||pageNumber<1)throw new Error("Valuation matrix page missing");
      await page.evaluate(n=>document.querySelectorAll(".dot")[n-1]?.click(),pageNumber);
      const details=await page.evaluate(selector=>[...document.querySelectorAll(".page.active "+selector.replaceAll(",",",.page.active "))].map(t=>{
        const rows=[...t.tBodies].flatMap(b=>[...b.rows]);
        const boundary=t.closest(".page-inner").getBoundingClientRect();
        const width=document.documentElement.clientWidth;
        const cells=[...t.querySelectorAll("th,td")];
        const visible=cells.every(c=>{const b=c.getBoundingClientRect();return b.width>0&&b.height>0&&b.left>=Math.max(0,boundary.left)-1&&b.right<=Math.min(width,boundary.right)+1&&c.scrollWidth<=c.clientWidth+1});
        return {rows:rows.length,columns:rows.map(r=>r.cells.length),populated:cells.every(c=>c.textContent.trim().length>0),visible};
      }),matrixSelector);
      if(!details.length||details.some(d=>d.rows!==3||d.columns.some(n=>n!==4)||!d.populated||!d.visible))throw new Error("Valuation matrix is not a fully visible 3×3 grid: "+JSON.stringify({pageNumber,details}));
    }
    if(brokerExpectations){
      const actual=await page.evaluate(()=>({quarters:[...document.querySelectorAll("table.historical-quarterly-eps tbody tr")].map(r=>[...r.cells].map(c=>c.textContent.trim())),scenario:document.querySelector('table[aria-label="EPS三情境"] th')?.textContent,matrix:document.querySelector('table[aria-label="EPS × P/E 九格"] th')?.textContent}));
      if(JSON.stringify(actual.quarters)!==JSON.stringify(brokerExpectations.quarters)||!actual.scenario?.includes(brokerExpectations.year)||!actual.matrix?.includes(brokerExpectations.year))throw new Error("Quarterly EPS coverage or explicit forecast year mismatch");
    }
    if(historicalExpectations){
      const actual=await page.evaluate(()=>({periods:[...document.querySelectorAll('[data-actuals-history] tbody tr')].map(r=>r.cells[0].textContent.trim()).sort(),quarters:[...document.querySelectorAll("table.historical-quarterly-eps tbody tr")].map(r=>[...r.cells].map(c=>c.textContent.trim()))}));
      if(JSON.stringify(actual.periods)!==JSON.stringify(historicalExpectations.periods)||JSON.stringify(actual.quarters)!==JSON.stringify(historicalExpectations.quarters))
        throw new Error("Dense historical actuals or statutory quarterly EPS rows missing or duplicated");
    }
    const qc=await page.evaluate(()=>window.__researchLayout.collectQc());
    qc.runtimeErrors=runtimeErrors;
    try {
      assertQcResult(qc,{expectedPages,profile});
      if(qc.viewport?.width!==viewport.width||qc.viewport?.height!==viewport.height)throw new Error("QC viewport does not match requested device metrics");
      if(runtimeErrors.length)throw new Error(`Report runtime errors: ${runtimeErrors.length}`);
    }
    catch (error) { error.qc = {name:viewport.name,...qc}; throw error; }
    return{name:viewport.name,...qc};
  }finally{
    if(browser)await browser.close();
    await rm(userDataDir,{recursive:true,force:true});
  }
}

export async function runReportQc({ slug, rootDir=process.cwd(), chromePath, materialize=true }={}) {
  if(!slug)throw new Error("Usage: npm run report:qc -- <slug>");
  const exported=await exportStandaloneReport({rootDir,slug,materialize});
  const expectedPages=exported.pages;
  const browser=chromePath??findChrome();
  const pkg=JSON.parse(await readFile(join(rootDir,"research",slug,"research-package.json"),"utf8"));
  if(pkg.schemaVersion==="1.1.0"&&exported.profile==="epc-reader-v1"){
    const {checkEpcReaderBrowser}=await import("./epc-reader-qc.mjs");
    if(!exported.readerAuthorization)throw new Error("EPC signed reader authorization missing");
    const readerQc=await checkEpcReaderBrowser(join(rootDir,"research",slug,"research-package.json"),exported.outputPath,{authorization:exported.readerAuthorization});
    if(readerQc.status!=="PASS"||readerQc.reportHash!==exported.reportHash||readerQc.results.length!==9||readerQc.results.some(x=>x.pass!==true))throw new Error("EPC signed reader nine-device proof failed");
    return {slug,file:basename(exported.outputPath),browser,expectedPages,reportHash:exported.reportHash,websiteParity:exported.identicalToWebsite,results:readerQc.results.filter(x=>["desktop","laptop","mobile390"].includes(x.name)),offline:readerQc.results.find(x=>x.name==="offline"),readerQc};
  }
  if(pkg.schemaVersion==="1.1.0"){
    const {qcEpcSigned}=await import("./epc-preview-qc.mjs");
    const results=await qcEpcSigned(slug,exported.outputPath,{schemaVersion:"1.1.0",slug,status:"SIGNED",reportHash:exported.reportHash,expectedPages});
    if(results.length!==4||results.some(x=>x.status!=="PASS")){const e=new Error("EPC signed four-device QC failed");e.qc=results;throw e}
    return {slug,file:basename(exported.outputPath),browser,expectedPages,reportHash:exported.reportHash,websiteParity:exported.identicalToWebsite,results:results.filter(x=>x.viewport!=="offline").map(x=>x.result),offline:results.find(x=>x.viewport==="offline")};
  }
  const brokerExpectations=pkg.dashboard?.brokerStudy?{quarters:quarterlyEpsGrid(pkg.actuals).map(r=>[String(r.year),...r.values]),year:`${pkg.dashboard.brokerEpsSensitivity.year}F`}:undefined;
  const profileDoc=JSON.parse(await readFile(join(rootDir,"research",slug,"report-profiles.json"),"utf8"));
  const historicalExpectations=profileDoc.profiles?.["full-research"]?.splitHistoricalActuals?{periods:pkg.actuals.map(r=>r.period).sort(),quarters:quarterlyEpsGrid(pkg.actuals).map(r=>[String(r.year),...r.values])}:undefined;
  const results=[];
  for(const viewport of profiles) {
    try { results.push(await runHeadlessQc({chromePath:browser,htmlPath:exported.outputPath,viewport,expectedPages,profile:"full-research",slug,brokerExpectations,historicalExpectations})); }
    catch (error) {
      error.qc = {slug,reportHash:exported.reportHash,websiteParity:exported.identicalToWebsite,results:[...results,...(error.qc?[error.qc]:[])]};
      throw error;
    }
  }
  return{slug,file:basename(exported.outputPath),browser,expectedPages,reportHash:exported.reportHash,websiteParity:exported.identicalToWebsite,results};
}

async function main(){
  const result=await runReportQc({slug:process.argv[2]});
  for(const item of result.results)console.log(`${item.name}: viewport=${item.viewport.width}x${item.viewport.height}, pages=${item.pages}, overflow=${item.overflows.length}, overlap=${item.overlaps.length}, clipping=${item.clippings.length}, fallback=${item.fallbacks}, horizontal=${item.horizontalOverflow}px — PASS`);
  if(result.offline)console.log("offline: explicit full EPS×PE/source/quarter coverage PASS");
  console.log(`Standalone: ${result.file} — PASS\nWebsite parity: ${result.websiteParity?"PASS":"FAIL"}\nRESULT: READY TO PUBLISH`);
}

if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href)main().catch(error=>{console.error(error.message);if(error.qc)console.error('Failed QC diagnostics:',JSON.stringify(error.qc).slice(0,10000));process.exitCode=1;});
