import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';
import {verifyEpsRecord,verifyEpsDataset} from './research-eps-lib.mjs';
import {assertPublicResearch} from './public-evidence-guard.mjs';
import {validateResearch} from './research-lib.mjs';
import {history} from './micron-history-precision.mjs';
import {buildReportViewModel,renderGeneratedReport} from './report-renderer.mjs';
const fixture=JSON.parse(await readFile(new URL('./fixtures/micron-public-issuer-facts.json',import.meta.url),'utf8'));
const p=structuredClone(fixture.researchPackage);
for(const [id,s] of Object.entries(history.sources))if(s.coveredPeriods.length)p.sources.push({id,url:s.url,provider:'Micron Technology, Inc.',title:'Official public fixture source',evidenceClass:'official',publishedDate:s.asOfDate,accessedDate:'2026-12-28',coveredPeriods:s.coveredPeriods,confidence:'high',notes:'Original SHA-256 '+s.sha256});
for(const [period,z] of Object.entries(history.periods)){
 const [ni,shares,eps]=z.values;const id='history-fixture-'+period.toLowerCase(),claimId=id+'-claim',f=z.financials;
 p.claims.push({id:claimId,text:'Public fact fixture',evidenceClass:'official',sourceIds:z.flowSources,inputClaimIds:[],method:'Official statement',confidence:'high'});
 p.actuals.push({id,period,fiscalYear:Number(period.slice(0,4)),...(period.includes('Q')?{quarter:Number(period.at(-1))}:{}),currency:'USD',scale:'million',evidenceClass:'official',sourceIds:z.flowSources,claimIds:[claimId],...f,grossMargin:f.grossProfit/f.revenue*100,operatingMargin:f.operatingIncome/f.revenue*100,netMargin:f.netIncome/f.revenue*100,eps,epsCalculation:{basis:'diluted',accountingBasis:'US GAAP consolidated',sourcePrecision:'micron-historical-rounded-millions-v1',numerator:{kind:'dilutedProfitForEPS',value:ni,currency:'USD',scale:'million',label:'US GAAP net income',sourceId:z.sourceId,location:z.numeratorLocation},denominator:{kind:'weightedAverageDilutedShares',value:shares,scale:'million',label:'Weighted diluted shares',sourceId:z.sourceId,location:z.denominatorLocation},roundingDecimals:2,roundingMode:'half-up'}});
}
const syntheticSections=Array.from({length:17},(_,i)=>({n:i+1,title:'Test section '+(i+1),body:'Test-only public fixture; not a research report.'}));
p.sections=syntheticSections.map(s=>({id:'preview-fixture-'+s.n,type:'summary',title:s.title,sortOrder:s.n,payloadRefs:['thesis'],showSources:false}));
p.dashboard.micronPrivatePreview={status:'NOT_REVIEWED',sections:syntheticSections,matrix:[1,2,3].map(x=>({scenario:'Synthetic '+x,eps:x,multiples:[2,3,4],illustrativePrices:[2*x,3*x,4*x]}))};
p.thesis.claimIds=p.claims.map(c=>c.id);p.asOfDate='2026-12-28';
const neg=p.actuals.find(x=>x.period==='2023Q1'),q4=p.actuals.find(x=>x.period==='2023Q4'),low=p.actuals.find(x=>x.period==='2024Q3');
const input={manifest:structuredClone(fixture.manifest),researchPackage:p,manifestSchema:JSON.parse(await readFile('research_system/schemas/research-manifest-v1.schema.json','utf8')),packageSchema:JSON.parse(await readFile('research_system/schemas/research-package-v1.schema.json','utf8'))};
test('full public actuals fixture 21/21, 17 quarters and 4 FY',()=>{assert.equal(verifyEpsDataset({records:p.actuals,sources:p.sources}).counts.pass,21);assert.equal(p.actuals.filter(r=>r.quarter).length,17);assert.equal(p.monthlyRevenue.length,0);assert.equal(verifyEpsRecord(neg,p.sources).status,'PASS');assert.equal(verifyEpsRecord(low,p.sources).status,'PASS');assert.equal(validateResearch(input).ok,true)});
for(const [name,mut] of [['alter EPS',r=>r.eps=-.19],['sign flip',r=>r.eps=.18],['wrong period',r=>r.period='2023Q2'],['wrong currency',r=>r.currency='TWD'],['wrong basis',r=>r.epsCalculation.accountingBasis='non-GAAP'],['wrong page',r=>r.epsCalculation.denominator.location='unverified'],['alter financial flow',r=>r.revenue+=1],['wrong source share',r=>r.epsCalculation.denominator.value+=1]])test(name,()=>{let r=structuredClone(neg);mut(r);assert.equal(verifyEpsRecord(r,p.sources).status,'FAIL')});
test('Q4 flows require annual and 9M source proofs',()=>{let r=structuredClone(q4);r.sourceIds=[r.epsCalculation.numerator.sourceId];assert.equal(verifyEpsRecord(r,p.sources).status,'FAIL')});
test('wrong source hash/date/url fails',()=>{for(const key of ['notes','publishedDate','url']){const s=structuredClone(p.sources);s.find(r=>r.id===neg.epsCalculation.numerator.sourceId)[key]='changed';assert.equal(verifyEpsRecord(neg,s).status,'FAIL')}});
test('unreviewed preview fails public release guard',()=>assert.throws(()=>assertPublicResearch(p),/unreviewed private preview/));
test('published preview fails domain validation',()=>{let i=structuredClone(input);i.researchPackage.report.status='published';assert.equal(validateResearch(i).ok,false)});
test('mu alias must retain draft-only preview; renderer has 17 pages and real chart data',()=>{let i=structuredClone(input);i.manifest.slug='mu';i.researchPackage.company.slug='mu';i.researchPackage.company.id='mu';i.researchPackage.report.slug='mu';assert.equal(validateResearch(i).ok,true);const profile={...fixture.profiles.profiles['full-research'],expectedPages:17};const html=renderGeneratedReport(buildReportViewModel(i.researchPackage,'full-research',profile));assert.equal((html.match(/<section class="page/g)||[]).length,17);assert.match(html,/Official fiscal-quarter revenue/);assert.match(html,/US GAAP diluted EPS/);delete i.researchPackage.dashboard.micronPrivatePreview;assert.equal(validateResearch(i).ok,false)});
test('structured US fiscal renderer is independent of private preview and uses explicit basis',async()=>{
 const i=structuredClone(input),q=i.researchPackage,d=(await import('./micron-history-precision.mjs')).micronDetails;
 delete q.dashboard.micronPrivatePreview;
 q.sources.push({id:d.source.id,url:d.source.url,provider:'Micron Technology, Inc.',title:'Public fixture remarks',evidenceClass:'official',publishedDate:d.source.publishedDate,accessedDate:'2026-12-28',coveredPeriods:['2027Q1'],confidence:'high',notes:'Original SHA '+d.source.sha256});
 // Synthetic schema/render test only. These counts and estimates are not real review receipts.
 q.dashboard.usFiscalResearch={scope:'US-GAAP-fiscal-quarters',brokerCoverage:{taskSources:5,independentlyReviewed:5,validBrokerReports:5,directReports:5,latestFinancialRelease:'2026-12-17'},cohorts:[{fiscalYear:2027,periodScope:'FY',currency:'USD',accountingBasis:'issuer-non-GAAP',shareBasis:'diluted',sampleCount:1,sampleDateFrom:'2026-12-18',sampleDateTo:'2026-12-18',median:null,descriptiveMedian:null,singleEstimate:100,min:100,max:100,strictComparable:true,interpretation:'single_broker_reference'}],issuerFacts:d.facts,sourceIds:['micron-fy27q1-issuer',d.source.id]};
 i.manifest.slug='mu';q.company.slug='mu';q.company.id='mu';q.report.slug='mu';
 assert.equal(validateResearch(i).ok,true,JSON.stringify(validateResearch(i).errors));assert.doesNotThrow(()=>assertPublicResearch(q));
 const profile={...fixture.profiles.profiles['full-research'],layout:'research-standard-v2',expectedPages:17};const html=renderGeneratedReport(buildReportViewModel(q,'full-research',profile));assert.equal((html.match(/<section class="page/g)||[]).length,17);assert.match(html,/EPS × P\/E/);assert.match(html,/400/);
 let a=structuredClone(i);a.researchPackage.dashboard.usFiscalResearch.brokerCoverage.independentlyReviewed=4;assert.equal(validateResearch(a).ok,false);
 a=structuredClone(i);a.researchPackage.dashboard.usFiscalResearch.issuerFacts.guidance.revenueLow++;assert.equal(validateResearch(a).ok,false);
 a=structuredClone(i);a.researchPackage.dashboard.usFiscalResearch.cohorts[0].median=100;assert.equal(validateResearch(a).ok,false);
 a=structuredClone(i);a.researchPackage.dashboard.usFiscalResearch.cohorts[0].shareBasis='unclear';assert.equal(validateResearch(a).ok,false);
 a=structuredClone(i);a.researchPackage.dashboard.micronPrivatePreview=structuredClone(p.dashboard.micronPrivatePreview);assert.throws(()=>assertPublicResearch(a.researchPackage));
});
