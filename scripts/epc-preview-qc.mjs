import {findChrome,runHeadlessQc} from "./report-qc.mjs";
import {resolve,relative,isAbsolute} from "node:path";
import {launch} from "puppeteer-core";
import {pathToFileURL} from "node:url";
import {createHash} from "node:crypto";
import {readFile,realpath} from "node:fs/promises";
export async function qcEpcPreview(slug,input){return qcEpcVersioned(slug,input,null)}
export async function qcEpcSigned(slug,input,proof){
 const {EPC_CERTIFICATE_ACTIVATION}=await import("./epc-certificate.mjs");
 if(!EPC_CERTIFICATE_ACTIVATION)throw new Error("EPC formal signed QC feature off");
 return qcEpcVersioned(slug,input,proof);
}
export async function qcEpcFormalCandidate(slug,input,proof){
 const {EPC_FORMAL_RENDER_ACTIVATION}=await import("./report-renderer.mjs");
 if(!EPC_FORMAL_RENDER_ACTIVATION)throw new Error("EPC formal candidate QC feature off");
 const actual=await realpath(resolve(input)),expected=await realpath(resolve(".research-verification",slug,"epc-formal-candidate.html"));
 if(actual!==expected||proof.status!=="FORMAL_CANDIDATE_RENDERED_NOT_REVIEWED")throw new Error("EPC formal candidate QC private path");
 return qcEpcVersioned(slug,input,proof);
}
async function qcEpcVersioned(slug,input,formal){
 if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug))throw new Error("Invalid EPC preview slug");
 const htmlPath=await realpath(resolve(input));
 if(!formal){const root=await realpath(resolve(".research-drafts"));const rel=relative(root,htmlPath);if(isAbsolute(rel)||rel.startsWith(".."))throw new Error("Private preview file required");}
 else if(formal.schemaVersion!=="1.1.0"||formal.slug!==slug||!Number.isInteger(formal.expectedPages)||formal.expectedPages<1||!["SIGNED","FORMAL_CANDIDATE_RENDERED_NOT_REVIEWED"].includes(formal.status))throw new Error("EPC exact formal QC authorization required");
 const bytes=await readFile(htmlPath),hash=createHash("sha256").update(bytes).digest("hex");
 const payload=JSON.parse(/<script[^>]*id="research-report-payload"[^>]*>([\s\S]*?)<\/script>/.exec(bytes.toString("utf8"))[1]),expectedPages=payload.profile.expectedPages;
 if(payload.schemaVersion!=="1.1.0"||payload.company.slug!==slug)throw new Error("EPC preview identity");
 if(!formal&&(payload.report.status!=="draft"||payload.report.visibility!=="unlisted"))throw new Error("EPC preview identity");
 if(formal&&(hash!==formal.reportHash||expectedPages!==formal.expectedPages||payload.report.status!=="published"||payload.report.visibility!=="listed"))throw new Error("EPC formal QC exact hash/page identity");
 const chrome=findChrome(),result=[];
 for(const viewport of [{name:"desktop",width:1440,height:1000},{name:"laptop",width:1024,height:768},{name:"mobile",width:390,height:844}]){
  try{result.push({slug,hash,viewport:viewport.name,status:"PASS",result:await runHeadlessQc({chromePath:chrome,htmlPath,viewport,expectedPages,profile:"full-research",slug})})}
  catch(e){result.push({slug,hash,viewport:viewport.name,status:"FAIL",error:e.message,diagnostics:e.qc})}
 }
 let browser;try{
 browser=await launch({executablePath:chrome,headless:true,defaultViewport:{width:1440,height:1000},args:["--disable-gpu","--disable-extensions","--no-first-run","--no-default-browser-check"]});
 const page=await browser.newPage(),errors=[],blocked=[];page.on("pageerror",e=>errors.push(String(e)));await page.setRequestInterception(true);page.on("request",r=>{if(/^https?:/i.test(r.url())){blocked.push(r.url());r.abort()}else r.continue()});
 await page.setOfflineMode(true);await page.goto(pathToFileURL(htmlPath).href,{waitUntil:"load",timeout:30000});await page.waitForFunction(()=>!!window.__researchLayout?.collectQc);
 const d=await page.evaluate(()=>{
  const p=JSON.parse(document.querySelector("#research-report-payload").textContent),pages=[...document.querySelectorAll("section.page.slide")],body=pages.map(x=>x.textContent).join("\n"),links=[...document.querySelectorAll("section.page a[href]")].map(a=>a.getAttribute("href"));
  const claims=p.claims.filter(c=>c.id.includes("-epc-author-")||/lk-2025q4-(?:monthly-statutory-discrepancy|jv-scope-hypothesis)$/.test(c.id)),missingClaims=claims.filter(c=>!body.includes(c.text)).map(c=>c.id),missingSources=p.sources.filter(s=>!body.includes(s.title)&&!links.includes(s.url)).map(s=>s.id);
  const tables=[...document.querySelectorAll("table.broker-eps-sensitivity,table[aria-label='EPS × P/E 九格']")],m=tables[0],matrix=m?[...m.querySelectorAll("tbody tr")].map(r=>[...r.cells].slice(1).map(c=>Number(c.textContent.replace(/,/g,"")))):[];const sens=p.dashboard?.brokerEpsSensitivity;const expected=sens?.eps?.map(e=>sens.multiples.map(m=>e*m));const exact=!!expected&&matrix.length===3&&matrix.every((r,i)=>r.length===3&&r.every((v,j)=>Number.isFinite(v)&&Math.abs(v-expected[i][j])<=0.011));
  const months=new Set(p.monthlyRevenue.map(r=>r.year+"-"+r.month)),quarters=p.actuals.filter(r=>Number.isInteger(r.quarter)&&r.quarter>=1&&r.quarter<=4&&[1,2,3].every(i=>months.has(r.fiscalYear+"-"+((r.quarter-1)*3+i)))).map(r=>r.period);
  const renderedQuarters=[...document.querySelectorAll("[data-quarter-reconciliation]")].map(r=>r.dataset.quarterReconciliation);const reconciliationExact=quarters.length===renderedQuarters.length&&new Set(renderedQuarters).size===quarters.length&&quarters.every(q=>renderedQuarters.includes(q));
  const explicitYear=!!m&&m.querySelector("th")?.textContent.includes(String(sens.year)+"F");
  return {pages:pages.length,payloadSchema:p.schemaVersion,claims:claims.length,missingClaims,sourceCount:p.sources.length,missingSources,matrices:tables.length,matrix,expected,exact,explicitYear,priceSnapshotCount:p.priceSnapshots?.length,reconciliationExact,reconciliationQuarters:quarters.length};
 });
 result.push({slug,hash,viewport:"offline",status:d.pages===expectedPages&&d.payloadSchema==="1.1.0"&&d.priceSnapshotCount>0&&!d.missingClaims.length&&!d.missingSources.length&&d.exact&&d.explicitYear&&d.matrices===1&&d.reconciliationExact&&!errors.length&&!blocked.length?"PASS":"FAIL",...d,errors,blocked})
 }catch(e){result.push({slug,hash,viewport:"offline",status:"FAIL",error:e.message})}finally{await browser?.close()}
 return result;
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href){const slugs=process.argv.slice(2);if(!slugs.length)throw new Error("Explicit draft slugs required");const results=[];for(const slug of slugs)results.push(...await qcEpcPreview(slug,resolve(".research-drafts/epc-v11-preview",slug+".html")));console.log(JSON.stringify(results));if(results.some(r=>r.status!=="PASS"))process.exitCode=1;}
