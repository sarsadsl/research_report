import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';
import {loadResearch,validateResearch} from './research-lib.mjs';
import {verifyEpsRecord} from './research-eps-lib.mjs';
import {assertPublicResearch} from './public-evidence-guard.mjs';
import {buildReportViewModel,renderGeneratedReport,validateReportProfiles} from './report-renderer.mjs';
const fixture=JSON.parse(await readFile(new URL('./fixtures/micron-public-issuer-facts.json',import.meta.url),'utf8')); const input={...fixture,manifestSchema:JSON.parse(await readFile('research_system/schemas/research-manifest-v1.schema.json','utf8')),packageSchema:JSON.parse(await readFile('research_system/schemas/research-package-v1.schema.json','utf8'))}; const p=input.researchPackage;const actual=p.actuals.find(r=>r.period==='2027Q1');
test('source-bound USD rounded-million fixture preserves official 41.19',()=>{
 const r=verifyEpsRecord(actual,p.sources);assert.equal(r.status,'PASS');assert.equal(r.roundedEps,41.20);assert.equal(r.reportedEps,41.19);assert.equal(validateResearch(input).ok,true);
});
for(const [label,change] of [
 ['ordinary strict mode',r=>delete r.epsCalculation.sourcePrecision],['alter official EPS',r=>r.eps=41.20],['change source numerator',r=>r.epsCalculation.numerator.value=47212],['change fiscal quarter',r=>r.period='2026Q2'],['wrong currency',r=>r.currency='TWD'],['mixed GAAP basis',r=>r.epsCalculation.accountingBasis='non-GAAP'],['wrong share type',r=>r.epsCalculation.denominator.kind='weightedAverageOrdinaryShares']
])test(`fail closed: ${label}`,()=>{const r=structuredClone(actual);change(r);assert.equal(verifyEpsRecord(r,p.sources).status,'FAIL')});
test('wrong original hash fails precision exception',()=>{const ss=structuredClone(p.sources);ss[0].notes='wrong hash';assert.equal(verifyEpsRecord(actual,ss).status,'FAIL')});
test('official source guard allows only exact MU link and no verifier-only source',()=>{assert.doesNotThrow(()=>assertPublicResearch(p));for(const f of [q=>q.sources[0].url+='?new',q=>q.company.slug='not-mu',q=>q.sources[0].evidenceClass='third_party_fact']){const q=structuredClone(p);f(q);assert.throws(()=>assertPublicResearch(q))}});
test('monthly gap remains blocking for legacy TW issuer',async()=>{const r=await loadResearch('uis-2404');r.researchPackage.monthlyRevenue=[];r.researchPackage.dashboard.monthlyRevenue=null;r.researchPackage.dashboard.quarterlyRevenue=p.dashboard.quarterlyRevenue;assert.equal(validateResearch(r).ok,false)});
test('quarterly report renders actual fiscal quarter dots, data gaps; no invented monthly values',async()=>{const doc=fixture.profiles;assert.equal(validateReportProfiles(doc),true);const html=renderGeneratedReport(buildReportViewModel(p,'full-research',doc.profiles['full-research']));assert.match(html,/FY2027 Q1/);assert.match(html,/FY2026 Q4/);assert.match(html,/FY2026 Q1/);assert.doesNotMatch(html,/FY2026 Q2|FY2026 Q3/);assert.match(html,/未取得官方逐月營收/);assert.match(html,/41\.19/)});