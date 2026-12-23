
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import {createPublicKey,verify,createHash} from "node:crypto";
import { assertSafeSlug, sha256, canonicalJson } from "./research-lib.mjs";
const finite = n => typeof n === "number" && Number.isFinite(n);
function numeric(s) { if (!/^-?\d+(?:\.\d+)?$/.test(s)) throw Error("Invalid EPS in signed report"); const n=Number(s); if(!finite(n))throw Error("Nonfinite EPS"); return n; }
// Only the dedicated anonymous table or explicitly labelled historical single-source chart.
export function extractForecasts(html) {
  const tables=[...html.matchAll(/<table class="research-table anonymous-broker-eps">([\s\S]*?)<\/table>/g)];
  const out=[];
  if(tables.length>1) throw Error("Ambiguous anonymous EPS tables");
  if(tables.length===1){
    const body=tables[0][1];
    if(!body.includes("<th>年度</th><th>預估來源類型</th><th>有效樣本數</th><th>EPS 中位數（元）</th>")) throw Error("Unexpected EPS table format");
    const tbody=body.match(/<tbody>([\s\S]*?)<\/tbody>/)?.[1];
    if(!tbody) throw Error("Missing EPS table body");
    const rows=[...tbody.matchAll(/<tr>([\s\S]*?)<\/tr>/g)];
    if(!rows.length || rows.map(x=>x[0]).join("")!==tbody)throw Error("Malformed EPS rows");
    for(const row of rows){
      const cells=[...row[1].matchAll(/<td>([^<]*)<\/td>/g)].map(x=>x[1].trim());
      if(cells.length!==4 || !/^20\d\dF$/.test(cells[0]) || !/^(內資券商|外資券商|券商報告)$/.test(cells[1]) || !/^\d+ 家$/.test(cells[2]))throw Error("Unexpected anonymous EPS row");
      const sampleCount=Number(cells[2].split(" ")[0]);
      if(cells[3]==="樣本不足")continue;
      if(sampleCount<2)throw Error("Unqualified median");
      out.push({year:Number(cells[0].slice(0,4)),group:cells[1],basis:"median",sampleCount,eps:numeric(cells[3])});
    }
  } else {
    const charts=[...html.matchAll(/<svg[^>]*aria-label="歷史單一券商 EPS 預估，不是中位數或市場共識"[^>]*>([\s\S]*?)<\/svg>/g)];
    if(charts.length>1)throw Error("Ambiguous historical chart");
    if(charts.length===1){
      const chart=charts[0][1];
      const date=chart.match(/歷史預估 (20\d\d-\d\d-\d\d)｜EPS（元）｜單一樣本/)?.[1];
      if(!date)throw Error("Single source date missing");
      for(const row of chart.matchAll(/<g data-eps-forecast-year="(20\d\d)">([\s\S]*?)<\/g>/g)){
        const values=[...row[2].matchAll(/<text[^>]*>([^<]+)<\/text>/g)].map(x=>x[1]);
        if(values.length!==2||values[0]!==row[1]+"F")throw Error("Malformed historical EPS row");
        out.push({year:Number(row[1]),group:"券商報告",basis:"single-historical",sampleCount:1,estimateDate:date,eps:numeric(values[1])});
      }
      if(!out.length)throw Error("Missing chart values");
    }
  }
  const keys=new Set(out.map(x=>x.year+"|"+x.group));
  if(keys.size!==out.length)throw Error("Duplicate forecast group");
  return out;
}
export function deriveSummary(pkg,html){
  const forecasts=extractForecasts(html);
  const quarters=(pkg.actuals??[]).filter(x=>/^20\d\dQ[1-4]$/.test(x.period)&&finite(x.eps)).sort((a,b)=>b.period.localeCompare(a.period));
  const actual=quarters[0]?{period:quarters[0].period,eps:quarters[0].eps}:null;
  const preferred=Number(pkg.asOfDate.slice(0,4))+1;
  const years=[...new Set(forecasts.map(x=>x.year))].sort((a,b)=>b-a);
  const headlineYear=years.includes(preferred)?preferred:(years[0]??null);
  const asPublished=pkg.asOfDate;
  // These are report-disclosed samples; never relabel as current consensus.
  return {actual,forecasts,headlineYear,asPublished};
}
// Existing publication projection: verify signature and exact immutable content, plus
// require the production import binding in the sync command. This is not a new release.
export function verifyPublishedSignature(envelope,pem){
  const pub=createPublicKey(pem);
  const der=pub.export({type:"spki",format:"der"});
  const id="ed25519-"+createHash("sha256").update(der).digest("hex").slice(0,16);
  const payload=envelope.payload;
  const bytes=Buffer.from(canonicalJson(payload),"utf8");
  const sig=Buffer.from(envelope.signature,"base64");
  if(envelope.algorithm!=="Ed25519"||envelope.schemaVersion!=="1.0.0"||envelope.keyId!==id||
    envelope.payloadHash!==sha256(canonicalJson(payload))||sig.length!==64||!verify(null,bytes,pub,sig)||
    payload.modelInvoked!==true||payload.findingCounts?.P0!==0||payload.findingCounts?.P1!==0||
    !["PASS","PASS_WITH_P2"].includes(payload.status)||payload.deterministicStatus!=="PASS")throw Error("Invalid published signature");
}
export async function loadSummary(root,slug,pem){
  assertSafeSlug(slug);
  const pkg=JSON.parse(await readFile(join(root,"research",slug,"research-package.json"),"utf8"));
  const envelope=JSON.parse(await readFile(join(root,"research",slug,"verification-certificate.json"),"utf8"));
  if(pem)verifyPublishedSignature(envelope,pem);
  const cert=envelope.payload;
  const html=await readFile(join(root,"public/research/reports",slug+".html"),"utf8");
  if(cert.slug!==slug||cert.reportHash!==sha256(html)||cert.packageHash!==sha256(pkg)||cert.reportVersion!==pkg.report.version||
     !["PASS","PASS_WITH_P2"].includes(cert.status)||cert.deterministicStatus!=="PASS")throw Error("Signed summary source does not match certificate");
  return {slug,reportId:pkg.report.id,companyId:pkg.company.id,version:pkg.report.version,packageHash:cert.packageHash,reportHash:cert.reportHash,summary:deriveSummary(pkg,html)};
}
