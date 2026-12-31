import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { buildReportViewModel, injectFullReportMetadata, ACTER_CROSS_TABLE_DISCLOSURE_NOTE, officialCrossTableDisclosure, monthlyAnnotation, monthlyHistoryChart, renderGeneratedReport, validateReportProfiles } from "./report-renderer.mjs";

test("monthly annotation distinguishes a pullback from consecutive research highs", () => {
  const vm = revenues => ({ monthlyRevenue: revenues.map((revenue,index) => ({year:2026,month:7+index,revenue})) });
  assert.match(monthlyAnnotation(vm([449.435,495.1,424.843])), /9 月較 8 月回落/);
  assert.match(monthlyAnnotation(vm([1008.644,1056.242,1104.081])), /8–9 月連續創高/);
  assert.doesNotMatch(monthlyAnnotation(vm([500,400,600])), /連續創高/);
});

const load = async () => {
  const [pkg, profiles] = await Promise.all([
    readFile("research/vpec-2455/research-package.json", "utf8").then(JSON.parse),
    readFile("research/vpec-2455/report-profiles.json", "utf8").then(JSON.parse),
  ]);
  return { pkg, profiles };
};

test("experiment profile builds ranking and two standalone pages", async () => {
  const {pkg,profiles}=await load();
  const vm=buildReportViewModel(pkg,"experiment-summary",profiles.profiles["experiment-summary"]);
  assert.equal(vm.ranking.length,pkg.signalSnapshots.length);
  assert.ok(vm.ranking.every((row,index)=>index===0||vm.ranking[index-1].score>=row.score));
  const html=renderGeneratedReport(vm);
  assert.equal((html.match(/<section class="page/g)||[]).length,2);
  assert.match(html,/id="research-report-payload"/);
  assert.match(html,/window\.__researchLayout/);
  assert.doesNotMatch(html,/\bfetch\s*\(/);
});

test("report profiles reject unsafe output paths", async()=>{
  const {profiles}=await load();
  const invalid=structuredClone(profiles);
  invalid.profiles["experiment-summary"].output="../outside.html";
  assert.throws(()=>validateReportProfiles(invalid),/invalid output path/);
});

test("VPEC full report publishes the research standard layout", async () => {
  const {profiles}=await load();
  const profile=profiles.profiles["full-research"];
  assert.equal(profile.kind,"generated");
  assert.equal(profile.layout,"research-standard-v2");
  assert.equal(profile.output,"public/research/reports/vpec-2455.html");
  assert.equal(profile.expectedPages,14);
  assert.deepEqual(profile.sections,["package-sections"]);
  assert.equal(validateReportProfiles(profiles),true);
});

test("materialized VPEC full report uses the public template", async () => {
  const html=await readFile("public/research/reports/vpec-2455.html","utf8");
  assert.equal((html.match(/<section class="page slide/g)||[]).length,14);
  assert.match(html,/已實現財務表現/);
  assert.match(html,/EVIDENCE RAIL/);
  assert.match(html,/id="zoom-range"/);
  assert.match(html,/"profileName":"full-research"/);
});

test("materialized VPEC original report preserves the baseline reader and page design", async () => {
  const html=await readFile("public/research/reports/vpec-2455-original.html","utf8");
  assert.equal((html.match(/<div class="slide" data-page=/g)||[]).length,8);
  assert.match(html,/<title>全新光電 2455 TT｜互動式分頁研究報告<\/title>/);
  assert.match(html,/id="v7-safe-pagination-style"/);
  assert.match(html,/id="v7-safe-pagination-script"/);
  assert.match(html,/"expectedPages":14/);
  assert.match(html,/"profileName":"full-research-original"/);
  assert.doesNotMatch(html,/EVIDENCE RAIL/);
});

test("VPEC template comparison uses the same generated public format as STL", async () => {
  const {pkg,profiles}=await load();
  const profile=profiles.profiles["template-comparison"];
  const html=renderGeneratedReport(buildReportViewModel(pkg,"template-comparison",profile));
  assert.equal(profile.output,"public/research/reports/vpec-2455-template.html");
  assert.equal(profile.expectedPages,14);
  assert.equal((html.match(/<section class="page slide/g)||[]).length,14);
  assert.match(html,/已實現財務表現/);
  assert.match(html,/月營收動能/);
  assert.match(html,/產品組合與分部結構/);
  assert.match(html,/獲利結構與營運槓桿/);
  assert.match(html,/class="margin-bar gross/);
  assert.match(html,/class="margin-bar operating/);
  assert.match(html,/class="margin-bar net/);
  assert.match(html,/class="chart-legend"/);
  assert.match(html,/--paper:#F4F0E7/);
  assert.match(html,/--navy:#244D70/);
  assert.match(html,/--type-body:10\.5px/);
  assert.match(html,/--type-mobile-body:15px/);
  assert.match(html,/--type-mobile-table:13px/);
  assert.doesNotMatch(html,/#5b4bc4|#9c89ef/);
  assert.match(html,/情境、敏感度與判讀邏輯/);
  assert.match(html,/悲觀／基準／樂觀/);
  assert.match(html,/悲觀到樂觀/);
  assert.match(html,/<td>樂觀<\/td>/);
  assert.match(html,/<td>基準<\/td>/);
  assert.match(html,/<td>悲觀<\/td>/);
  assert.match(html,/>ACTUAL<\/span>/);
  assert.match(html,/>EST\.<\/span>/);
  assert.match(html,/>CONSENSUS<\/span>/);
  assert.match(html,/>INFERENCE<\/span>/);
  assert.match(html,/class="investment-signal signal-green"/);
  assert.match(html,/class="thesis-chain"/);
  assert.match(html,/class="thesis-chain-track"/);
  assert.doesNotMatch(html,/<i aria-hidden="true">→<\/i>/);
  assert.match(html,/class="technical-sketch-track"/);
  assert.match(html,/CAPACITY REALIZATION PATH/);
  assert.doesNotMatch(html,/<svg viewBox="0 0 420 92"/);
  assert.match(html,/grid-template-columns:minmax\(44px,78px\) minmax\(0,1fr\)/);
  assert.match(html,/box-shadow:inset 0 0 0 1px/);
  assert.match(html,/class="back-to-library" href="\/research"/);
  assert.match(html,/aria-label="回到研究報告列表"/);
  assert.match(html,/class="chapter-rail"/);
  assert.match(html,/class="nav-progress"/);
  assert.match(html,/EVIDENCE RAIL/);
  assert.match(html,/id="zoom-range"/);
  assert.match(html,/type="range" min="50" max="150" step="1"/);
  assert.match(html,/aria-label="報告縮放比例"/);
  assert.doesNotMatch(html,/data-z="\.75"|data-z="1\.25"/);
  assert.match(html,/addEventListener\('input'/);
  assert.match(html,/stage\.scrollTop=0;stage\.scrollLeft=0;scrollTo/);
  assert.match(html,/\.zoom-label,\.zoom-range,\.zoom-value\{display:none\}/);
  assert.match(html,/class="conclusion-page"/);
  assert.match(html,/data-title="研究結論"/);
  assert.match(html,/<h2>核心結論<\/h2>/);
  assert.match(html,/class="decision-conclusion"/);
  assert.match(html,/class="decision-context"/);
  assert.doesNotMatch(html,/研究結論與下階段驗證/);
  assert.match(html,/支持目前判斷的證據/);
  assert.match(html,/下階段先看這三件事/);
  assert.equal((html.match(/優先 [123]/g)||[]).length,3);
  assert.match(html,/class="source-page"/);
  assert.match(html,/下一輪需要補強的公開證據/);
  assert.equal((html.match(/Evidence 0[123]/g)||[]).length,3);
  assert.match(html,/公開與排除原則/);
  assert.match(html,/class="page-inner no-rail-page"/);
  assert.match(html,/let active=0,zoom='fit'/);
  assert.match(html,/type="range" min="50" max="150" step="1" value="100"/);
  assert.match(html,/>FIT<\/output>/);
  assert.match(html,/const fitScale=\(\)=>Math\.max\(0\.1,Math\.min\(/);
  assert.match(html,/Math\.max\(50,Math\.min\(150,n\*100\)\)/);
  assert.match(html,/range\.value=String\(percent\)/);
  assert.match(html,/range\.setAttribute\('value',String\(percent\)\)/);
  assert.match(html,/range\.setAttribute\('aria-valuenow',String\(percent\)\)/);
  assert.match(html,/range\.setAttribute\('aria-valuetext',label\)/);
  assert.match(html,/data-z="fit" class="fit-button active" aria-pressed="true"/);
  assert.match(html,/if\(e\.key==='Home'\)/);
  assert.match(html,/@media\(max-width:767px\)/);
  assert.match(html,/addEventListener\('resize',scale\)/);
  assert.match(html,/"profileName":"template-comparison"/);
});

test("STL full report shares the dense v2 research layout", async () => {
  const [pkg,profiles]=await Promise.all([
    readFile("research/stl-4931/research-package.json","utf8").then(JSON.parse),
    readFile("research/stl-4931/report-profiles.json","utf8").then(JSON.parse),
  ]);
  const profile=profiles.profiles["full-research"];
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profile));
  assert.equal(profile.layout,"research-standard-v2");
  assert.equal(profile.expectedPages,14);
  assert.equal((html.match(/<section class="page slide/g)||[]).length,14);
  assert.match(html,/BBU/);
  assert.match(html,/應收與存貨快速增加/);
  assert.match(html,new RegExp(`${pkg.sources.length} 筆來源`));
  assert.match(html,/未公開的本土／外資研究機構、法人或客戶資訊不納入公開報告/);
});

test("Jingu risk page keeps current thesis distinct from the core conclusion", async () => {
  const [pkg,profiles]=await Promise.all([
    readFile("research/jingu-8358/research-package.json","utf8").then(JSON.parse),
    readFile("research/jingu-8358/report-profiles.json","utf8").then(JSON.parse),
  ]);
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profiles.profiles["full-research"]));
  const current=html.match(/<div class="current-thesis"><em>CURRENT THESIS<\/em><p>(.*?)<\/p><\/div>/)?.[1];
  const conclusion=html.match(/<p class="decision-conclusion">(.*?)<\/p>/)?.[1];
  assert.equal(current,pkg.dashboard.currentThesis);
  assert.equal(conclusion,pkg.dashboard.conclusion);
  assert.notEqual(current,conclusion);
});

test("EQ-01 full report displays normalized EPS and uses a distinct L2 page",async()=>{
  const {pkg,profiles}=await load();
  const sourceId=pkg.sources[0].id;
  pkg.earningsQuality={
    standard:"EQ-01-v1",reviewStatus:"PASS",reviewer:"Test",reviewedAt:"2026-11-13",
    coverageNote:"Synthetic test sample",qualitativeFlags:["cross_holding"],
    periods:[{
      id:"q1",period:"2026Q3",periodType:"quarter",currency:"TWD",scale:"million",
      revenue:200,operatingIncome:80,nonOperatingNet:20,pretaxIncome:100,incomeTax:18,netIncomeAttributable:82,
      reportedEps:1,normalizedEps:0.8,weightedAverageShares:82,shareholdersEquity:500,
      adjustments:[{id:"mark",category:"FVPL",realization:"unrealized",pretaxAmount:20,epsImpact:0.2,
        equityImpact:30,method:"After-tax look-through",sourceIds:[sourceId],notes:"Test only"}],
      sourceIds:[sourceId],normalizationNote:"Test only"
    }],
    l2:{status:"PASS",summary:"Cross-holding look-through completed",sourceIds:[sourceId]},
    valuation:{epsBasis:"normalized",doubleCountChecked:true,notes:"No duplicate deduction"},
    notes:"Synthetic renderer regression"
  };
  const profile={...profiles.profiles["full-research"],expectedPages:16};
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profile));
  assert.equal((html.match(/<section class="page slide/g)||[]).length,16);
  assert.match(html,/業外收入警報 🚨｜獲利品質檢查/);
  assert.match(html,/業外收入警報 🚨｜投資收益從哪裡來？/);
  assert.match(html,/財報每股盈餘/);
  assert.match(html,/扣除特殊收益後的 EPS/);
  assert.match(html,/After-tax look-through/);
  assert.match(html,/Cross-holding look-through completed/);
  assert.match(html,/EVIDENCE RAIL/);
  const readerHtml=html.replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi,"");
  assert.doesNotMatch(readerHtml,/EQ-01|NON_OPERATING_SHARE|UNREALIZED_SHARE|QUALITATIVE|L[12] TRACE|L[12] SCREEN/);
  assert.match(readerHtml,/關聯企業持有本公司股票/);
  assert.match(readerHtml,/業外損益占稅前獲利比重偏高/);
  assert.match(readerHtml,/部分細項仍待核對|主要項目已完成核對/);
});
test("EQ-01 L1 below threshold keeps existing 14-page profile",async()=>{
  const {pkg,profiles}=await load();
  pkg.earningsQuality={
    reviewStatus:"PASS",reviewer:"QA",reviewedAt:"2026-11-13",coverageNote:"Synthetic L1",notes:"",
    qualitativeFlags:[],periods:[{period:"2026Q3",periodType:"quarter",reportedEps:1,normalizedEps:1,
      pretaxIncome:100,nonOperatingNet:5,adjustments:[]}],
    l2:{status:"NOT_RUN",summary:"",sourceIds:[]},valuation:{epsBasis:"normalized",doubleCountChecked:true,notes:"L1"}
  };
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profiles.profiles["full-research"]));
  assert.equal((html.match(/<section class="page slide/g)||[]).length,14);
  assert.match(html,/業外損益檢查/);
});

test("UMC v1.1.1 report aligns 2028 base revenue and CAPEX downside disclosure",async()=>{
  const [pkg,profiles]=await Promise.all([
    readFile("research/umc-2303/research-package.json","utf8").then(JSON.parse),
    readFile("research/umc-2303/report-profiles.json","utf8").then(JSON.parse)
  ]);
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profiles.profiles["full-research"]));
  const base=pkg.forecasts.find(row=>row.fiscalYear===2028 && row.scenario==="consensus");
  assert.equal(pkg.report.version,"1.1.1");
  assert.equal(base.revenue,375000);
  assert.equal(base.eps,6.7);
  assert.match(html,/375,000\.0/);
  const range=html.match(/<section class="sensitivity-table">[\s\S]*?<\/section>/)?.[0]??"";
  assert.equal((range.match(/毛利率區間/g)||[]).length,1);
  assert.match(html,/追加資本預算｜折舊與每股盈餘壓力測試/);
  assert.match(html,/全年折舊（億元）/);
  assert.match(html,/2028年底/);
  assert.match(html,/台南 eDTC/);
  assert.match(html,/12,460\.655/);
  assert.match(html,/第一金/);
  assert.match(html,/宏遠/);
  assert.ok(pkg.capacity.some(row=>row.deltaUnits===18000));
  assert.ok(pkg.capacity.some(row=>row.deltaUnits===22000));
  assert.ok(pkg.capacity.some(row=>row.deltaUnits===20000));
  assert.equal((html.match(/<section class="page slide/g)||[]).length,16);
});

test("baseline profiles fail closed without canonical source metadata", async()=>{
  const {profiles}=await load();
  const invalid=structuredClone(profiles);
  delete invalid.profiles["full-research-original"].canonical;
  assert.throws(()=>validateReportProfiles(invalid),/baseline canonical sources are required/);
});

test("report profiles allow ignored local draft outputs", async()=>{
  const {profiles}=await load();
  const draft=structuredClone(profiles);
  draft.profiles["full-research"].output=".research-drafts/reports/fixture-9001.html";
  assert.equal(validateReportProfiles(draft),true);
});

test("a synthetic second company supports different KPI, years and sections",async()=>{
  const {pkg}=await load();
  const second=structuredClone(pkg);
  second.company={...second.company,id:"fixture-9001",ticker:"9001",market:"TEST",name:"合成製造測試公司",slug:"fixture-9001"};
  second.report={...second.report,id:"fixture-report",slug:"fixture-9001",title:"合成製造測試報告",status:"draft",version:"fixture-1",publishedAt:undefined};
  second.dashboard={...second.dashboard,forecastScenario:"consensus",headlineForecastYears:[2027],focusMetric:{field:"grossMargin",label:"毛利率"}};
  second.sections=[
    {...second.sections[0],id:"fixture-summary",sortOrder:1},
    {id:"fixture-kpi",type:"kpi-grid",title:"製造 KPI",sortOrder:2,payloadRefs:["actuals","forecasts"],showSources:true},
    {...second.sections[4],id:"fixture-scenarios",sortOrder:3},
    {...second.sections[6],id:"fixture-signals",sortOrder:4},
    {...second.sections[8],id:"fixture-sources",sortOrder:5},
    {...second.sections[9],id:"fixture-conclusion",sortOrder:6},
  ];
  const profile={kind:"generated",output:"public/research/reports/fixture-9001.html",sections:["package-sections"]};
  const html=renderGeneratedReport(buildReportViewModel(second,"full-research",profile));
  assert.equal((html.match(/<section class="page/g)||[]).length,6);
  assert.match(html,/合成製造測試公司/);assert.match(html,/毛利率/);
  assert.doesNotMatch(html,/<th>毛利率<\/th>[\s\S]*<th>毛利率<\/th>/);
});

test("Gogolook uses the shared 14 chapter template without optical or factory assumptions",async()=>{
  const pkg=JSON.parse(await readFile("research/gogolook-6902/research-package.json","utf8"));
  const profiles=JSON.parse(await readFile("research/gogolook-6902/report-profiles.json","utf8"));
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profiles.profiles["full-research"]));
  const markup=html.split('<script id="research-report-payload"')[0];
  assert.equal((html.match(/<section class="page slide/g)||[]).length,14);
  assert.match(markup,/TRUST SERVICE PATH/);
  assert.match(markup,/CAPABILITY TO MONETIZATION/);
  assert.doesNotMatch(markup,/OPTICAL SIGNAL PATH|MASS PROD\.|MOCVD/);
  assert.match(markup,/合作涵蓋人數 ≠ 付費人數/);
  assert.match(markup,/基準假設：H1 營收 612\.824/);
  assert.match(markup,/3,600 萬股/);
  assert.match(markup,/CURRENT INVESTMENT SIGNAL/);
  assert.match(markup,/黃燈/);
  assert.match(markup,/INFERENCE/);
  assert.match(markup,/ACTUAL/);
  assert.doesNotMatch(html,/Strong Buy|群益|宏遠|tc\.chen|codex-remote-attachments/);
});

test("Gogolook official EPS and revenue reconciliation retain their original basis",async()=>{
  const pkg=JSON.parse(await readFile("research/gogolook-6902/research-package.json","utf8"));
  assert.deepEqual(pkg.actuals.map(r=>r.eps),[1.58,1.64,1.69,1.69]);
  assert.equal(pkg.monthlyRevenue.length,10);
  assert.equal(Math.round(pkg.monthlyRevenue.reduce((sum,r)=>sum+r.revenue,0)*1000),1063281);
  assert.equal(Math.round(pkg.segments.reduce((sum,r)=>sum+r.revenue,0)*1000),309716);
  assert.equal(pkg.segments.find(r=>r.id==='gogo-mix-interest').revenue,28.819);
  assert.equal(pkg.actuals.some(r=>r.period==='2026Q3'),true);
  assert.match(pkg.dashboard.estimateNote,/差 1 仟元/);
  assert.ok(pkg.forecasts.every(r=>r.evidenceClass==='research_inference'));
  assert.ok(pkg.sources.every(r=>/^https:\/\//.test(r.url)));
});

test("Gogolook scenarios recalculate from disclosed public-model assumptions",async()=>{
  const pkg=JSON.parse(await readFile("research/gogolook-6902/research-package.json","utf8"));
  const round=(n,d)=>Number(n.toFixed(d));
  for(const [scenario,q4avg,gm,opex,tax,growth,gm27,opgrowth] of [
    ['bear',108,88,465,.10,.10,87.5,.12],['base',118,89,455,.08,.20,89,.08],['bull',130,90,450,.05,.30,90,.08],
  ]){
    const y26=pkg.forecasts.find(r=>r.fiscalYear===2026&&r.scenario===scenario);
    const y27=pkg.forecasts.find(r=>r.fiscalYear===2027&&r.scenario===scenario);
    const h2=335.603+q4avg*3,revenue=612.824+h2,ni=117.627+(h2*gm/100-opex)*(1-tax);
    assert.equal(y26.revenue,round(revenue,3));
    assert.equal(y26.netIncome,round(ni,3));
    assert.equal(y26.eps,round(ni/36,2));
    assert.equal(y26.grossMargin,round((547.497+h2*gm/100)/revenue*100,3));
    const rev27=revenue*(1+growth),ni27=(rev27*gm27/100-(428.9+opex)*(1+opgrowth))*.8;
    assert.equal(y27.revenue,round(rev27,3));
    assert.equal(y27.netIncome,round(ni27,3));
    assert.equal(y27.eps,round(ni27/36,2));
  }
});

test("public actuals chooses the same latest quarter regardless of period collation", async () => {
  const pkg=JSON.parse(await readFile("research/saa-6438/research-package.json","utf8"));
  const profile=JSON.parse(await readFile("research/saa-6438/report-profiles.json","utf8")).profiles["full-research"];
  assert.equal(buildReportViewModel(pkg,"full-research",profile).latestActual.period,"2026Q3");
  const rendered=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profile));
  const reverse={...pkg, actuals:[...pkg.actuals].reverse()};
  assert.equal(buildReportViewModel(reverse,"full-research",profile).latestActual.period,"2026Q3");
  assert.doesNotMatch(rendered,/相較 2026年前三季累計|較 2026年前三季累計|較 2026Q3 \+183\.5%/);
  assert.match(rendered,/<small>2026Q3 EPS<\/small>/);
});

test("Saa anonymous EPS matrix shows only aggregate data, not single samples", async () => {
  const pkg = JSON.parse(await readFile("research/saa-6438/research-package.json","utf8"));
  const profile = JSON.parse(await readFile("research/saa-6438/report-profiles.json","utf8")).profiles["full-research"];
  const html = renderGeneratedReport(buildReportViewModel(pkg,"full-research",profile));
  const table = html.match(/<table[^>]*anonymous-broker-eps[^>]*>([\s\S]*?)<\/table>/u)?.[1];
  assert.ok(table);
  assert.match(table,/2026F<\/td><td>內資券商<\/td><td>1 家<\/td><td>樣本不足/u);
  assert.match(table,/2027F<\/td><td>內資券商<\/td><td>2 家<\/td><td>11\.93/u);
});

test("AVC omits undisclosed equipment and uses neutral broker headings", async () => {
  const [pkg, profiles] = await Promise.all([
    readFile("research/avc-3017/research-package.json", "utf8").then(JSON.parse),
    readFile("research/avc-3017/report-profiles.json", "utf8").then(JSON.parse),
  ]);
  const profile=profiles.profiles["full-research"];
  assert.equal(validateReportProfiles(profiles),true);
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profile));
  assert.equal((html.match(/<section class="page slide/g)||[]).length,15);
  assert.doesNotMatch(html,/產能、能力與成長兌現|CAPACITY REALIZATION PATH|狼友小站|匿名券商/);
  assert.match(html,/券商報告/);
  assert.match(html,/EPS 預估矩陣/);
  assert.match(html,/data-title="驗證訊號與目前狀態"/);
  const seeded=structuredClone(pkg);
  seeded.capacity.push({id:"synthetic-capacity-fixture",label:"Test equipment",equipment:"Fixture",status:"active",sourceIds:[],notes:"Test only"});
  const withEquipment=renderGeneratedReport(buildReportViewModel(seeded,"full-research",{...profile,expectedPages:16}));
  assert.match(withEquipment,/產能、能力與成長兌現/);
  assert.match(withEquipment,/Test equipment/);
});

test("Delta charts the published historical EPS medians without introducing private ranges or actuals", async () => {
  const dir="research/delta-2308/";
  const pkg=JSON.parse(await readFile(dir+"research-package.json","utf8"));
  const profiles=JSON.parse(await readFile(dir+"report-profiles.json","utf8"));
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profiles.profiles["full-research"]));
  const matches=[...html.matchAll(/<svg [^>]*aria-labelledby="broker-eps-title broker-eps-desc"[^>]*>([\s\S]*?)<\/svg>/g)];
  assert.equal(matches.length,1);
  const chart=matches[0][1];
  for(const [year,value] of [[2026,"42.87"],[2027,"68.79"]]){
    const row=chart.match(new RegExp('data-eps-forecast-year="'+year+'"[^>]*>([\\s\\S]*?)</g>'));
    assert.ok(row);
    assert.ok(row[1].includes('>'+value+'</text>'));
    assert.ok(row[1].includes('>n = 4</text>'));
  }
  assert.doesNotMatch(chart, /9\.04|26\.64/);
  assert.match(html,/未揭露樣本高低值/);
  assert.equal((html.match(/<section class="page slide/g)||[]).length,15);
});

test("Delta no-forecast page renders a nine-cell EPS / P/E sensitivity instead of blank tables", async () => {
  const dir="research/delta-2308/";
  const pkg=JSON.parse(await readFile(dir+"research-package.json","utf8"));
  const profiles=JSON.parse(await readFile(dir+"report-profiles.json","utf8"));
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profiles.profiles["full-research"]));
  const cell=html.match(/<table aria-label="EPS × 本益比估值敏感度矩陣"[\s\S]*?<\/table>/);
  assert.ok(cell);
  assert.equal((cell[0].match(/<td /g)||[]).length,9);
  const expected={90:["61.91","2,166.85","2,321.63","2,476.40"],
    100:["68.79","2,407.65","2,579.63","2,751.60"],
    110:["75.67","2,648.45","2,837.63","3,026.80"]};
  for(const [pct,entries] of Object.entries(expected)){
    const row=cell[0].match(new RegExp('data-eps-pe-scenario="'+pct+'"[^>]*>([\\s\\S]*?)</tr>'));
    assert.ok(row);
    for(const value of entries) assert.ok(row[1].includes(value),value);
  }
  assert.doesNotMatch(html,/跨年度結果區間|完整情境矩陣|情境怎麼用/);
  assert.match(html,/示範壓力測試，不是券商預估高低值或機率區間/);
  assert.equal((html.match(/<section class="page slide/g)||[]).length,15);
});

test("LITE-ON status shows the evidence alert and real follow-up when notes are absent", async () => {
  const pkg=JSON.parse(await readFile("research/liteon-2301/research-package.json","utf8"));
  const profiles=JSON.parse(await readFile("research/liteon-2301/report-profiles.json","utf8"));
  assert.equal(pkg.signalSnapshots.find(row=>row.metric==="evidence_completeness").notes,undefined);
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profiles.profiles["full-research"]));
  const chapter=html.match(/data-page="12"[^>]*>([\s\S]*?)(?=<section class="page slide" data-page="13")/)?.[1];
  assert.ok(chapter);
  assert.match(chapter,/財報核實完整度/);
  assert.match(chapter,/黃燈/);
  assert.match(chapter,/尚未|未核實/);
  assert.match(chapter,/已實現／未實現分類/);
  assert.doesNotMatch(chapter,/undefined|evidence_completeness/);
});


test("dense UIS source page uses scoped CSS without changing other report layouts", async () => {
  const {pkg,profiles}=await load();
  const profile=profiles.profiles["full-research"];
  const normal=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profile));
  const uis=structuredClone(pkg);
  uis.company.slug="uis-2404";
  const compact=renderGeneratedReport(buildReportViewModel(uis,"full-research",profile));
  const cssMarker=".source-page .source-record>div{min-width:0;overflow-wrap:anywhere}";
  assert.ok(compact.includes(cssMarker));
  assert.ok(!normal.includes(cssMarker));
  assert.equal((compact.match(/<section class="page slide/g)||[]).length,(normal.match(/<section class="page slide/g)||[]).length);
});

test("historical chart retains every reported month; a one-month sample is not a peak",()=>{
 const rows=Array.from({length:47},(_,i)=>({year:2023+Math.floor(i/12),month:1+i%12,revenue:100+i}));
 const html=monthlyHistoryChart({monthlyRevenue:rows,dashboard:{monthlyRevenue:{unitDivisor:1,unitLabel:"TWD"}}});
 assert.equal((html.match(/data-month=/g)||[]).length,47);
 assert.match(html,/data-month="2023-01"/);assert.match(html,/data-month="2026-11"/);assert.doesNotMatch(html,/data-month="2026-12"/);
 assert.doesNotMatch(monthlyAnnotation({monthlyRevenue:[rows[0]]}),/為研究期高點/);
});

test("compact source cards only expose the specifically allowed official issuer disclosure",()=>{
  const company={slug:"acter-5536"};
  const source={id:"acter-2025fy",evidenceClass:"official",url:"https://www.acter.com.tw/investors/financial-report/report/download/pg2/%E8%81%96%E6%9A%89114Q4%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-FINAL.pdf",notes:"bb896160e9f72349b9e03b4b5d44291d198ed87ee5fc60503acec0d2812ad036 original source memo "+ACTER_CROSS_TABLE_DISCLOSURE_NOTE};
  assert.equal(officialCrossTableDisclosure(company,source),ACTER_CROSS_TABLE_DISCLOSURE_NOTE);
  assert.equal(officialCrossTableDisclosure(company,{...source,id:"acter-5536-acter-2025fy"}),ACTER_CROSS_TABLE_DISCLOSURE_NOTE);
  for(const wrong of [{id:"other"},{url:"https://example.invalid"},{evidenceClass:"third_party_fact"},{notes:"【跨表差異揭露】wrong SHA"},{notes:source.notes+" unrelated suffix"}])assert.equal(officialCrossTableDisclosure(company,{...source,...wrong}),"");
  assert.equal(officialCrossTableDisclosure({slug:"other"},source),"");
});

test("quarterly EPS grid includes annual-only years and never derives missing quarters",async()=>{const {quarterlyEpsGrid}=await import("./report-renderer.mjs");const row=(period,eps,evidenceClass="official")=>({period,eps,evidenceClass,epsCalculation:{basis:"basic"}});assert.deepEqual(quarterlyEpsGrid([row("2023FY",10),row("2024FY",20),row("2024Q3",5),row("2024YTD",15),row("2024Q4",7,"estimated")]),[{year:2023,values:["未核實","未核實","未核實","未核實"]},{year:2024,values:["未核實","未核實","5.00","未核實"]}]);assert.throws(()=>quarterlyEpsGrid([row("2024Q3",5),row("2024Q3",5)]),/Duplicate/);});

test("opt-in dense historical presentation preserves both actual tables and explicit statutory EPS grid",async()=>{
  const pkg=JSON.parse(await readFile(new URL("../research/kinsus-3189/research-package.json",import.meta.url),"utf8"));
  // Exercise the standard dense-history branch, independent of the current report's broker presentation and actual count.
  delete pkg.dashboard.brokerReview;delete pkg.dashboard.brokerStudy;delete pkg.dashboard.brokerEpsSensitivity;
  pkg.dashboard.estimateNote="Synthetic fixture, not a public source.";
  pkg.earningsQuality.valuation={epsBasis:"forecast",scenarios:[{scenario:"base",eps:1,multiple:10,impliedPrice:10}],notes:"Synthetic valuation fixture."};
  const official=structuredClone(pkg.actuals.find(r=>r.evidenceClass==="official"));
  const periods=["2011Q1","2012Q1","2013Q1","2014Q1","2015Q1","2023Q1","2023Q2","2024Q1","2024Q2","2025Q3","2026Q2","2026Q3"];
  pkg.actuals=periods.map((period,i)=>({...structuredClone(official),id:"synthetic-"+i,period,fiscalYear:Number(period.slice(0,4)),quarter:Number(period.slice(-1))}));
  const profile={kind:"generated",output:"public/research/reports/kinsus-3189.html",layout:"research-standard-v2",sections:["package-sections"],splitHistoricalActuals:true,layoutRepair:"compact-sources",expectedPages:18};
  const html=renderGeneratedReport(buildReportViewModel(pkg,"full-research",profile));
  assert.match(html,/data-actuals-history="recent"/);assert.match(html,/data-actuals-history="older"/);
  assert.match(html,/historical-quarterly-eps/);assert.match(html,/未核實/);
  assert.match(html,/2011Q1/);assert.match(html,/2026Q3/);
  assert.throws(()=>renderGeneratedReport(buildReportViewModel({...pkg,actuals:pkg.actuals.slice(0,3)},"full-research",profile)),/Invalid dense historical actuals/);
});

// Industry-specific sketches require positive, unambiguous declared identity.
test("unknown and mixed sector do not default to optical or manufacturing",async()=>{
  const {TechnicalSketch}=await import("./report-components.mjs");
  for(const industry of [undefined,"","unclassified","optical and foundry"]) {assert.equal(TechnicalSketch(industry),"");assert.equal(TechnicalSketch(industry,"capacity"),"");}
  assert.match(TechnicalSketch("cleanroom engineering"),/PROJECT DELIVERY PATH/);
  assert.equal(TechnicalSketch("cleanroom engineering","capacity"),"");
  assert.match(TechnicalSketch("optical"),/OPTICAL SIGNAL PATH/);
  assert.match(TechnicalSketch("PCB substrate"),/ADVANCED MATERIALS PATH/);
});

import {hasKinsusOfficialSegmentRevision,kinsusScenarioReaderNote,kinsusSegmentBasisDisclosure} from "./report-renderer.mjs";
test("Kinsus official segment revision renders only exact supported structure and single forecast scope",()=>{
  const rows=["2024FY","2025FY","2026Q3","2026YTDQ3"].flatMap((period,i)=>["載板部門","光學部門"].map((segment,j)=>({id:"official-segment-"+i+"-"+j,period,segment,evidenceClass:"official",isEstimate:false,currency:"TWD",scale:"million",revenue:10+j,share:50,sourceIds:["public-issuer"],claimIds:["public-claim"]})));
  const vm={company:{slug:"kinsus-3189",ticker:"3189"},segments:rows};
  const scenario={year:2027,eps:[9,10,11],multiples:[10,15,20],note:"original deterministic note"};
  const study={latestFinancialRelease:"2026-10-30",sensitivityCohort:"latestComparable",latestComparable:[{fiscalYear:2027,sampleCount:1,singleEstimate:10,sampleDateFrom:"2026-11-10",sampleDateTo:"2026-11-10"}]};
  assert.equal(hasKinsusOfficialSegmentRevision(vm),true);
  const disclosureClaims=[{id:"official-segment-basis-disclosure-fy",evidenceClass:"official",sourceIds:["kinsus-3189-official-2025fy"],text:"annual source-bound differences"},{id:"official-segment-basis-disclosure-quarter",evidenceClass:"official",sourceIds:["kinsus-3189-official-2026q3"],text:"quarter source-bound differences"}];
  assert.deepEqual(kinsusSegmentBasisDisclosure({...vm,claims:disclosureClaims}),disclosureClaims.map(c=>c.text));
  assert.deepEqual(kinsusSegmentBasisDisclosure(vm),[]);
  assert.deepEqual(kinsusSegmentBasisDisclosure({...vm,claims:[disclosureClaims[0]]}),[]);
  assert.deepEqual(kinsusSegmentBasisDisclosure({...vm,claims:[disclosureClaims[0],{...disclosureClaims[1],sourceIds:["other"]}]}),[]);
  assert.deepEqual(kinsusSegmentBasisDisclosure({...vm,company:{slug:"other",ticker:"3189"},claims:disclosureClaims}),[]);
  assert.match(kinsusScenarioReaderNote(vm,study,scenario),/2026-10-30.*2026-11-10.*單筆券商預估/);
  assert.equal(kinsusScenarioReaderNote({...vm,company:{slug:"other",ticker:"3189"}},study,scenario),scenario.note);
  assert.equal(kinsusScenarioReaderNote({...vm,segments:rows.slice(1)},study,scenario),scenario.note);
  assert.equal(kinsusScenarioReaderNote({...vm,segments:[{...rows[0],isEstimate:true},...rows.slice(1)]},study,scenario),scenario.note);
  assert.equal(kinsusScenarioReaderNote(vm,{...study,sensitivityCohort:"historicalReference"},scenario),scenario.note);
  assert.equal(kinsusScenarioReaderNote(vm,{...study,latestComparable:[{...study.latestComparable[0],singleEstimate:11}]},scenario),scenario.note);
});
