/** Objective content checks for a NEW signed candidate; not a model verdict.
 * Existing signed historical assets are untouched. No private source text is logged.
 */
import { assertPublicResearch, assertNoVerifierMaterial } from "./public-evidence-guard.mjs";
const internalProcess=/(?:整體獨立審查及發布驗收另行進行|券商來源獨立核對與匿名統計|只供驗證者驗證|待簽章才可發布)/u;
const restrictedReading=/(?:限|僅供|只供)\s*內部\s*(?:閱覽|閱讀|使用)|internal\s+use\s+only/iu;
const optical=/(?:光通訊|光電|雷射|光收發|光學|optical|photonics|laser|InP)/iu;
const nonOptical=/(?:無塵室|工程承攬|電力工程|cleanroom|construction|turnkey engineering|晶圓代工|foundry|銀行|bank|保險|insurance|食品|food|醫療服務|healthcare services)/iu;
const meaningful=x=>Array.isArray(x)?x.some(meaningful):x&&typeof x==="object"?Object.values(x).some(meaningful):typeof x==="string"?x.trim().length>0:Number.isFinite(x)||x===true;
const plain=s=>String(s??"").replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi," ").replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi," ").replace(/<!--[\s\S]*?-->/g," ").replace(/<[^>]*>/g," ").replace(/&nbsp;|&#160;/gi," ").replace(/&amp;/gi,"&").replace(/\s+/g," ").trim();
const textNum=x=>{const t=plain(x).replace(/,/g,"").trim();return /^-?\d+(?:\.\d+)?$/.test(t)?Number(t):NaN};
const close=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&(b===0?a===0:Math.abs(a-b)/Math.abs(b)<=.01+Number.EPSILON*8);
const tables=html=>[...String(html??"").matchAll(/<table\b([^>]*)>([\s\S]*?)<\/table>/gi)].map(m=>({attr:m[1],body:m[2]}));
const label=t=>/\baria-label\s*=\s*["']([^"']+)["']/i.exec(t.attr)?.[1];
const firstTh=t=>plain(/<th\b[^>]*>([\s\S]*?)<\/th>/i.exec(t.body)?.[1]);
const bodyRows=t=>[...( /<tbody\b[^>]*>([\s\S]*?)<\/tbody>/i.exec(t.body)?.[1]??"" ).matchAll(/<tr\b[^>]*>([\s\S]*?)<\/tr>/gi)].map(m=>[...m[1].matchAll(/<td\b[^>]*>([\s\S]*?)<\/td>/gi)].map(x=>x[1]));
export function checkSemanticQuality(pkg,html=null,{publicGuard=true}={}){
 const hardFindings=[],optionalFindings=[];
 const add=(code,severity,pointer,category,reason)=> (severity==="P0"||severity==="P1"?hardFindings:optionalFindings).push({code,severity,pointer,category,reason,verification:"DETERMINISTIC"});
 if(publicGuard){
   try{assertPublicResearch(pkg);if(html!=null)assertNoVerifierMaterial(html,"semantic quality output")}
   catch{add("PRIVATE_OR_UNAPPROVED_SOURCE","P0","/sources","privacy","Public source/privacy guard failed")}
 }
 const rendered=plain(html);
 const pkgText=JSON.stringify([pkg?.report,pkg?.thesis,pkg?.dashboard,pkg?.sections,pkg?.claims]);
 if(restrictedReading.test(pkgText)||restrictedReading.test(rendered))
   add("RESTRICTED_READING_LABEL","P0","/report","privacy","Restricted source/reading label exposed in candidate");
 if(internalProcess.test(pkgText)||internalProcess.test(rendered))
   add("INTERNAL_QA_PROCESS_TEXT","P1","/report","clarity","Private workflow language replaces public research content");
 // Empty canonical collections are not automatically empty rendered sections:
 // supported legacy renderers may use dashboard/claims instead (e.g. broker medians).
 // Invalid declared references are an objective error; empty data alone is optional.
 for(const [index,section] of (pkg?.sections??[]).entries()){
   const refs=section.payloadRefs;
   if(!meaningful(section.title)||!Array.isArray(refs)||refs.some(ref=>!Object.hasOwn(pkg,ref)))
     add("DECLARED_SECTION_INVALID","P1","/sections/"+index,"depth","Declared section title or bound reference invalid");
   else if(!refs.some(ref=>meaningful(pkg[ref]))){
     const alternate=(refs.includes("forecasts")&&["brokerStudy","anonymousBrokerEps","historicalBrokerEpsReference","brokerDerived"].some(k=>meaningful(pkg.dashboard?.[k])));
     if(!alternate)add("SECTION_PAYLOAD_UNCONFIRMED","P2","/sections/"+index,"depth","Declared collection empty; inspect generated section before calling it incomplete");
   }
 }
 if(html!=null){
   // Check generated main body, not headings/navigation/rail. An explicit no-data note
   // is meaningful; a visible blank main with no chart/table/illustration is a hard defect.
   const starts=[...String(html).matchAll(/<section\b[^>]*class=["'][^"']*\bpage\b[^"']*["'][^>]*data-page=["'](\d+)["'][^>]*>/gi)];
   for(const [i,m] of starts.entries()){
     const segment=String(html).slice(m.index,starts[i+1]?.index??String(html).length);
     const main=/<main\b[^>]*>([\s\S]*?)<\/main>/i.exec(segment);
     if(!main||(!plain(main[1])&&!/<(?:svg|canvas|img|table)\b/i.test(main[1])))
       add("VISIBLE_SECTION_EMPTY","P1","/renderedPages/"+m[1],"depth","Declared rendered page has no main content");
   }
   const desc=[pkg?.company?.industry,pkg?.company?.sector,pkg?.company?.description].map(x=>typeof x==="object"?JSON.stringify(x):String(x??"")).join(" ");
   if(/OPTICAL SIGNAL PATH/i.test(rendered)&&nonOptical.test(desc)&&!optical.test(desc))
     add("WRONG_INDUSTRY_TEMPLATE","P1","/company/description","fidelity","Optical signal chain contradicts disclosed non-optical industry");
   else if(/OPTICAL SIGNAL PATH/i.test(rendered)&&!optical.test(desc)&&!nonOptical.test(desc))
     add("INDUSTRY_TEMPLATE_UNCONFIRMED","P2","/company","depth","Optical template lacks a confirmed industry identity");
   const x=pkg?.dashboard?.brokerEpsSensitivity;
   if(pkg?.dashboard?.brokerStudy&&x&&Array.isArray(x.eps)&&Array.isArray(x.multiples)&&x.eps.length===3&&x.multiples.length===3){
      const ts=tables(html),range=ts.find(t=>label(t)==="EPS三情境"),matrix=ts.find(t=>label(t)==="EPS × P/E 九格");
      const year=String(x.year)+"F";
      if(!range||!matrix||!firstTh(range).includes(year)||!firstTh(matrix).includes(year))
        add("SCENARIO_PERIOD_MISMATCH","P1","/dashboard/brokerEpsSensitivity/year","fidelity","Expected forecast year missing or wrong in scenario/matrix");
      else{
       const a=bodyRows(range),b=bodyRows(matrix);
       if(a.length!==3||a.some((r,i)=>r.length<2||!close(textNum(r[1]),x.eps[i]))||
          b.length!==3||b.some((r,i)=>r.length!==4||x.multiples.some((m,j)=>!close(textNum(r[j+1]),x.eps[i]*m))))
          add("SCENARIO_VALUES_MISMATCH","P1","/dashboard/brokerEpsSensitivity","fidelity","Rendered same-basis sensitivity cells missing or differ by more than 1%");
      }
   }
 }
 return {schema:"semantic-quality-gate-v1",status:hardFindings.length?"BLOCKED":"PASS",hardFindings,optionalFindings,validatedHardCount:hardFindings.length};
}
export function assertSemanticQuality(pkg,html){
 const r=checkSemanticQuality(pkg,html);
 if(r.status==="BLOCKED")throw new Error("Semantic quality gate blocked: "+r.hardFindings.map(x=>x.code).join(","));
 return r;
}
