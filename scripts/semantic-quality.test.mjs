import test from "node:test";
import assert from "node:assert/strict";
import {checkSemanticQuality,assertSemanticQuality} from "./semantic-quality.mjs";
const base=()=>({company:{description:"無塵室工程承攬"},report:{summary:"官方實績"},thesis:{summary:"工程本業"},dashboard:{},
 sections:[{title:"研究摘要",payloadRefs:["thesis"]}],sources:[{id:"official",url:"https://mopsov.twse.com.tw/example",evidenceClass:"official"}],claims:[]});
const hard=(p,h=null)=>checkSemanticQuality(p,h,{publicGuard:false}).hardFindings.map(x=>x.code);
test("hard content defect only when objective evidence exists",()=>{
 const p=base();
 assert.deepEqual(hard(p,"<figure>OPTICAL SIGNAL PATH InP EPITAXY LASER MODULE</figure>"),["WRONG_INDUSTRY_TEMPLATE"]);
 assert.deepEqual(hard({...p,company:{description:"光通訊光學雷射"}},"<figure>OPTICAL SIGNAL PATH</figure>"),[]);
 const unknown=checkSemanticQuality({...p,company:{description:"未有分類"}},"<figure>OPTICAL SIGNAL PATH</figure>",{publicGuard:false});
 assert.equal(unknown.status,"PASS");assert.equal(unknown.optionalFindings[0].severity,"P2");
 assert.deepEqual(hard({...p,sections:[{title:"設備",payloadRefs:["capacity"]}],capacity:[]}),[]);
 const q=checkSemanticQuality({...p,sections:[{title:"設備",payloadRefs:["capacity"]}],capacity:[]},null,{publicGuard:false});
 assert.equal(q.optionalFindings[0].severity,"P2");
 assert.deepEqual(hard({...p,sections:[{title:"設備",payloadRefs:["nonexistent"]}]}),["DECLARED_SECTION_INVALID"]);
 assert.deepEqual(hard(p,'<section class="page slide" data-page="9"><header>Forecast</header><main></main></section>'),["VISIBLE_SECTION_EMPTY"]);
 assert.deepEqual(hard(p,'<section class="page slide" data-page="9"><header>Forecast</header><main>未有可核實預估</main></section>'),[]);
 assert.deepEqual(hard(p),[]); // absent optional equipment section is legitimate
 assert.deepEqual(hard({...p,report:{summary:"整體獨立審查及發布驗收另行進行"}}),["INTERNAL_QA_PROCESS_TEXT"]);
 assert.deepEqual(hard({...p,report:{summary:"部分稅額與歸母分攤未核實，已揭露"}}),[]);
 assert.deepEqual(hard({...p,report:{summary:"僅供內部閱覽"}}),["RESTRICTED_READING_LABEL"]);
 const bad={...p,sources:[{id:"secret",url:"https://drive.google.com/private",evidenceClass:"official"}]};
 assert.equal(checkSemanticQuality(bad).hardFindings[0].severity,"P0");
 assert.throws(()=>assertSemanticQuality(bad,"<main>test</main>"),/Semantic quality gate blocked/);
});
test("explicit forecast period and exact same-basis 3x3 calculation",()=>{
 const p={...base(),dashboard:{brokerStudy:{},brokerEpsSensitivity:{year:2027,eps:[10,20,30],multiples:[5,10,15]}}};
 const render=(year="2027F",delta=0,missing=false)=>{
  const row=(v,i)=>"<tr><td>Scenario</td><td>"+v+"</td><td>Reference</td></tr>";
  const grid=(v,i)=>"<tr><td>Scenario "+v+"</td>"+p.dashboard.brokerEpsSensitivity.multiples.map((m,j)=>"<td>"+(v*m+(i===0&&j===0?delta:0))+"</td>").join("")+"</tr>";
  return '<table aria-label="EPS三情境"><thead><tr><th>'+year+'</th></tr></thead><tbody>'+p.dashboard.brokerEpsSensitivity.eps.map(row).join("")+'</tbody></table>'+
  '<table aria-label="EPS × P/E 九格"><thead><tr><th>'+year+'</th></tr></thead><tbody>'+p.dashboard.brokerEpsSensitivity.eps.slice(0,missing?2:3).map(grid).join("")+'</tbody></table>';
 };
 assert.deepEqual(hard(p,render()),[]);
 assert.deepEqual(hard(p,render("2026F")),["SCENARIO_PERIOD_MISMATCH"]);
 assert.deepEqual(hard(p,render("2027F",.25)),[]); // 0.5%, within inclusive 1%
 assert.deepEqual(hard(p,render("2027F",1)),["SCENARIO_VALUES_MISMATCH"]);
 assert.deepEqual(hard(p,render("2027F",0,true)),["SCENARIO_VALUES_MISMATCH"]);
});
