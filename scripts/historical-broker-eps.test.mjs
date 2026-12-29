import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import test from 'node:test';
import {validateSlug,validateResearch,validateJsonSchema} from './research-lib.mjs';
import {assertPublicResearch,assertNoVerifierMaterial} from './public-evidence-guard.mjs';
import {renderHistoricalBrokerEpsReference,buildReportViewModel,renderGeneratedReport} from './report-renderer.mjs';
const load=async f=>JSON.parse(await fs.readFile(f,'utf8'));
const pkg=await load('research/lk-6139/research-package.json'), manifest=await load('research/lk-6139/manifest.json');
const profile=(await load('research/lk-6139/report-profiles.json')).profiles['full-research'];
const packageSchema=await load('research_system/schemas/research-package-v1.schema.json'),manifestSchema=await load('research_system/schemas/research-manifest-v1.schema.json');
function valid(candidate){return validateResearch({manifest,researchPackage:candidate,manifestSchema,packageSchema}).ok}
test('LK candidate exact official public sources and scoped L2',()=>{
 assertPublicResearch(pkg);assert.equal(valid(pkg),true);
 for(const s of pkg.sources.filter(x=>x.id.startsWith('lk-'))){
  for(const bad of [{...s,url:s.url+'?x=1'},{...s,url:s.url+'#p'},{...s,url:s.url.replace(/\.pdf$/,'-other.pdf')},{...s,id:'wrong'},{...s,evidenceClass:'third-party/broker'},{...s,visibility:'private'}])
    assert.throws(()=>assertPublicResearch({...pkg,sources:[bad]}),/blocked/);
 }
 const q=structuredClone(pkg);q.earningsQuality.periods.find(r=>r.period==='2026Q2').incomeTax+=1;assert.equal(valid(q),false);
 const q2=structuredClone(pkg);q2.earningsQuality.l2.verifiedPeriods.push('2026Q3');assert.equal(valid(q2),false);
 const q3=structuredClone(pkg);q3.earningsQuality.l2.unverifiedFields.pop();assert.equal(valid(q3),false);
});
test('historical single-source record has dated rows and no false aggregate',()=>{
 const x=structuredClone(pkg);x.dashboard.historicalBrokerEpsReference.asOf='2027-01-01';assert.equal(valid(x),false);
 const y=structuredClone(pkg);y.dashboard.historicalBrokerEpsReference.rows[0].eps=0;assert.equal(valid(y),false);
 const z=structuredClone(pkg);z.dashboard.historicalBrokerEpsReference.rows[1].eps=999;assert.equal(valid(z),false);
 const a=structuredClone(pkg);a.dashboard.anonymousBrokerEps={asOf:'2026-09-29',rows:[{fiscalYear:2027,group:'domestic',sampleCount:1,median:90.83}]};assert.equal(valid(a),false);
 const b=structuredClone(pkg);b.dashboard.historicalBrokerEpsReference.rows.push(b.dashboard.historicalBrokerEpsReference.rows[0]);assert.equal(valid(b),false);
});
test('actual reference renders chart, three scenarios and nine exact valuations',()=>{
 const {chart,range,matrix}=renderHistoricalBrokerEpsReference(pkg.dashboard.historicalBrokerEpsReference,pkg.dashboard.brokerEpsSensitivity);
 for(const v of ['62.18','90.83','110.62','2026-09-29','單一樣本'])assert.ok(chart.includes(v),v);
 for(const v of ['81.75','90.83','99.91'])assert.ok(range.includes(v),v);
 for(const v of ['654.00','899.25','1,144.50','726.64','999.13','1,271.62','799.28','1,099.01','1,398.74'])assert.ok(matrix.includes(v),v);
 const html=renderGeneratedReport(buildReportViewModel(pkg,'full-research',profile));
 for(const v of ['歷史單一券商 EPS 預估','EPS 假設情境與獲利觀察','EPS × 本益比情境矩陣','財報核實完整度：黃燈','1,398.74','data-eps-forecast-year="2028"'])assert.ok(html.includes(v),v);
});


test('Acter exact public issuer statement does not broaden the allowlist',()=>{
 const source={id:'acter-5536-acter-2025q3',url:'https://www.acter.com.tw/investors/financial-report/report/download/nZR/%E8%81%96%E6%9A%89114Q3_%E5%90%88%E4%BD%B5_%E5%AE%8C%E7%A8%BF%E8%B2%A1%E5%A0%B1.pdf',evidenceClass:'official'};
 const pkg={company:{slug:'acter-5536',ticker:'5536'},sources:[source]};assert.doesNotThrow(()=>assertPublicResearch(pkg));
 for(const mutate of [p=>p.company.ticker='5537',p=>p.company.slug='other',p=>p.sources[0].id='unapproved',p=>p.sources[0].url+='?other',p=>p.sources[0].visibility='private']){const bad=structuredClone(pkg);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}
});
test("Acter historical quarter statements and earnings announcements exact allowlist",()=>{
  {const source={"id": "acter-5536-acter-2024q1", "url": "https://www.acter.com.tw/investors/financial-report/report/download/9rx/%E8%81%96%E6%9A%89113Q1%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-%E7%94%A8%E5%8D%B0%E4%B8%8A%E5%82%B3%E7%89%88.pdf", "evidenceClass": "official"}; const good={company:{slug:"acter-5536",ticker:"5536"},sources:[source]}; assert.doesNotThrow(()=>assertPublicResearch(good)); for(const mutate of [p=>p.company.ticker="5537",p=>p.company.slug="other",p=>p.sources[0].id="unapproved",p=>p.sources[0].url+="?other",p=>p.sources[0].visibility="private",p=>p.sources[0].evidenceClass="third_party_fact"]){const bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}}
  {const source={"id": "acter-5536-acter-2024q2", "url": "https://www.acter.com.tw/investors/financial-report/report/download/0Rv/%E8%81%96%E6%9A%89113Q2%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-%E7%94%A8%E5%8D%B0.pdf", "evidenceClass": "official"}; const good={company:{slug:"acter-5536",ticker:"5536"},sources:[source]}; assert.doesNotThrow(()=>assertPublicResearch(good)); for(const mutate of [p=>p.company.ticker="5537",p=>p.company.slug="other",p=>p.sources[0].id="unapproved",p=>p.sources[0].url+="?other",p=>p.sources[0].visibility="private",p=>p.sources[0].evidenceClass="third_party_fact"]){const bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}}
  {const source={"id": "acter-5536-acter-2024q4-news", "url": "https://www.acter.com.tw/news/ojz", "evidenceClass": "official"}; const good={company:{slug:"acter-5536",ticker:"5536"},sources:[source]}; assert.doesNotThrow(()=>assertPublicResearch(good)); for(const mutate of [p=>p.company.ticker="5537",p=>p.company.slug="other",p=>p.sources[0].id="unapproved",p=>p.sources[0].url+="?other",p=>p.sources[0].visibility="private",p=>p.sources[0].evidenceClass="third_party_fact"]){const bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}}
  {const source={"id": "acter-5536-acter-2025q4-news", "url": "https://www.acter.com.tw/news/D8Y", "evidenceClass": "official"}; const good={company:{slug:"acter-5536",ticker:"5536"},sources:[source]}; assert.doesNotThrow(()=>assertPublicResearch(good)); for(const mutate of [p=>p.company.ticker="5537",p=>p.company.slug="other",p=>p.sources[0].id="unapproved",p=>p.sources[0].url+="?other",p=>p.sources[0].visibility="private",p=>p.sources[0].evidenceClass="third_party_fact"]){const bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}}
});

// Generic anonymous brokerage labels and source contracts, not private source identities.
test('reject internal-reading markers in package prose and rendered public metadata',()=>{
 for(const s of ['券商報告','內資券商預估','外資共識','官方資料尚未核實','券商原文不公開'])
   assert.doesNotThrow(()=>assertNoVerifierMaterial(s,'test'));
 const marker='僅供內部閱覽';
 const escaped=[...marker].map(c=>'\\u'+c.codePointAt(0).toString(16)).join('');
 const htmlEscaped=[...marker].map(c=>'&#'+c.codePointAt(0)+';').join('');
 for(const s of ['限內部閱覽',marker,'限供內部人員閱讀',escaped,htmlEscaped]){
   assert.throws(()=>assertNoVerifierMaterial(JSON.stringify({note:s}),'test'),/blocked/);
   assert.throws(()=>assertNoVerifierMaterial('<p>'+s+'</p>','test'),/blocked/);
 }
 const source={id:'public',url:'https://mops.twse.com.tw',evidenceClass:'official'};
 assert.throws(()=>assertPublicResearch({sources:[source],dashboard:{estimateNote:marker}}),/blocked/);
 const legacy={...{sources:[source]},dashboard:{brokerReview:[{period:'2026 Q1',reports:['某研究機構的非結構化意見']}]}};
 assert.throws(()=>assertPublicResearch(legacy),/anonymous source migration/);
});

// Exact public issuer URLs, not general domain allowlists.
test("Restoration issuer sources are scoped to identity and exact document URL",()=>{
  for(const [id,url] of [["113Q4", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q4.pdf"], ["114Q4", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q4.pdf"], ["115Q1", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q1.pdf"], ["115Q2", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q2.pdf"], ["115Q3", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q3.pdf"], ["ks-month", "https://www.kinsus.com.tw/zh-tw/annual/monthly_revenue"], ["ks-expansion", "https://www.kinsus.com.tw/zh-tw/news/newsroom/detail/news_category1/news_20261118"], ["ks-nvidia", "https://blogs.nvidia.com.tw/blog/nvidia-expands-commitments-with-supply-chain-partners-to-support-ai-infrastructure-buildout/"]]){
    const good={company:{slug:"kinsus-3189",ticker:"3189"},sources:[{id,url,evidenceClass:"official"}]};
    assert.doesNotThrow(()=>assertPublicResearch(good));
    for(const mutate of [p=>p.company.slug="other",p=>p.company.ticker="9999",p=>p.sources[0].id="other",p=>p.sources[0].url+="?different",p=>p.sources[0].evidenceClass="third_party_fact",p=>p.sources[0].visibility="private"]){const bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}
  }
  for(const [id,url] of [["npc-src-company-profile", "https://www.nanyapcb.com.tw/nypcb/Chinese/AboutNanYaPCB/CompanyProfile/Company"], ["npc-src-company-ir", "https://www.nanyapcb.com.tw/nypcb/Chinese/InvestorRelations/FinancialReports"], ["npc-src-annual-2025", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/114Q4.pdf"], ["npc-src-annual-2024", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/113Q4.pdf"], ["npc-src-q1-2026", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/115Q1.pdf"], ["npc-src-q2-2026", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/115Q2.pdf"], ["npc-src-q3-2026", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/115Q3.pdf"], ["npc-src-ir-presentation-2026h1", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/NYPCBCH20260506.pdf"], ["npc-nov-forum", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/NYPCBCH20261126.pdf"]]){
    const good={company:{slug:"nanya-pcb-8046",ticker:"8046"},sources:[{id,url,evidenceClass:"official"}]};
    assert.doesNotThrow(()=>assertPublicResearch(good));
    for(const mutate of [p=>p.company.slug="other",p=>p.company.ticker="9999",p=>p.sources[0].id="other",p=>p.sources[0].url+="?different",p=>p.sources[0].evidenceClass="third_party_fact",p=>p.sources[0].visibility="private"]){const bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}
  }
});

test("Exact historical issuer quarter evidence 3189",()=>{
  for(const [id,url] of [["kinsus-3189-official-2025q1", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q1.pdf"], ["kinsus-3189-official-2025q2", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q2.pdf"], ["kinsus-3189-official-2025q3", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q3.pdf"], ["kinsus-3189-official-2024q1", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q1.pdf"], ["kinsus-3189-official-2024q2", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q2.pdf"], ["kinsus-3189-official-2024q3", "https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q3.pdf"]]){
    const good={company:{slug:"kinsus-3189",ticker:"3189"},sources:[{id,url,evidenceClass:"official"}]};
    assert.doesNotThrow(()=>assertPublicResearch(good));for(const mutate of [p=>p.company.slug="other",p=>p.company.ticker="9999",p=>p.sources[0].id="other",p=>p.sources[0].url+="?altered",p=>p.sources[0].evidenceClass="third_party_fact",p=>p.sources[0].visibility="private"]){const bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}
  }
});

test("Exact historical issuer quarter evidence 8046",()=>{
  for(const [id,url] of [["nanya-pcb-8046-official-2025q3", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/114Q3.pdf"], ["nanya-pcb-8046-official-2025q2", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/114Q2.pdf"], ["nanya-pcb-8046-official-2025q1", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/114Q1.pdf"], ["nanya-pcb-8046-official-2024q3", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/113Q3.pdf"], ["nanya-pcb-8046-official-2024q2", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/113Q2.pdf"], ["nanya-pcb-8046-official-2024q1", "https://www.nanyapcb.com.tw/nypcb/images/InvestorRelations/FinancialReport/113Q1.pdf"]]){
    const good={company:{slug:"nanya-pcb-8046",ticker:"8046"},sources:[{id,url,evidenceClass:"official"}]};
    assert.doesNotThrow(()=>assertPublicResearch(good));for(const mutate of [p=>p.company.slug="other",p=>p.company.ticker="9999",p=>p.sources[0].id="other",p=>p.sources[0].url+="?altered",p=>p.sources[0].evidenceClass="third_party_fact",p=>p.sources[0].visibility="private"]){const bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}
  }
});

// Exact normal namespaced Kinsus profile, not a domain-wide exception.
test("Kinsus formal issuer profile aliases are scoped",()=>{for(const [id,url] of [["kinsus-3189-official-2024fy","https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/113/113Q4.pdf"],["kinsus-3189-official-2025fy","https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/114/114Q4.pdf"],["kinsus-3189-official-2026q1","https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q1.pdf"],["kinsus-3189-official-2026q2","https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q2.pdf"],["kinsus-3189-official-2026q3","https://www.kinsus.com.tw/upload/media/ir/financial-information/financial-report/115/115Q3.pdf"]]){const good={company:{slug:"kinsus-3189",ticker:"3189"},sources:[{id,url,evidenceClass:"official"}]};assert.doesNotThrow(()=>assertPublicResearch(good));for(const mutate of [p=>p.company.slug="other",p=>p.company.ticker="9999",p=>p.sources[0].id="other",p=>p.sources[0].url+="?other",p=>p.sources[0].evidenceClass="third_party_fact",p=>p.sources[0].visibility="private"]){const bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}}});

// Exact normal Nanya issuer aliases; preserve other companies and private sources.
test("Nanya formal issuer profile aliases are scoped",()=>{for(const [id,url] of [["nanya-1303-2023q3-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20231214161226321.pdf"],["nanya-1303-2023fy-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20240326103928752.pdf"],["nanya-1303-2023q2-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20230823172417860.pdf"],["nanya-1303-2023q1-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20230626134454162.pdf"],["nanya-1303-2024q3-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20241210145339296.pdf"],["nanya-1303-2024fy-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20250328112718932.pdf"],["nanya-1303-2024q2-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20240815092038145.pdf"],["nanya-1303-2024q1-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20240603091157369.pdf"],["nanya-1303-2025q3-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20251209084901877.pdf"],["nanya-1303-2025fy-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20260313154410477.pdf"],["nanya-1303-2025q2-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20250821103545936.pdf"],["nanya-1303-2025q1-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20250619173841556.pdf"],["nanya-1303-2026q3-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20261210164521772.pdf"],["nanya-1303-2026q2-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20260814172944001.pdf"],["nanya-1303-2026q1-consolidated","https://www.npc.com.tw/npcfile/public/report/finreport/20260520103455482.pdf"],["nanya-1303-monthly-issuer-2023","https://www.npc.com.tw/j2npc/zhtw/investor/Monthly%20Revenue?yr=2023"]]){const good={company:{slug:"nanya-1303",ticker:"1303"},sources:[{id,url,evidenceClass:"official"}]};assert.doesNotThrow(()=>assertPublicResearch(good));for(const mutate of [p=>p.company.slug="other",p=>p.company.ticker="9999",p=>p.sources[0].id="other",p=>p.sources[0].url+="&other=1",p=>p.sources[0].evidenceClass="third_party_fact",p=>p.sources[0].visibility="private"]){const bad=structuredClone(good);mutate(bad);assert.throws(()=>assertPublicResearch(bad),/blocked/);}}});
