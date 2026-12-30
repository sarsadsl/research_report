import {sha256} from "./research-lib.mjs";
import {renderBrokerStudyCharts} from "./broker-study-display.mjs";
import {
  ChapterNavigation,
  DecisionRuleTable,
  InvestmentSignal,
  ResearchAnnotation,
  ResearchChart,
  ResearchMetric,
  ResearchPaper,
  ResearchScoreSheet,
  ResearchTable,
  RiskCatalystMatrix,
  ScenarioTable,
  SensitivityTable,
  SourceLabel,
  TechnicalSketch,
  ThesisChain,
  fullResearchCss,
  isDigitalService,
} from "./report-components.mjs";
import { evaluateEarningsQuality } from "./earnings-quality.mjs";
import { readerEarningsAlerts, readerEarningsLabel, readerEarningsReviewLabel, readerInvestmentBasis, readerAdjustmentCategory, readerRealization } from "./earnings-quality-display.mjs";

const score={green:2,yellow:1,red:0};
const labels={green:"綠燈",yellow:"黃燈",red:"紅燈"};
const evidence={official:"官方",third_party_fact:"第三方",market_consensus:"市場共識",research_inference:"研究推論"};
const esc=(v="")=>String(v).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;");
const json=v=>JSON.stringify(v).replaceAll("<","\\u003c");
const num=(v,d=2)=>v==null?"—":Number(v).toLocaleString("zh-TW",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct=v=>v==null?"—":`${num(v,1)}%`;
const metricValue=(field,value)=>["grossMargin","optoShare"].includes(field)?pct(value):num(value,field==="eps"?2:1);
const scenarioMeta={bear:{label:"悲觀",order:0},consensus:{label:"基準",order:1},base:{label:"基準",order:1},bull:{label:"樂觀",order:2}};
const scenarioLabel=scenario=>scenarioMeta[scenario]?.label??scenario;
const sortScenarios=rows=>[...rows].sort((a,b)=>(scenarioMeta[a.scenario]?.order??99)-(scenarioMeta[b.scenario]?.order??99));

export function validateReportProfiles(doc){
  const errors=[];
  if(doc?.schemaVersion!=="1.0.0")errors.push("profile schemaVersion must be 1.0.0");
  if(!doc?.profiles||typeof doc.profiles!=="object")errors.push("profiles object is required");
  for(const [name,p] of Object.entries(doc?.profiles??{})){
    if(!["baseline","generated"].includes(p.kind))errors.push(`${name}: invalid kind`);
    if(!/^(?:public\/research\/reports|\.research-drafts\/reports)\/[a-z0-9-]+\.html$/.test(p.output??""))errors.push(`${name}: invalid output path`);
    if(p.expectedPages!==undefined&&(!Number.isInteger(p.expectedPages)||p.expectedPages<1))errors.push(`${name}: invalid expectedPages`);
    if(p.layout!==undefined&&p.layout!=="research-standard-v2")errors.push(`${name}: invalid layout`);
    for(const key of ["omitEmptyCapacityPage","brokerReportHeadings","splitHistoricalActuals"]){
      if(p[key]!==undefined&&(typeof p[key]!=="boolean"||p.layout!=="research-standard-v2"))errors.push(`${name}: invalid ${key}`);
    }
    if(!Array.isArray(p.sections)||!p.sections.length)errors.push(`${name}: sections are required`);
    if(p.kind==="baseline"){
      if(!Number.isInteger(p.sourcePages)||p.sourcePages<1)errors.push(`${name}: baseline sourcePages are required`);
      if(!Array.isArray(p.canonical?.sources)||!p.canonical.sources.length)errors.push(`${name}: baseline canonical sources are required`);
      if(!Number.isInteger(p.canonical?.byteLength)||p.canonical.byteLength<1)errors.push(`${name}: baseline canonical byteLength is required`);
      if(!/^[a-f0-9]{64}$/.test(p.canonical?.sha256??""))errors.push(`${name}: baseline canonical sha256 is required`);
      if(!p.canonical?.layoutCss||!p.canonical?.layoutJs||!p.canonical?.readerMarker)errors.push(`${name}: baseline layout patch is required`);
    }
  }
  if(errors.length)throw new Error(["Report profile validation failed:",...errors.map(e=>`- ${e}`)].join("\n"));
  return true;
}

// Public actuals: compare recognized periods by fiscal coordinates, never host ICU collation.
function officialActualPeriod(row){
  const p=String(row.period??"");
  const quarterly=/^(\d{4})Q([1-4])$/.exec(p);
  if(quarterly)return {kind:"quarter", year:Number(quarterly[1]), order:Number(quarterly[2])};
  const calendar=/^(\d{4})/.exec(p);
  return {kind:/累計|YTD/i.test(p)?"ytd":"other",year:Number(calendar?.[1]??0),order:0};
}
const parentActuals=vm=>vm.actuals.length>0&&vm.actuals.every(row=>row.netIncomeBasis==="parentOrdinary");
const netMarginLabel=vm=>parentActuals(vm)?"歸母淨利率":"淨利率";
const actualsOnly=vm=>Boolean(vm.dashboard.brokerStudy)||vm.dashboard.forecastScenario==="public-disclosures-only" ||
  (vm.company.slug==="liteon-2301" && vm.dashboard.forecastScenario==="broker-reference-sensitivity");
const codeOrder=(a,b)=>a===b?0:a<b?-1:1;
function orderedActuals(vm){
  if(!actualsOnly(vm)) return [...vm.actuals].sort((a,b)=>a.period.localeCompare(b.period));
  return [...vm.actuals].sort((a,b)=>{
    const x=officialActualPeriod(a),y=officialActualPeriod(b);
    return x.year-y.year||x.order-y.order||codeOrder(a.period,b.period)||codeOrder(a.id,b.id);
  });
}
export function quarterlyEpsGrid(actuals){
  const years=[...new Set(actuals.map(r=>officialActualPeriod(r).year).filter(y=>y>0))].sort((a,b)=>a-b);
  return years.map(year=>({year,values:[1,2,3,4].map(q=>{
    const rows=actuals.filter(r=>r.period===`${year}Q${q}`);
    if(rows.length>1)throw new Error(`Duplicate quarterly EPS period: ${year}Q${q}`);
    const row=rows[0];
    return row?.evidenceClass==="official"&&row.epsCalculation?.basis==="basic"&&Number.isFinite(row.eps)?row.eps.toFixed(2):"未核實";
  })}));
}
function headlineActuals(vm){
  const rows=orderedActuals(vm);
  if(!actualsOnly(vm))return rows;
  const quarterRows=rows.filter(row=>officialActualPeriod(row).kind==="quarter");
  return quarterRows.length?quarterRows:rows.filter(row=>officialActualPeriod(row).kind===officialActualPeriod(rows.at(-1)??{}).kind);
}

export function buildReportViewModel(pkg,profileName,profile){
  const latestActual=actualsOnly(pkg)?headlineActuals(pkg).at(-1):[...pkg.actuals].sort((a,b)=>b.period.localeCompare(a.period))[0];
  const headlineForecasts=pkg.dashboard.headlineForecastYears.map(year=>pkg.forecasts.find(r=>r.fiscalYear===year&&r.scenario===pkg.dashboard.forecastScenario)).filter(Boolean);
  const ranking=[...pkg.signalSnapshots].sort((a,b)=>score[b.status]-score[a.status]||a.metric.localeCompare(b.metric,"zh-TW")).map((r,i)=>({...r,rank:i+1,score:score[r.status],label:labels[r.status]}));
  const marketData=pkg.dashboard.demandOutlook?.length||pkg.dashboard.competitorComparison?.length?{demandOutlook:pkg.dashboard.demandOutlook??[],competitorComparison:pkg.dashboard.competitorComparison??[]}:{};
  return {schemaVersion:"1.0.0",profileName,profile,company:pkg.company,report:pkg.report,asOfDate:pkg.asOfDate,thesis:pkg.thesis,dashboard:pkg.dashboard,...marketData,latestActual,headlineForecasts,ranking,earningsQuality:pkg.earningsQuality??null,sections:pkg.sections,sources:pkg.sources,sourceMap:Object.fromEntries(pkg.sources.map(s=>[s.id,s])),claims:pkg.claims,actuals:pkg.actuals,monthlyRevenue:pkg.monthlyRevenue,segments:pkg.segments,forecasts:pkg.forecasts,capacity:pkg.capacity,catalysts:pkg.catalysts,risks:pkg.risks,signalRules:pkg.signalRules,signalSnapshots:pkg.signalSnapshots};
}

export function injectFullReportMetadata(html,vm){
  const count=Math.max((html.match(/<section\b[^>]*class=["'][^"']*\bpage\b/gi)||[]).length,(html.match(/<section\b[^>]*class=["'][^"']*\bslide\b/gi)||[]).length);
  const expected=vm.profile.sourcePages??vm.profile.expectedPages;
  if(expected&&count!==expected)throw new Error(`Full report source regression failed: expected ${expected} pages, found ${count}`);
  if(!html.includes("</body>"))throw new Error("Full report has no </body> marker");
  const payload=`<script id="research-report-payload" type="application/json">${json(vm)}</script>`;
  const readerMarker="\n<script>\n(() => {";
  const markerAt=html.lastIndexOf(readerMarker);
  return markerAt>=0
    ?html.slice(0,markerAt)+`\n${payload}`+html.slice(markerAt)
    :html.replace("</body>",`${payload}\n</body>`);
}

const rowKind=item=>item?.isEstimate?"estimate":item?.evidenceClass==="official"?"actual":item?.evidenceClass==="market_consensus"?"consensus":item?.evidenceClass==="research_inference"?"inference":"fact";
const makeRows=(items,cells)=>items.map(item=>`<tr data-kind="${rowKind(item)}"${item?.scenario?` data-scenario="${esc(item.scenario)}"`:""}>${cells.map(cell=>`<td>${cell(item)}</td>`).join("")}</tr>`).join("");
const table=(heads,body,className="")=>ResearchTable({heads,rows:[body],className});
const metric=(label,value,note="",tone="",kind="")=>ResearchMetric({label,value,note,tone,kind});
const metrics=items=>`<div class="metrics">${items.join("")}</div>`;

function isLiteonEvidenceSignal(vm, row) {
  return vm.company.slug === "liteon-2301" && row.metric === "evidence_completeness";
}
function signalMetricLabel(vm, row) {
  return isLiteonEvidenceSignal(vm, row) ? "財報核實完整度" : row.metric;
}
function signalFollowup(vm, row) {
  if (isLiteonEvidenceSignal(vm, row)) {
    const pending = new Set(vm.earningsQuality?.l2?.unverifiedFields ?? []);
    const labels = [["itemTax","各項稅額"],["parentAllocation","歸屬母公司金額"],
      ["realization","已實現／未實現分類"],["cashClassification","現金流分類"]];
    const gaps = labels.filter(([key])=>pending.has(key)).map(([,label])=>label);
    if (gaps.length) return "下一步核對其他觸發期間，並補查"+gaps.join("、")+"。未核實，不推算正常化 EPS。";
  }
  return row.notes?.trim() || row.valueText;
}
function quarterlyRevenueContent(vm){
  const cfg=vm.dashboard.quarterlyRevenue;
  const rows=vm.actuals.filter(r=>r.quarter && Number.isFinite(r.revenue) && r.evidenceClass==="official").sort((a,b)=>a.fiscalYear-b.fiscalYear||a.quarter-b.quarter);
  const max=Math.max(1,...rows.map(r=>r.revenue));
  const growth=(row,prior)=>prior?.revenue>0?(row.revenue/prior.revenue-1)*100:null;
  const previous=row=>rows.find(r=>r.fiscalYear*4+r.quarter===row.fiscalYear*4+row.quarter-1);
  const same=row=>rows.find(r=>r.fiscalYear===row.fiscalYear-1&&r.quarter===row.quarter);
  return ResearchChart(`<div class="bars">${rows.map(r=>`<div><span>FY${r.fiscalYear} Q${r.quarter}</span><i><b style="width:${r.revenue/max*100}%"></b></i><strong>${num(r.revenue,0)} ${esc(cfg.unitLabel)}</strong></div>`).join("")}</div>`,"Official fiscal-quarter revenue")+table(["財年季度",cfg.unitLabel,"QoQ","YoY"],makeRows(rows,[r=>`FY${r.fiscalYear} Q${r.quarter}`,r=>num(r.revenue,0),r=>pct(growth(r,previous(r))),r=>pct(growth(r,same(r)))]))+`<p class="fineprint" style="margin:5px 0 0">未取得官方逐月營收；只比較已公告財年季度，缺期不補值。</p>`;
}
const renderers={
  summary(vm){const text=vm.dashboard.currentView.replace(/^目前判讀：?\s*/,"");const explicit=["黃綠燈、偏綠","黃綠燈","偏綠","偏黃","紅燈","黃燈","綠燈"].find(label=>vm.thesis.summary.includes(label));const signal=(explicit??text.match(/^([^。；]+)/)?.[1]??"待驗證").trim();const status=/紅|風險/.test(signal)?"red":/綠|正向/.test(signal)?"green":"yellow";return `${InvestmentSignal({signal,summary:vm.thesis.summary,status})}${ThesisChain(vm.thesis.coreChain)}${TechnicalSketch(vm.company.industry)}`},
  "kpi-grid"(vm){const focus=vm.headlineForecasts.at(-1),field=vm.dashboard.focusMetric.field;return metrics([metric(`${vm.latestActual?.period??"最新"} EPS`,num(vm.latestActual?.eps),"已實現","","official"),...vm.headlineForecasts.map(x=>metric(`${x.fiscalYear}F EPS`,num(x.eps),`${scenarioLabel(x.scenario)}情境`,"",x.evidenceClass)),metric(vm.dashboard.focusMetric.label,metricValue(field,focus?.[field]),"焦點 KPI","",focus?.evidenceClass)])},
  "financial-table"(vm,s){return s.payloadRefs.includes("segments")?table(["期間","分部","營收","占比","資料層級"],makeRows(vm.segments,[r=>esc(r.period),r=>esc(r.segment),r=>num(r.revenue,1),r=>pct(r.share),r=>r.isEstimate?SourceLabel("estimate"):SourceLabel(r.evidenceClass)])):table(["期間","資料層級","營收","毛利率","營業利益",parentActuals(vm)?"歸母淨利":"淨利","EPS"],makeRows(vm.actuals,[r=>esc(r.period),r=>SourceLabel(r.evidenceClass),r=>num(r.revenue,1),r=>pct(r.grossMargin),r=>num(r.operatingIncome,1),r=>num(r.netIncome,1),r=>num(r.eps)]))},
  "bar-chart"(vm){if(vm.dashboard.monthlyRevenue===null)return quarterlyRevenueContent(vm);const rows=[...vm.monthlyRevenue].sort((a,b)=>a.year-b.year||a.month-b.month),max=Math.max(...rows.map(r=>r.revenue),1),cfg=vm.dashboard.monthlyRevenue;return ResearchChart(`<div class="bars">${rows.map((r,index)=>`<div class="${index===rows.length-1?"latest":""}"><span>${r.year}/${String(r.month).padStart(2,"0")}</span><i><b style="width:${Math.max(2,r.revenue/max*100)}%"></b></i><strong>${num(r.revenue/cfg.unitDivisor,1)} ${esc(cfg.unitLabel)}</strong></div>`).join("")}</div>`,"Monthly revenue")},
  "line-chart"(vm){return renderers["bar-chart"](vm)},
  bridge(vm){return `<div class="thesis"><h2>${esc(vm.dashboard.verificationChain.join(" → "))}</h2><p>${esc(vm.dashboard.estimateNote)}</p></div>`},
  "scenario-table"(vm){const field=vm.dashboard.focusMetric.field,baseFields=new Set(["revenue","grossMargin","netIncome","eps"]),includeFocus=!baseFields.has(field);const heads=["年度","情境","資料層級","營收","毛利率","淨利","EPS",...(includeFocus?[vm.dashboard.focusMetric.label]:[])],cells=[r=>String(r.fiscalYear),r=>esc(scenarioLabel(r.scenario)),r=>SourceLabel(r.evidenceClass),r=>num(r.revenue,1),r=>pct(r.grossMargin),r=>num(r.netIncome,1),r=>num(r.eps),...(includeFocus?[r=>metricValue(field,r[field])]:[])];return ScenarioTable(table(heads,makeRows(sortScenarios(vm.forecasts),cells),"scenario-research-table"))},
  capacity(vm){return table(isDigitalService(vm.company.industry)?["能力／通路","平台／技術","量化增量","公開日期","狀態"]:["項目","設備／技術","增量","預計上線","狀態"],makeRows(vm.capacity,[r=>esc(r.label),r=>esc([r.equipment,r.technology].filter(Boolean).join(" · ")),r=>r.deltaUnits==null?"—":String(r.deltaUnits),r=>esc((isDigitalService(vm.company.industry)?r.eventDate:r.expectedOnlineDate)??"—"),r=>esc(r.status)]))},
  signals(vm){return ResearchScoreSheet(`<div class="signals">${vm.ranking.map(r=>`<article class="${r.status}"><b>${esc(signalMetricLabel(vm,r))}</b><strong>${esc(r.label)}</strong><span>${esc(r.valueText)}</span><small>${SourceLabel(r.evidenceClass)} ${esc(r.notes)}</small></article>`).join("")}</div>`)},
  "catalysts-risks"(vm){const col=(title,items,tone)=>`<div class="split ${tone}"><h3>${title}</h3>${items.map(r=>`<article><b>${esc(r.title)}</b><p>${esc(r.notes??r.impact)}</p><small>影響 ${esc(r.impact)} · ${esc(r.status)}${r.probability?` · 機率 ${esc(r.probability)}`:""}</small></article>`).join("")}</div>`;return RiskCatalystMatrix(`<div class="twocol">${col("Catalysts｜催化劑",vm.catalysts,"good")}<div class="current-thesis"><em>CURRENT THESIS</em><p>${esc(vm.dashboard.currentThesis??vm.dashboard.currentView)}</p></div>${col("Risks｜風險",vm.risks,"bad")}</div>`)},
  sources(vm){return `<div class="sources">${vm.sources.map((s,i)=>`<article><b>${String(i+1).padStart(2,"0")}</b><div><strong>${esc(s.provider)}｜${esc(s.title)}</strong><p>${esc(evidence[s.evidenceClass]??s.evidenceClass)} · ${esc(s.publishedDate??"日期未標示")} · 信心 ${esc(s.confidence)}</p></div></article>`).join("")}</div>`},
  conclusion(vm){return `<div class="verdict"><em>RESEARCH VERDICT</em><h2>${esc(vm.dashboard.conclusion)}</h2><p>${esc(vm.thesis.summary)}</p><div class="chain">${vm.dashboard.verificationChain.map((x,i)=>`<div><b>${i+1}</b><span>${esc(x)}</span></div>`).join("")}</div><small>${esc(vm.dashboard.estimateNote)}</small></div>`}
};

const standardSection=(id,title,payloadRefs,showSources=true)=>({id,type:"composite",title,sortOrder:0,payloadRefs,showSources});
const module=(eyebrow,title,content,extra="")=>`<section class="module ${extra}"><div class="module-head"><em>${esc(eyebrow)}</em><h3>${esc(title)}</h3></div>${content}</section>`;
const bullets=items=>`<ul class="analysis-list">${items.filter(Boolean).map(item=>`<li>${esc(item)}</li>`).join("")}</ul>`;
export function monthlyHistoryChart(vm){
  const rows=[...vm.monthlyRevenue].sort((a,b)=>a.year-b.year||a.month-b.month);
  if(rows.length<=12)return renderers["bar-chart"](vm);
  const years=[...new Set(rows.map(r=>r.year))],cfg=vm.dashboard.monthlyRevenue, colors=["#60768e","#c28b32","#1b917e","#2463a0","#93488c"];
  const max=Math.max(1,...rows.map(r=>r.revenue)), x=m=>36+(m-1)*23, y=v=>154-v/max*130;
  const grid=[0,.5,1].map(f=>`<g><line x1="36" x2="289" y1="${y(max*f)}" y2="${y(max*f)}" stroke="#dfe6ee"/><text x="32" y="${y(max*f)+3}" text-anchor="end" font-size="8">${num(max*f/cfg.unitDivisor,0)}</text></g>`).join("");
  const series=years.map((yr,i)=>{const rr=rows.filter(r=>r.year===yr),color=colors[i%colors.length];return rr.map((r,j)=>{const prev=rr[j-1];return `${prev&&prev.month===r.month-1?`<line x1="${x(prev.month)}" y1="${y(prev.revenue)}" x2="${x(r.month)}" y2="${y(r.revenue)}" stroke="${color}" stroke-width="2"/>`:""}<circle data-month="${r.year}-${String(r.month).padStart(2,"0")}" cx="${x(r.month)}" cy="${y(r.revenue)}" r="2.6" fill="${color}"><title>${r.year}/${r.month}：${num(r.revenue/cfg.unitDivisor,1)} ${esc(cfg.unitLabel)}</title></circle>`}).join("")}).join("");
  return ResearchChart(`<svg viewBox="0 0 305 177" style="display:block;width:100%;height:auto" role="img" aria-label="${years[0]}–${years.at(-1)} 年逐月營收（${esc(cfg.unitLabel)}）">${grid}${series}${Array.from({length:12},(_,i)=>`<text x="${x(i+1)}" y="168" text-anchor="middle" font-size="8">${i+1}</text>`).join("")}</svg><div style="display:flex;flex-wrap:wrap;gap:6px;justify-content:center;font-size:9px">${years.map((yr,i)=>`<span style="color:${colors[i%colors.length]};font-weight:700">${yr}</span>`).join("")}</div>`,"Monthly revenue history");
}
const compactBars=monthlyHistoryChart;
const actualTable=vm=>renderers["financial-table"](vm,{payloadRefs:["actuals"]});
const segmentTable=vm=>renderers["financial-table"](vm,{payloadRefs:["segments"]});
const scenarioTable=vm=>renderers["scenario-table"](vm);
const capacityTable=vm=>renderers.capacity(vm);
function demandGapTable(vm){
  return table(["年度","需求","年增","缺口判讀"],makeRows(vm.demandOutlook??[],[
    row=>`${esc(row.fiscalYear)}F`,
    row=>`${num(row.demandTonsPerYear/1000,2)} kt／年<br><small>${num(row.demandTonsPerMonth,0)} 噸／月</small>`,
    row=>row.growthPct==null?"—":pct(row.growthPct),
    row=>esc(row.gapText),
  ]),"demand-gap-table");
}
function competitorShareTable(vm){
  const rows=[...(vm.competitorComparison??[])].sort((a,b)=>a.fiscalYear-b.fiscalYear||b.marketSharePct-a.marketSharePct);
  return table(["年度","廠商","市占","名目產能／備註"],makeRows(rows,[
    row=>`${esc(row.fiscalYear)}F`,
    row=>esc(row.company),
    row=>pct(row.marketSharePct),
    row=>row.capacityTonsPerMonth==null?"—":`${num(row.capacityTonsPerMonth,0)} 噸／月`,
  ]),"competitor-share-table");
}
function marketStructure(vm){
  return `<div class="module-grid"><div>${demandGapTable(vm)}</div><div>${competitorShareTable(vm)}</div></div><p class="fineprint">${esc(vm.dashboard.marketShareNote??"")}</p>`;
}
const marketStructureModule=vm=>(vm.demandOutlook?.length&&vm.competitorComparison?.length)?module("MARKET STRUCTURE","2026-2028 需求缺口與競爭者市占",marketStructure(vm),"wide"):"";
const cagr=(base,target,years)=>base>0&&target!=null&&years>0?(Math.pow(target/base,1/years)-1)*100:null;

const signedNum=(value,d=1)=>value==null||!Number.isFinite(value)?"—":`${value>=0?"+":""}${num(value,d)}`;
const signedPct=(value,d=1)=>value==null||!Number.isFinite(value)?"—":`${value>=0?"+":""}${num(value,d)}%`;
const range=(values,format)=>{
  const finite=values.filter(value=>Number.isFinite(value));
  if(!finite.length)return "—";
  const low=Math.min(...finite),high=Math.max(...finite);
  return low===high?format(low):`${format(low)}–${format(high)}`;
};

function monthlyTable(vm){
  const config=vm.dashboard.monthlyRevenue;
  const rows=[...vm.monthlyRevenue].sort((a,b)=>a.year-b.year||a.month-b.month).slice(-5);
  return table(["月份","營收","月增率","年增率"],makeRows(rows,[
    row=>`${row.year}/${String(row.month).padStart(2,"0")}`,
    row=>`${num(row.revenue/(config.unitDivisor||1),1)} ${esc(config.unitLabel)}`,
    row=>pct(row.mom),
    row=>pct(row.yoy),
  ]));
}

function financialChangeMetrics(vm){
  const rows=headlineActuals(vm);
  const latest=rows.at(-1),previous=rows.at(-2);
  return metrics([
    metric("最新營收變化",signedPct(latest&&previous?((latest.revenue/previous.revenue)-1)*100:null),"相較前一實績期間"),
    metric("毛利率變化",signedPct(latest&&previous?latest.grossMargin-previous.grossMargin:null),"百分點／相較前期"),
    metric("營益率變化",signedPct(latest&&previous?latest.operatingMargin-previous.operatingMargin:null),"百分點／相較前期"),
    metric("EPS 變化",signedNum(latest&&previous?latest.eps-previous.eps:null,2),"元／相較前期"),
  ]);
}

function profitabilityTable(vm){
  return table(["期間","毛利","毛利率","營業利益","營益率",netMarginLabel(vm),"EPS"],makeRows(
    orderedActuals(vm).slice(-4),
    [r=>esc(r.period),r=>num(r.grossProfit,1),r=>pct(r.grossMargin),r=>num(r.operatingIncome,1),r=>pct(r.operatingMargin),r=>pct(r.netMargin),r=>num(r.eps)]
  ));
}

function profitabilityRead(vm){
  const rows=headlineActuals(vm);
  const latest=rows.at(-1),previous=rows.at(-2);
  return bullets([
    latest?`${latest.period} 毛利率 ${pct(latest.grossMargin)}、營益率 ${pct(latest.operatingMargin)}、${netMarginLabel(vm)} ${pct(latest.netMargin)}。`:null,
    latest&&previous?`相較 ${previous.period}，毛利率 ${signedPct(latest.grossMargin-previous.grossMargin)}、營益率 ${signedPct(latest.operatingMargin-previous.operatingMargin)}。`:null,
    latest?`EPS ${num(latest.eps)} 元；後續需觀察獲利率是否與營收成長同步，而非只看單季絕對金額。`:null,
  ]);
}

function forecastTableForYear(vm,year){
  const rows=sortScenarios(vm.forecasts.filter(row=>row.fiscalYear===year));
  const field=vm.dashboard.focusMetric.field;
  const baseFields=new Set(["revenue","grossMargin","netIncome","eps"]);
  const includeFocus=!baseFields.has(field);
  const heads=["情境","資料層級","營收","毛利率","淨利","EPS",...(includeFocus?[vm.dashboard.focusMetric.label]:[])];
  const cells=[r=>esc(scenarioLabel(r.scenario)),r=>SourceLabel(r.evidenceClass),r=>num(r.revenue,1),r=>pct(r.grossMargin),r=>num(r.netIncome,1),r=>num(r.eps),...(includeFocus?[r=>metricValue(field,r[field])]:[])];
  return ScenarioTable(table(heads,makeRows(rows,cells),"scenario-research-table"));
}

function forecastMetricsForYear(vm,year){
  const rows=sortScenarios(vm.forecasts.filter(row=>row.fiscalYear===year));
  const headline=rows.find(row=>row.scenario===vm.dashboard.forecastScenario)??rows[0];
  return metrics([
    ...rows.map(row=>metric(`${year}F ${scenarioLabel(row.scenario)} EPS`,num(row.eps),`營收 ${num(row.revenue,1)} 百萬`)),
    headline?metric(`${year}F ${vm.dashboard.focusMetric.label}`,metricValue(vm.dashboard.focusMetric.field,headline[vm.dashboard.focusMetric.field]),`${scenarioLabel(headline.scenario)}情境`):null,
  ].filter(Boolean));
}

function forecastRead(vm,year){
  const rows=vm.forecasts.filter(row=>row.fiscalYear===year);
  const focus=vm.dashboard.focusMetric;
  const headline=rows.find(row=>row.scenario===vm.dashboard.forecastScenario)??rows[0];
  return bullets([
    headline?`${scenarioLabel(headline.scenario)}情境 ${year}F 營收 ${num(headline.revenue,1)} 百萬、EPS ${num(headline.eps)} 元。`:null,
    `悲觀到樂觀的 ${year}F EPS 區間為 ${range(rows.map(row=>row.eps),value=>num(value))} 元，代表結果對需求與產品組合有明顯敏感度。`,
    headline&&focus.field!=="eps"&&Number.isFinite(headline[focus.field])?`${focus.label} ${scenarioLabel(headline.scenario)}情境為 ${metricValue(focus.field,headline[focus.field])}，需和實績揭露一起追蹤。`:null,
    ...sortScenarios(rows).filter(row=>row.notes).map(row=>`${scenarioLabel(row.scenario)}假設：${row.notes}`),
  ]);
}

function scenarioRangeTable(vm){
  const years=[...new Set(vm.forecasts.map(row=>row.fiscalYear))].sort((a,b)=>a-b);
  const focus=vm.dashboard.focusMetric;
  const repeatFocus=focus.field==="grossMargin"||focus.field==="revenue"||focus.field==="eps";
  const heads=["年度","營收區間","毛利率區間","EPS 區間",...(!repeatFocus?[focus.label+"區間"]:[])];
  const cells=[
    item=>String(item.year),
    item=>range(item.rows.map(row=>row.revenue),value=>num(value,1)),
    item=>range(item.rows.map(row=>row.grossMargin),value=>pct(value)),
    item=>range(item.rows.map(row=>row.eps),value=>num(value)),
    ...(!repeatFocus?[item=>range(item.rows.map(row=>row[focus.field]),value=>metricValue(focus.field,value))]:[]),
  ];
  return SensitivityTable(table(heads,makeRows(years.map(year=>({year,rows:vm.forecasts.filter(row=>row.fiscalYear===year)})),cells),"sensitivity-working-table"));
}


function capexSensitivityTable(vm) {
  const config=vm.dashboard.capexSensitivity;
  if (!config) return "";
  // Stress-test only: full-year run rate on each hypothetical in-service share,
  // not a forecast of actual 2028 spending or depreciation.
  const rows=[0.25,0.5,1].map(fraction=>{
    const capex=config.budgetNtdMillion*fraction;
    const annualDepreciation=capex/config.depreciationYears;
    const epsImpact=annualDepreciation*(1-config.taxRate)/config.weightedSharesMillion;
    return {fraction,capex,annualDepreciation,epsImpact};
  });
  const output=table(["假設投入比重","對應預算（億元）","全年折舊（億元）","EPS 潛在影響（元）"],makeRows(rows,[
    row=>pct(row.fraction*100),
    row=>num(row.capex/100,1),
    row=>num(row.annualDepreciation/100,1),
    row=>num(row.epsImpact,2),
  ]),"capex-stress-table");
  return output + '<p class="fineprint">'+esc(config.notes)+'</p>';
}

function epsRangeLine(vm,year){
  const rows=sortScenarios(vm.forecasts.filter(row=>row.fiscalYear===year));
  return `<div class="eps-range" aria-label="${year} EPS range">${rows.map(row=>`<div data-scenario="${esc(row.scenario)}"><span>${esc(scenarioLabel(row.scenario))}</span><strong>${num(row.eps)}</strong><small>${SourceLabel(row.evidenceClass)}</small></div>`).join("")}</div>`;
}

export function monthlyAnnotation(vm){
  const rows=[...vm.monthlyRevenue].sort((a,b)=>a.year-b.year||a.month-b.month);
  const latest=rows.at(-1),previous=rows.at(-2),max=Math.max(...rows.map(row=>row.revenue));
  if(rows.length<2)return "僅有單月營收，無法判斷歷史趨勢或高點。";
  if(latest&&previous&&latest.revenue<previous.revenue)return `${latest.month} 月較 ${previous.month} 月回落；下一步驗證能否維持高檔。`;
  if(latest&&previous&&latest.revenue===max&&previous.revenue>Math.max(0,...rows.slice(0,-2).map(row=>row.revenue)))return `${previous.month}–${latest.month} 月連續創高；下一步驗證能否維持高檔。`;
  if(latest?.revenue===max)return `${latest.month} 月為研究期高點；下一步驗證能否維持高檔。`;
  return "下一步：最新月營收能否維持高檔？";
}

function scenarioRead(vm){
  const years=[...new Set(vm.forecasts.map(row=>row.fiscalYear))].sort((a,b)=>a-b);
  const focus=vm.dashboard.focusMetric;
  return bullets([
    `模型涵蓋 ${years.map(year=>`${year}F`).join("、")}，以悲觀／基準／樂觀情境表達可觀察的結果範圍。`,
    `${focus.label}是判讀獲利兌現的焦點；若占比／組合未達假設，EPS 與毛利率可能同步下修。`,
    "情境是研究估計，不是公司承諾；新實績公布後應逐季回填並重算區間。",
  ]);
}

function capacityMetrics(vm){
  const quantified=vm.capacity.filter(row=>Number.isFinite(row.deltaUnits));
  const delta=quantified.reduce((sum,row)=>sum+row.deltaUnits,0);
  const active=vm.capacity.filter(row=>/actual|ramping|qualified/i.test(row.status??"")).length;
  return metrics([
    metric("公開能力節點",num(vm.capacity.length,0),isDigitalService(vm.company.industry)?"資料／產品／通路":"設備／產品／研發"),
    metric("已量化增量",quantified.length?`+${num(delta,0)}`:"—","僅計有單位數資料"),
    metric("已啟動或具備",num(active,0),"actual／ramp／qualified"),
    metric("判讀原則",isDigitalService(vm.company.industry)?"合作 ≠ 收入":"到位 ≠ 放量",isDigitalService(vm.company.industry)?"仍需付費採用與回收驗證":"仍需利用率與出貨驗證"),
  ]);
}

function ruleRead(vm){
  const rules=[...vm.signalRules].sort((a,b)=>b.weight-a.weight);
  return bullets([
    rules.length?`權重較高的觀察項目：${rules.slice(0,3).map(rule=>rule.metric).join("、")}。`:null,
    "升級條件應由連續數據支持；單月創高或單一公告不足以改變完整判讀。",
    "若任一關鍵條件跌入降級區間，先回到來源與定義核對，再調整研究情境。",
  ]);
}

function outlineGrid(yearA,yearB,renderedTitles){
  const titles=renderedTitles??[
    "投資摘要與研究框架","已實現財務表現","月營收動能","產品組合與分部結構",
    "獲利結構與營運槓桿",`${yearA}F 獲利與情境區間`,`${yearB}F 成長與獲利兌現`,
    "情境、敏感度與判讀邏輯","產能、能力與成長兌現","驗證訊號與目前狀態",
    "升降級規則與觸發條件","催化劑與風險矩陣","研究結論","資料來源與研究界線",
  ];
  return `<div class="outline-grid">${titles.map((title,index)=>`<div class="outline-item"><b>${String(index+1).padStart(2,"0")}</b><span>${esc(title)}</span></div>`).join("")}</div>`;
}

function actualBridge(vm){
  const rows=headlineActuals(vm);
  const latest=rows.at(-1),previous=rows.at(-2);
  const cards=[
    {title:"營收層",body:latest?`${latest.period} 營收 ${num(latest.revenue,1)} 百萬。`:"目前沒有足夠實績。",note:latest&&previous?`較 ${previous.period} ${signedPct((latest.revenue/previous.revenue-1)*100)}。`:"尚無前期比較。"},
    {title:"利潤層",body:latest?`毛利率 ${pct(latest.grossMargin)}、營益率 ${pct(latest.operatingMargin)}。`:"目前沒有足夠實績。",note:latest&&previous?`毛利率較前期 ${signedPct(latest.grossMargin-previous.grossMargin)}。`:"尚無前期比較。"},
    {title:"每股層",body:latest?`EPS ${num(latest.eps)} 元，${netMarginLabel(vm)} ${pct(latest.netMargin)}。`:"目前沒有足夠實績。",note:latest&&previous?`EPS 較前期 ${signedNum(latest.eps-previous.eps,2)} 元。`:"尚無前期比較。"},
  ];
  return `<div class="twocol">${cards.map(card=>`<div class="split good"><h3>${esc(card.title)}</h3><p>${esc(card.body)}</p><small>${esc(card.note)}</small></div>`).join("")}</div>`;
}

function monthlyMetrics(vm){
  const config=vm.dashboard.monthlyRevenue;
  const rows=[...vm.monthlyRevenue].filter(row=>row.year===config.focusYear&&row.month<=config.cumulativeThroughMonth);
  const latest=[...vm.monthlyRevenue].sort((a,b)=>a.year-b.year||a.month-b.month).at(-1);
  const complete=rows.length===config.cumulativeThroughMonth && new Set(rows.map(row=>row.month)).size===config.cumulativeThroughMonth && rows.every(row=>row.month>=1 && Number.isFinite(row.revenue));
  const cumulative=complete?rows.reduce((sum,row)=>sum+row.revenue,0)/(config.unitDivisor||1):null;
  const published=Number.isFinite(config.reportedCumulative)?config.reportedCumulative/(config.unitDivisor||1):null;
  const cumulativeNote=published!==null&&complete?`逐月公告加總 ${num(cumulative,1)}；差異 ${published?num(Math.abs((published-cumulative)/published)*100,3):"—"}%${Number.isFinite(config.reportedCumulativeYoy)?`；公告累計年增 ${pct(config.reportedCumulativeYoy)}`:""}`:(complete?"公開月營收加總":"月份未齊，不以部分月份估算");
  return metrics([
    metric(`${config.focusYear} 1-${config.cumulativeThroughMonth}M ${published!==null?"公告累計":"累計"}`,`${num(published??cumulative,1)} ${config.unitLabel}`,cumulativeNote),
    metric("最新月營收",latest?`${num(latest.revenue/(config.unitDivisor||1),1)} ${config.unitLabel}`:"—","最新可得月份"),
    metric("最新月增率",latest?pct(latest.mom):"—","單月動能"),
    metric("最新年增率",latest?pct(latest.yoy):"—","需求方向"),
  ]);
}

function marginVisual(vm){
  // Keep the profitability chart and table to the same four latest disclosed periods;
  // older financial data remains available in the full actuals section and database.
  const rows=orderedActuals(vm).slice(-4);
  const max=Math.max(...rows.flatMap(row=>[row.grossMargin,row.operatingMargin,row.netMargin].filter(Number.isFinite)),50);
  const series=[
    ["gross","毛利率",row=>row.grossMargin],
    ["operating","營益率",row=>row.operatingMargin],
    ["net",netMarginLabel(vm),row=>row.netMargin],
  ];
  const legend=`<div class="chart-legend" aria-label="利潤率圖例">${series.map(([key,label])=>`<span class="${key}"><i></i>${esc(label)}</span>`).join("")}</div>`;
  return ResearchChart(`${legend}<div class="bars">${series.flatMap(([key,label,get])=>rows.map(row=>`<div class="margin-bar ${key}"><span>${esc(label)} ${esc(row.period)}</span><i><b style="width:${Math.max(2,(get(row)||0)/max*100)}%"></b></i><strong>${pct(get(row))}</strong></div>`)).join("")}</div>`,"Profitability trend");
}

function forecastBridge(vm,year){
  const rows=vm.forecasts.filter(row=>row.fiscalYear===year);
  const headline=rows.find(row=>row.scenario===vm.dashboard.forecastScenario)??rows[0];
  const low=rows.find(row=>row.scenario==="bear")??rows[0],high=rows.find(row=>row.scenario==="bull")??rows.at(-1);
  return `<div class="twocol"><div class="split good"><h3>營收條件</h3><p>${headline?`${year}F ${scenarioLabel(headline.scenario)}情境 ${num(headline.revenue,1)} 百萬；悲觀／樂觀區間 ${num(low?.revenue,1)}–${num(high?.revenue,1)} 百萬。`:"缺少可用預估。"}</p><small>先觀察需求、出貨與產品組合是否支持區間上緣。</small></div><div class="split"><h3>獲利條件</h3><p>${headline?`${scenarioLabel(headline.scenario)}情境 EPS ${num(headline.eps)} 元、毛利率 ${pct(headline.grossMargin)}。`:"缺少可用預估。"}</p><small>${esc(vm.dashboard.focusMetric.label)}是獲利兌現的重要觀察軸。</small></div></div>`;
}

function mixVisual(vm){
  const rows=vm.segments.filter(row=>Number.isFinite(row.share));
  if(rows.length)return `<div class="mix-bars">${rows.map(row=>`<div data-kind="${row.isEstimate?"estimate":"actual"}"><span>${esc(row.period)} · ${esc(row.segment)}</span><i><b style="width:${Math.max(2,Math.min(100,row.share))}%"></b></i><strong>${pct(row.share)}</strong>${row.isEstimate?SourceLabel("estimate"):SourceLabel(row.evidenceClass)}</div>`).join("")}</div>`;
  return `<div class="segment-cards">${vm.segments.map(row=>`<article>${SourceLabel(row.evidenceClass)}<b>${esc(row.segment)}</b><span>${esc(row.period)} · 官方未揭露占比</span></article>`).join("")}</div>`;
}

function cagrMetrics(vm){
  return vm.dashboard.cagrCards.map(card=>{
    const target=vm.forecasts.find(row=>row.fiscalYear===card.targetYear&&row.scenario===vm.dashboard.forecastScenario);
    const value=cagr(card.baseValue,target?.[card.field],card.years);
    return metric(card.label,value==null?"—":pct(value),`${card.baseYear}A → ${card.targetYear}F`);
  });
}

function ruleCards(vm){
  return DecisionRuleTable(table(["Metric","Weight","Upgrade","Watch","Downgrade"],makeRows(vm.signalRules,[rule=>esc(rule.metric),rule=>num(rule.weight,1),rule=>esc(rule.greenCondition),rule=>esc(rule.yellowCondition),rule=>esc(rule.redCondition)]),"decision-rule-research-table"));
}

const closingRefinementCss=`.conclusion-page{grid-template-rows:auto auto minmax(0,1fr) auto;gap:12px}.next-stage{padding:16px 18px;background:var(--ink);color:#fff}.next-stage-head{display:flex;align-items:end;justify-content:space-between;gap:18px;margin-bottom:13px}.next-stage-head h3{margin:0;font-size:15px;letter-spacing:0}.next-stage-head p{max-width:290px;margin:0;font-size:8px;line-height:1.5;color:#bfd0df;text-align:right}.priority-track{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));position:relative}.priority-track:before{content:"";position:absolute;left:8%;right:8%;top:14px;height:1px;background:#557087}.priority-track article{position:relative;padding:0 18px 0 0}.priority-track article:before{content:"";display:block;width:10px;height:10px;margin:9px 0 12px;border:4px solid var(--ink);outline:2px solid #35d0ba;background:#35d0ba;position:relative;z-index:1}.priority-track b{display:block;font-size:8px;color:#35d0ba}.priority-track strong{display:block;margin-top:5px;font-size:10px;line-height:1.45;color:#fff}.closing-grid.focused{grid-template-columns:minmax(0,1.12fr) minmax(0,.88fr)}.closing-grid.focused .claim-list,.closing-grid.focused .update-list{height:auto}.closing-grid.focused .claim-list li,.closing-grid.focused .update-list li{padding:8px 0}.source-page{grid-template-rows:auto auto minmax(0,1fr) auto;gap:12px}.source-page .source-layout{align-self:start}.source-page .source-records{grid-auto-rows:auto;flex:0 0 auto}.source-page .source-record{padding:8px 0}.evidence-next{min-height:0;padding:15px 17px;background:#eef5fb;border-top:4px solid var(--teal);display:grid;grid-template-rows:auto minmax(0,1fr)}.evidence-next .next-stage-head{margin-bottom:10px}.evidence-next .next-stage-head h3{color:var(--ink);font-size:13px}.evidence-next .next-stage-head p{color:var(--muted)}.evidence-queue{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.evidence-queue article{padding:12px;background:#fff;border-top:2px solid var(--blue)}.evidence-queue b{display:block;font:800 10px Arial;color:var(--blue)}.evidence-queue strong{display:block;margin:7px 0 5px;font-size:9.5px;line-height:1.45}.evidence-queue span{display:block;font-size:7.5px;line-height:1.45;color:var(--muted)}`;

// Only the Kinsus independently bound revised segment representation changes
// this rendering path; existing signed reports and unrelated issuers retain it.
export function hasKinsusOfficialSegmentRevision(vm){
  if(vm.company?.slug!=="kinsus-3189"||String(vm.company?.ticker)!=="3189"||!Array.isArray(vm.segments)||vm.segments.length!==8)return false;
  const expected=new Set(["2024FY","2025FY","2026Q3","2026YTDQ3"]);
  const groups=new Map();
  for(const r of vm.segments){
    if(!expected.has(r.period)||r.evidenceClass!=="official"||r.isEstimate!==false||r.currency!=="TWD"||r.scale!=="million"||
       !["載板部門","光學部門"].includes(r.segment)||typeof r.id!=="string"||!r.id.startsWith("official-segment-")||
       !Number.isFinite(r.revenue)||!Number.isFinite(r.share)||!r.sourceIds?.length||!r.claimIds?.length)return false;
    const names=groups.get(r.period)??new Set();if(names.has(r.segment))return false;names.add(r.segment);groups.set(r.period,names);
  }
  return groups.size===4&&[...groups.values()].every(g=>g.size===2);
}
export function kinsusSegmentBasisDisclosure(vm){
  if(!hasKinsusOfficialSegmentRevision(vm)||!Array.isArray(vm.claims))return [];
  const wanted=[["official-segment-basis-disclosure-fy","kinsus-3189-official-2025fy"],["official-segment-basis-disclosure-quarter","kinsus-3189-official-2026q3"]];
  const claims=wanted.map(([id,sid])=>vm.claims.find(c=>c.id===id&&c.evidenceClass==="official"&&c.sourceIds?.length===1&&c.sourceIds[0]===sid&&typeof c.text==="string"&&c.text.trim()));
  return claims.every(Boolean)?claims.map(c=>c.text):[];
}
export function kinsusScenarioReaderNote(vm,study,scenario){
  const latestSingle=hasKinsusOfficialSegmentRevision(vm)&&study.sensitivityCohort==="latestComparable" ? study.latestComparable.find(r=>r.fiscalYear===scenario.year&&r.sampleCount===1&&Number.isFinite(r.singleEstimate)&&r.singleEstimate===scenario.eps[1]&&r.sampleDateFrom===r.sampleDateTo&&/^\d{4}-\d{2}-\d{2}$/.test(r.sampleDateFrom)&&/^\d{4}-\d{2}-\d{2}$/.test(study.latestFinancialRelease)) : null;
  return latestSingle&&latestSingle.sampleDateFrom>study.latestFinancialRelease ? `${scenario.year}F基準${latestSingle.singleEstimate.toFixed(2)}元為${study.latestFinancialRelease}財報公布後、${latestSingle.sampleDateFrom}單筆券商預估（非共識）；±10%為試算假設，${scenario.multiples.join("/")}倍為假設本益比，不是券商目標價或投資建議。` : scenario.note;
}
function conclusionPage(vm){
  const statusCounts={green:0,yellow:0,red:0};
  vm.ranking.forEach(row=>{if(statusCounts[row.status]!==undefined)statusCounts[row.status]+=1});
  const claims=hasKinsusOfficialSegmentRevision(vm)&&vm.dashboard.brokerStudy ? vm.thesis.claimIds.map(id=>vm.claims.find(c=>c.id===id)).filter(Boolean).slice(0,4) : vm.claims.slice(0,4);
  const priorities=vm.dashboard.verificationChain.slice(0,3);
  const followups=vm.dashboard.verificationChain.slice(3);
  return `<div class="conclusion-page">
    <section class="decision-summary">
      <div class="decision-summary-copy"><h2>核心結論</h2><p class="decision-conclusion">${esc(vm.dashboard.conclusion)}</p><p class="decision-context">${esc(vm.thesis.summary)}</p></div>
      <div class="status-strip">
        <article class="green"><strong>${statusCounts.green}</strong><span>支持訊號</span></article>
        <article class="yellow"><strong>${statusCounts.yellow}</strong><span>待確認</span></article>
        <article class="red"><strong>${statusCounts.red}</strong><span>風險訊號</span></article>
      </div>
    </section>
    <section class="next-stage">
      <div class="next-stage-head"><h3>下階段先看這三件事</h3><p>依研究驗證順序排列；先確認領先訊號，再判斷原始投資論點是否需要調整。</p></div>
      <div class="priority-track">${priorities.map((item,index)=>`<article><b>優先 ${index+1}</b><strong>${esc(item)}</strong></article>`).join("")}</div>
    </section>
    <div class="closing-grid focused">
      <section class="closing-panel">
        <div class="closing-head"><h3>支持目前判斷的證據</h3><span>${claims.length} 項研究主張</span></div>
        <ol class="claim-list" style="height:100%;grid-template-rows:repeat(${Math.max(claims.length,1)},minmax(0,1fr))">${claims.map((claim,index)=>`<li><b>${String(index+1).padStart(2,"0")}</b><div><strong>${esc(evidence[claim.evidenceClass]??claim.evidenceClass)}</strong><p>${esc(claim.text)}</p><small>信心 ${esc(claim.confidence)}</small></div></li>`).join("")}</ol>
      </section>
      <section class="closing-panel">
        <div class="closing-head"><h3>後續追蹤項目</h3><span>${followups.length} 個驗證節點</span></div>
        <ol class="update-list" style="height:100%;grid-template-rows:repeat(${Math.max(followups.length,1)},minmax(0,1fr))">${followups.map((item,index)=>`<li><b>${String(index+4).padStart(2,"0")}</b><span>${esc(item)}</span></li>`).join("")}</ol>
      </section>
    </div>
    <div class="decision-boundary"><b>目前判讀邊界</b><p>${esc(vm.dashboard.currentView)}</p><small>${esc(vm.dashboard.estimateNote)}</small></div>
  </div>`;
}

export const ACTER_CROSS_TABLE_DISCLOSURE_NOTE='【跨表差異揭露】2025年合併財報實體頁8銷貨收入為2025年1,057,442、2024年534,247千元；實體頁51主要產品/服務線「高科技設備材料銷售及服務業務」為1,057,443、534,190千元，差+1、-57千元，兩表分類不直接視為一對一，原因未確認；兩表總營收一致。本報告未引用該分項為營收或預估依據。';
export function officialCrossTableDisclosure(company,source){return company.slug==="acter-5536" && source.evidenceClass==="official" && ["acter-2025fy","acter-5536-acter-2025fy"].includes(source.id) && source.url==="https://www.acter.com.tw/investors/financial-report/report/download/pg2/%E8%81%96%E6%9A%89114Q4%E5%90%88%E4%BD%B5%E8%B2%A1%E5%A0%B1-FINAL.pdf" && typeof source.notes==="string" && source.notes.includes("bb896160e9f72349b9e03b4b5d44291d198ed87ee5fc60503acec0d2812ad036") && source.notes.slice(source.notes.indexOf("【跨表差異揭露】"))===ACTER_CROSS_TABLE_DISCLOSURE_NOTE ? ACTER_CROSS_TABLE_DISCLOSURE_NOTE : "";}

function sourcePage(vm){
  const directorySources=vm.schemaVersion==="1.1.0"&&Array.isArray(vm.epcSourceDirectoryIds)?vm.sources.filter(x=>vm.epcSourceDirectoryIds.includes(x.id)):vm.sources;
  const counts=Object.fromEntries(Object.keys(evidence).map(key=>[key,vm.sources.filter(source=>source.evidenceClass===key).length]));
  const monthSources=directorySources.filter(source=>source.evidenceClass==="official"&&/^https:\/\/mopsov\.twse\.com\.tw\/nas\/t21\/(?:sii|otc)\/t21sc03_/.test(source.url??"")&&source.coveredPeriods?.length===1&&/^\d{4}-\d{2}$/.test(source.coveredPeriods[0]));
  const monthIds=new Set(monthSources.map(x=>x.id));
  const monthYears=[...new Set(monthSources.map(x=>x.coveredPeriods[0].slice(0,4)))].sort();
  const monthCards=monthYears.map(year=>{const group=monthSources.filter(x=>x.coveredPeriods[0].startsWith(year));return `<article class="source-record"><b>月</b><div><strong>公開資訊觀測站｜${year} 月營收（${group.length} 份）</strong><small>${group.map(x=>`<a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.coveredPeriods[0].slice(5))}月</a>`).join(" · ")}</small></div></article>`}).join("");
  const sourceDisclosure=source=>officialCrossTableDisclosure(vm.company,source);
  const sourceCards=directorySources.filter(source=>!monthIds.has(source.id)).map((source,index)=>`<article class="source-record"><b>${String(index+1).padStart(2,"0")}</b><div>${SourceLabel(source.evidenceClass)}<strong>${esc(source.provider)}｜${esc(source.title)}</strong>${vm.sources.length>12?(sourceDisclosure(source)?`<p class="source-cross-table-disclosure">${esc(sourceDisclosure(source))}</p>`:""):`<p>${esc(source.notes??"用於本報告的研究佐證。")}</p>`}<small>${esc(source.publishedDate??source.accessedDate??"日期未標示")} · 信心 ${esc(source.confidence)}</small></div></article>`).join("");
  const legend=Object.entries(evidence).map(([key,label])=>`<article class="method-row ${key}"><div><b>${SourceLabel(key)} ${esc(label)}</b><span>${counts[key]??0} 筆來源</span></div><p>${key==="official"?"公司或主管機關直接揭露":key==="third_party_fact"?"可由公開資料交叉核對":key==="market_consensus"?"市場模型或共識，非公司承諾":"依公開資料推導並明確標示"}</p></article>`).join("");
  const evidencePriorities=vm.dashboard.verificationChain.slice(0,3);
  return `<div class="source-page">
    <div class="research-meta">
      <article><span>研究版本</span><strong>${esc(vm.report.version)}</strong></article>
      <article><span>資料截止日</span><strong>${esc(vm.asOfDate)}</strong></article>
      <article><span>公開來源</span><strong>${vm.sources.length}</strong></article>
      <article><span>研究主張</span><strong>${vm.claims.length}</strong></article>
    </div>
    <div class="source-layout">
      <section class="source-directory"><div class="closing-head"><h3>公開資料來源目錄</h3><span>可追溯至原始出處</span></div><div class="source-records">${sourceCards}${monthCards}</div></section>
      <section class="evidence-method"><div class="closing-head"><h3>證據分級方法</h3><span>事實與推論分開</span></div>${legend}</section>
    </div>
    <section class="evidence-next">
      <div class="next-stage-head"><h3>下一輪需要補強的公開證據</h3><p>追蹤項目必須由公司公告、主管機關資料或可交叉核對的公開事實支持。</p></div>
      <div class="evidence-queue">${evidencePriorities.map((item,index)=>`<article><b>Evidence ${String(index+1).padStart(2,"0")}</b><strong>${esc(item)}</strong><span>取得新公開資料後，重新核對目前結論與訊號狀態。</span></article>`).join("")}</div>
    </section>
    <div class="source-boundary"><b>公開與排除原則</b><p>${esc(vm.dashboard.estimateNote)}</p><small>公開事實可揭露；研究情境必須標示；未公開的本土／外資研究機構、法人或客戶資訊不納入公開報告。</small></div>
  </div>`;
}


function eq01Latest(eq) {
  return [...(eq?.periods ?? [])].sort((a,b) => a.period.localeCompare(b.period)).at(-1) ?? null;
}
function eq01Ratio(row) {
  return typeof row?.nonOperatingNet === "number" && typeof row?.pretaxIncome === "number" && Math.abs(row.pretaxIncome) > 1e-8
    ? row.nonOperatingNet / row.pretaxIncome * 100 : null;
}
function eq01Summary(eq) {
  if (!eq) return "";
  const row = eq01Latest(eq);
  const evaluation = evaluateEarningsQuality(eq);
  const alert = evaluation.requiresL2;
  const title = alert ? "業外收入警報 🚨" : "業外損益檢查";
  return '<div class="metrics">'
    + metric("財報每股盈餘", num(row?.reportedEps), row?.period ?? "—")
    + metric("扣除特殊收益後的 EPS", row?.normalizedEps == null ? "待驗證" : num(row.normalizedEps), "是否可持續的獲利")
    + metric("業外損益占稅前獲利", pct(eq01Ratio(row)), "此為業外損益淨額，非全部權益法收益")
    + metric(title, readerEarningsLabel(eq.reviewStatus, alert), alert ? "需確認業外損益是否來自一次性項目" : "未達重大異常檢查門檻")
    + '</div><p class="fineprint">'
    + esc(eq.l2?.status === "PARTIAL" ? eq.l2.summary :
      (eq.coverageNote || eq.valuation.notes || "特殊收益未必持續發生；未實現投資評價不能當作營運現金收入。"))
    + '</p>';
}
function eq01DeepDive(vm, mode = "overview") {
  const eq = vm.earningsQuality, evaluation = evaluateEarningsQuality(eq);
  const rows = [...eq.periods].sort((a,b)=>a.period.localeCompare(b.period));
  const detail = rows.flatMap(row => row.adjustments.map(adj => ({
    period: row.period, category: adj.category, realization: adj.realization,
    pretax: adj.pretaxAmount, epsImpact: adj.epsImpact, method: adj.method
  })));
  const periodTable = table(["期間","業外淨額","稅前淨利","業外占比","財報 EPS","扣除特殊收益後 EPS"],makeRows(rows,[
    r=>esc(r.period),r=>num(r.nonOperatingNet,1),r=>num(r.pretaxIncome,1),r=>pct(eq01Ratio(r)),r=>num(r.reportedEps),r=>r.normalizedEps == null ? "待驗證" : num(r.normalizedEps)
  ]));
  const adjustTable = detail.length ? table(["期間","特殊損益來源","已實現／未實現","稅前影響","每股盈餘影響","估算依據"],makeRows(detail,[
    r=>esc(r.period),r=>esc(readerAdjustmentCategory(r.category)),r=>esc(readerRealization(r.realization)),r=>num(r.pretax,1),r=>r.epsImpact == null ? "待驗證" : num(r.epsImpact),r=>esc(r.method)
  ])) : '<p class="narrative">目前沒有可可靠量化的特殊收益調整項目；未能驗證的金額不填入零。</p>';
  if (mode === "overview") return eq01Summary(eq)
    + module("逐期檢查","財報獲利與可持續獲利的差距",periodTable,"wide")
    + '<p class="fineprint">業外損益可能包含股利、匯兌、投資評價與關聯企業收益。扣除特殊收益後的每股盈餘若無法確認稅後金額，應顯示「待驗證」，而不是推定為零。</p>';
  const alertItems = readerEarningsAlerts(evaluation.reasons,eq);
  return module("深入追查","業外收益從哪裡來？",adjustTable,"wide")
    + module("警報原因","為什麼這份財報需要留意？",bullets([
      ...alertItems,
      "目前已查核的部分（"+readerEarningsReviewLabel(eq.l2.status)+"）："+eq.l2.summary,
      "對估值的影響："+readerInvestmentBasis(eq.valuation.epsBasis,eq.valuation.prospectiveModelOnly)+"。"+eq.valuation.notes,
    ]),"note")
    + '<p class="fineprint">盈餘品質檢查：'+esc(readerEarningsLabel(eq.reviewStatus,evaluation.requiresL2))
    +'｜資料核對人：'+esc(eq.reviewer)+'｜核對日期：'+esc(eq.reviewedAt)
    +'｜'+esc(eq.notes)+'</p>';
}

function standardPages(vm){
  const actuals=headlineActuals(vm);
  const latest=actuals.at(-1)??{};
  const months=[...vm.monthlyRevenue].sort((a,b)=>a.year-b.year||a.month-b.month);
  const latestMonth=months.at(-1)??{};
  const selectedForecasts=vm.headlineForecasts;
  const forecastYears=[...new Set(vm.forecasts.map(row=>row.fiscalYear))].sort((a,b)=>a-b);
  const forecastYearA=forecastYears[0]??selectedForecasts[0]?.fiscalYear??"最新";
  const forecastYearB=forecastYears.at(-1)??forecastYearA;
  const latestMonthLabel=latestMonth.year?`${latestMonth.year}/${String(latestMonth.month).padStart(2,"0")}`:"最新月份";
  const financialMetrics=metrics([
    metric(`${latest.period??"最新"} 營收`,num(latest.revenue,1),vm.dashboard.quarterlyRevenue?"USD million／已實現":"百萬元／已實現"),
    metric(`${latest.period??"最新"} 毛利率`,pct(latest.grossMargin),"產品組合與成本"),
    metric(`${latest.period??"最新"} 營益率`,pct(latest.operatingMargin),"營運槓桿"),
    metric(`${latest.period??"最新"} EPS`,num(latest.eps),"元／已實現"),
  ]);
  const mixClaims=vm.claims.slice(0,3).map(claim=>claim.text);
  const capacityNotes=vm.capacity.map(row=>`${row.label}：${row.notes??row.status}`);
  const forecastNotes=selectedForecasts.map(row=>`${row.fiscalYear}F ${scenarioLabel(row.scenario)}：${row.notes??"依研究情境推估"}`);
  const latestSignalNotes=vm.ranking.filter(row=>row.status!=="green").slice(0,4).map(row=>{
    const text=vm.company.slug==="liteon-2301" ? signalFollowup(vm,row) : row.notes;
    return `${signalMetricLabel(vm,row)}：${text}`;
  });
  const pages=[
    {
      section:standardSection("standard-summary","投資摘要與研究框架",["signalSnapshots","forecasts"]),
      content:`<div class="company-identity"><div><em>COMPANY DOSSIER</em><h2>${esc(vm.company.ticker)} ${esc(vm.company.name)}</h2><p>${esc(vm.company.industry)}</p></div><dl><div><dt>Research date</dt><dd>${esc(vm.asOfDate)}</dd></div><div><dt>Version</dt><dd>${esc(vm.report.version)}</dd></div></dl></div>${renderers.summary(vm)}<h3>關鍵財務座標</h3>${renderers["kpi-grid"](vm)}${module("RESEARCH MAP","完整研究版閱讀順序",outlineGrid(forecastYearA,forecastYearB),"wide")}`,
    },
    {
      section:standardSection("standard-actuals","已實現財務表現",["actuals"]),
      content:`${financialMetrics}${financialChangeMetrics(vm)}${module("ACTUALS","季度／年度財務對照",actualTable(vm),"wide")}${module("BRIDGE","營收到 EPS 的實績橋接",actualBridge(vm),"wide")}${module("READ-THROUGH","實績變化怎麼讀",bullets(["先確認營收成長是否已穿透到毛利、營益與 EPS。",latest.period?`${latest.period} 是目前最新已實現觀察點，預估數不與實績混列。`:null]),"note")}`,
    },
    {
      section:vm.dashboard.monthlyRevenue===null?standardSection("standard-quarterly","已公告財年季營收動能",["actuals"]):standardSection("standard-monthly","月營收動能",["monthlyRevenue"]),
content:vm.dashboard.monthlyRevenue===null?module("MOMENTUM","官方季度營收（美元）",quarterlyRevenueContent(vm),"wide"):`${monthlyMetrics(vm)}${module("MOMENTUM",`${latestMonthLabel} 月營收與近期趨勢`,`<div class="module-grid"><div>${compactBars(vm)}${ResearchAnnotation(monthlyAnnotation(vm))}</div><div>${monthlyTable(vm)}</div></div>`,"wide")}${module("READ-THROUGH","近期動能判讀",bullets([latestMonth.revenue!=null?`最新月營收 ${num(latestMonth.revenue/(vm.dashboard.monthlyRevenue.unitDivisor||1),1)} ${vm.dashboard.monthlyRevenue.unitLabel}。`:null,Number.isFinite(latestMonth.mom)?`月增率 ${pct(latestMonth.mom)}；${latestMonth.mom<0?"最新月回落，需觀察後續能否維持高檔":"營收成長仍需觀察後續是否延續"}。`:null,Number.isFinite(latestMonth.yoy)?`年增率 ${pct(latestMonth.yoy)}，可作為需求方向的公開事實訊號。`:null,vm.dashboard.currentView]),"note")}`,
    },
    {
      section:standardSection("standard-mix","產品組合與分部結構",["segments","actuals","demandOutlook","competitorComparison"]),
      content:`${module("MIX SHIFT","營收結構變化",mixVisual(vm))}${vm.segments.some(row=>row.isEstimate)?ResearchAnnotation("研究估計與公司實績分列；mix 上升仍需驗證能否穿透至毛利率。"):""}${module("DISCLOSURE","分部／應用資料",segmentTable(vm),"wide")}${marketStructureModule(vm)}${module("READ-THROUGH","組合如何影響結論",bullets(mixClaims),"note")}`,
    },
    {
      section:standardSection("standard-profitability","獲利結構與營運槓桿",["actuals"]),
content:`${module("PROFITABILITY",`毛利、營益與${netMarginLabel(vm)}對照`,profitabilityTable(vm),"wide")}${module("MARGIN PROFILE","各利潤率的實績輪廓",marginVisual(vm),"wide")}${ResearchAnnotation("GM 改善後，OP Margin 是否同步穿透？")}${module("MARGIN READ-THROUGH","獲利結構判讀",profitabilityRead(vm),"note")}${vm.earningsQuality ? module("財報提醒",evaluateEarningsQuality(vm.earningsQuality).requiresL2 ? "業外收入警報 🚨" : "業外損益檢查",eq01Summary(vm.earningsQuality),"wide") : module("FOCUS","需要連續驗證的指標",bullets([`毛利率與 ${vm.dashboard.focusMetric.label} 是否同步改善。`,`營收放量後，營益率是否能維持而非被折舊、費用或低毛利產品抵銷。`]),"note")}`,
    },
    {
      section:standardSection("standard-forecast-a",`${forecastYearA}F 獲利與情境區間`,["forecasts"]),
      content:`${forecastMetricsForYear(vm,forecastYearA)}${module("FORECAST",`${forecastYearA}F 悲觀／基準／樂觀`,forecastTableForYear(vm,forecastYearA),"wide")}${module("EPS RANGE",`${forecastYearA}F 情境區間`,epsRangeLine(vm,forecastYearA),"wide")}${module("BRIDGE",`${forecastYearA}F 營收與獲利條件`,forecastBridge(vm,forecastYearA),"wide")}${module("ASSUMPTIONS",`${forecastYearA}F 基準情境需要成立的條件`,forecastRead(vm,forecastYearA),"note")}`,
    },
    {
      section:standardSection("standard-forecast-b",`${forecastYearB}F 成長與獲利兌現`,["forecasts"]),
      content:`${forecastMetricsForYear(vm,forecastYearB)}${metrics(cagrMetrics(vm))}${module("FORECAST",`${forecastYearB}F 悲觀／基準／樂觀`,forecastTableForYear(vm,forecastYearB),"wide")}${module("EPS RANGE",`${forecastYearB}F 情境區間`,epsRangeLine(vm,forecastYearB),"wide")}${module("BRIDGE",`${forecastYearB}F 營收與獲利條件`,forecastBridge(vm,forecastYearB),"wide")}${module("READ-THROUGH",`${forecastYearA}F → ${forecastYearB}F 的關鍵假設`,forecastRead(vm,forecastYearB),"note")}`,
    },
    {
      section:standardSection("standard-sensitivity","情境、敏感度與判讀邏輯",["forecasts"]),
      content:`${module("SENSITIVITY","跨年度結果區間",scenarioRangeTable(vm),"wide")}${module("SCENARIO MATRIX","完整情境矩陣",scenarioTable(vm),"wide")}${ResearchAnnotation(`EPS 對 ${vm.dashboard.focusMetric.label} 與營收情境最敏感；基準值以淡黃線標示。`)}${vm.dashboard.capexSensitivity ? module("CAPEX STRESS","追加資本預算｜折舊與每股盈餘壓力測試",capexSensitivityTable(vm),"wide") : module("HOW TO READ","情境怎麼用",scenarioRead(vm),"note")}<p class="fineprint">${esc(vm.dashboard.estimateNote)}</p>`,
    },
    {
      section:standardSection("standard-capacity","產能、能力與成長兌現",["capacity"]),
      content:`${capacityMetrics(vm)}${TechnicalSketch(vm.company.industry,"capacity")}${module("CAPACITY MAP","公開能力與擴張節點",capacityTable(vm),"wide")}${ResearchAnnotation(isDigitalService(vm.company.industry)?"合作涵蓋人數 ≠ 付費人數；產品能力仍需收入與回收驗證。":"Capability ≠ qualification；設備到位也不等於營收已實現。")}${module("EVIDENCE","從投入到營收的判讀",bullets(capacityNotes),"note")}<div class="verification-chain">${vm.dashboard.verificationChain.map((item,index)=>`<div><b>${index+1}</b><span>${esc(item)}</span></div>`).join("")}</div>`,
    },
    {
      section:standardSection("standard-signals","驗證訊號與目前狀態",["signalSnapshots"]),
      content:`${module("CURRENT SIGNALS","目前紅綠燈",renderers.signals(vm))}${module("CURRENT READING","下一階段先看什麼",bullets(latestSignalNotes.length?latestSignalNotes:["目前訊號多數偏正向，仍需等待新實績回填。","不要只用單一紅綠燈改變完整研究結論。"]),"note")}`,
    },
    {
      section:standardSection("standard-rules","升降級規則與觸發條件",["signalRules"]),
      content:`${module("DECISION RULES","後續怎麼升級或降級",ruleCards(vm),"wide")}${module("RULES OF USE","訊號規則的使用方式",ruleRead(vm),"note")}`,
    },
    {
      section:standardSection("standard-risks","催化劑與風險矩陣",["catalysts","risks"]),
      content:`${renderers["catalysts-risks"](vm)}${module("BOUNDARY","判讀邊界",`<p class="narrative">${esc(vm.dashboard.currentView)}</p><p class="fineprint">${esc(vm.dashboard.estimateNote)}</p>`,"note")}`,
    },
    {
      section:standardSection("standard-conclusion","研究結論",["signalSnapshots","forecasts"],false),
      content:conclusionPage(vm),
    },
    {
      section:standardSection("standard-sources","資料來源、證據等級與研究界線",["sources"],false),
      content:sourcePage(vm),
    },
  ];
  if(vm.dashboard.brokerStudy){
    const study=vm.dashboard.brokerStudy,scenario=vm.dashboard.brokerEpsSensitivity,charts=renderBrokerStudyCharts(study,scenario,vm.company.currency);
    const scenarioReaderNote=kinsusScenarioReaderNote(vm,study,scenario);
    const claims=(prefixes)=>vm.claims.filter(c=>prefixes.some(p=>c.id.startsWith(p)||c.id.startsWith(vm.company.slug+"-"+p))).slice(0,6).map(c=>c.text);
    const evidencePage=(id,title,labels,prefixes,missing)=>({section:standardSection(id,title,["claims"],false),content:module(labels,title,bullets(claims(prefixes).length?claims(prefixes):[missing]),"wide")});
    const row=orderedActuals(vm),recent={...vm,actuals:row.slice(-7)},older={...vm,actuals:row.slice(0,Math.max(0,row.length-7))};
    const eq=vm.earningsQuality;
    const p=[pages[0],
      {section:standardSection("generic-actuals","最新實績與財務變化",["actuals"],false),content:financialMetrics+financialChangeMetrics(vm)+module("ACTUALS","最新七期實績",actualTable(recent),"wide")},pages[2],
      hasKinsusOfficialSegmentRevision(vm) ? {section:standardSection("generic-business","業務、產品與市場結構",["segments","claims"],false),content:module("OFFICIAL SEGMENTS","官方外部客戶收入（TWD 百萬元）",segmentTable(vm),"wide")+module("PUBLIC DISCLOSURE","產品與部門利益（非合併營業利益）",bullets([vm.claims.find(c=>c.id==="business-author-2")?.text,vm.claims.find(c=>c.id==="market-author-4")?.text,...kinsusSegmentBasisDisclosure(vm)].filter(Boolean)),"note")} : evidencePage("generic-business","業務、產品與市場結構","BUSINESS",["business-","segments-","market-","geography-"],"尚未取得可核對的業務分部與地區拆分，不推估占比。"),
      {section:standardSection("generic-profit","營運槓桿與歷史實績",["actuals"],false),content:module("PROFITABILITY","年度實績（完整年度）",actualTable({...vm,actuals:row.filter(r=>/^\d{4}FY$/.test(r.period))}),"wide")+module("QUARTERLY",`各年度單季 EPS（${vm.company.currency}/股）`,table(["年度","Q1","Q2","Q3","Q4"],quarterlyEpsGrid(row).map(({year,values})=>`<tr><td>${year}</td>${values.map(v=>`<td>${esc(v)}</td>`).join("")}</tr>`).join(""),"historical-quarterly-eps")+`<small>未核實：未取得獨立單季法定基本EPS，不以全年減累計推算。</small>`,"wide")+module("OPERATING LEVERAGE","同期間營業獲利",bullets([latest.period?`${latest.period} 營業利益率 ${pct(latest.operatingMargin)}，與同期間毛利率分開觀察。`:"無可核對實績。"]),"note")},
      {section:standardSection("generic-eq","業外收入警報與財報口徑",["earningsQuality"],false),content:module("EARNINGS QUALITY","公司公告與逐期勾稽",bullets([eq?.coverageNote??"業外尚待核實。",eq?.l2?.summary??"業外逐項拆分尚未核實。"]),"wide")+(hasKinsusOfficialSegmentRevision(vm)&&vm.claims.some(c=>c.id==="bridge-2026q3") ? module("OFFICIAL BRIDGE","2026Q3 合併淨利與歸母勾稽",bullets([vm.claims.find(c=>c.id==="bridge-2026q3").text]),"wide"):"")},
      evidencePage("generic-audit","財報公開揭露與會計師意見","PUBLIC DISCLOSURE",["qualified-review-","official-disclosure-","accounting-","restatement-"],"會計師意見須查原始財報，不得假設無保留。"),
      {section:standardSection("generic-broker-eps","券商EPS預估與樣本範圍",[],false),content:module("BROKER ESTIMATES",`歷史參考（非最新共識；截至 ${study.asOf}）`,charts.historyTable,"wide")+module("AFTER FINANCIAL RELEASE","最新財報公布後樣本",charts.currentTable,"wide")},
      {section:standardSection("generic-eps-chart","EPS預估圖及情境區間",[],false),content:module("EPS SCENARIOS",`券商各年度預估；${scenario.year}F 三情境試算（${vm.company.currency}/股）`,charts.chart+charts.range,"wide")},
      {section:standardSection("generic-eps-pe","EPS × 本益比情境矩陣",[],false),content:module("VALUATION SENSITIVITY",`${scenario.year}F 九格估值敏感度（${vm.company.currency}/股）`,charts.matrix,"wide")+module("ASSUMPTIONS","研究參考，不是目標價",esc(scenarioReaderNote),"note")},
      evidencePage("generic-nonop","業外收入來源與穿透範圍","NON-OPERATING",["l2-","nonop-","bridge-"],"業外逐項稅額與歸母分攤尚未完整核實，不計算正常化EPS。"),
      {section:standardSection("generic-verification","財報核實完整度與券商資料覆蓋",["earningsQuality"],false),content:module("VERIFICATION","已核對與未核對項目",bullets([`券商候選文件 ${study.allCandidateDocuments}；獨立來源核對 ${study.independentlyReviewedDocuments}；確認合格 ${study.validBrokerReports}；未計入 ${study.excludedOrUnverifiedDocuments}。`,eq?.l2?.summary??"業外未完整核實。",study.method,...vm.risks.filter(r=>r.evidenceClass!=="official").map(r=>r.title)]),"wide")},
      evidencePage("generic-orders","訂單、工程交付及需求觀察","ORDER & DEMAND",["orders-","contract-","demand-","capacity-"],"在手訂單或設備公開數據未核實，不虛構；以月營收和季報追蹤交付。"),
      evidencePage("generic-cashflow","現金流、合約資產及資本支出","CASH FLOW",["cashflow-","capital-","balance-"],"現金流與合約資產資料尚待逐頁核對，不推算未核實金額。"),
      {section:standardSection("generic-risks","催化劑與風險矩陣",["risks","catalysts"],false),content:renderers["catalysts-risks"]({...vm,risks:vm.risks.filter(r=>r.evidenceClass==="official")})+module("BOUNDARY","後續查核",bullets(["以公司公告核對營收、季度營益率與EPS，券商更新後再比較預估。",vm.dashboard.estimateNote]),"note")},
      pages[12],pages[13]];
    p[0].content=p[0].content.replace(outlineGrid(forecastYearA,forecastYearB),outlineGrid(forecastYearA,forecastYearB,p.map(x=>x.section.title)));
    return p;
  }
  if (vm.dashboard.brokerDerived && vm.risks.length >= 6) {
    const riskIndex = pages.findIndex(item => item.section.id === "standard-risks");
    if (riskIndex < 0) throw new Error("Missing risk page for dense reference report");
    const groups = [];
    for (let i = 0; i < vm.risks.length; i += 4) groups.push(vm.risks.slice(i, i+4));
    pages.splice(riskIndex,1,...groups.map((risks,i)=>({
      section:standardSection(i ? "standard-risks-"+(i+1) : "standard-risks",
        "催化劑與風險矩陣｜"+(i+1), ["catalysts","risks"],false),
      content:renderers["catalysts-risks"]({...vm,risks,catalysts:i ? [] : vm.catalysts})+
        (i===groups.length-1 ? module("BOUNDARY","判讀邊界",
          `<p class="narrative">${esc(vm.dashboard.currentView)}</p><p class="fineprint">${esc(vm.dashboard.estimateNote)}</p>`,"note") : "")
    })));
  }
  if (vm.earningsQuality && evaluateEarningsQuality(vm.earningsQuality).requiresL2) {
    pages.splice(5, 0,
      {
        section:standardSection("standard-eq01-overview","業外收入警報 🚨｜獲利品質檢查",["earningsQuality"]),
        content:eq01DeepDive(vm, "overview"),
      },
      {
        section:standardSection("standard-eq01-trace","業外收入警報 🚨｜投資收益從哪裡來？",["earningsQuality"]),
        content:eq01DeepDive(vm, "trace"),
      },
    );
  }
  const quarters = vm.dashboard.brokerReview ?? [];
  const valuation = vm.earningsQuality?.valuation;
  if (valuation?.epsBasis === "forecast" && valuation.scenarios?.length) {
    const rows = valuation.scenarios;
    const multiples = [...new Set(rows.map(row => row.multiple))].sort((a,b) => a-b);
    const scenarios = [...new Set(sortScenarios(rows).map(row => row.scenario))];
    const matrix = scenarios.map(scenario => {
      const entries = rows.filter(row => row.scenario === scenario);
      const prices = multiples.map(multiple => num(entries.find(row => row.multiple === multiple)?.impliedPrice, 2));
      return `<tr><td>${esc(scenarioLabel(scenario))}</td><td>${num(entries[0].eps, 2)}</td>${prices.map(price => `<td>${price}</td>`).join("")}</tr>`;
    }).join("");
    pages.splice(pages.length - 1, 0, {
      section: standardSection("standard-valuation", "2027 本益比與獲利敏感度", ["earningsQuality"], false),
      content: module("VALUATION", "自建 EPS × 本益比（股價以新台幣元表示）",
        table(["情境", "EPS（元）", ...multiples.map(multiple => `${multiple} 倍`)], matrix), "wide") +
        module("ASSUMPTIONS", "試算基礎", esc(valuation.notes), "note"),
    });
  }
  for (let i = 0; i < quarters.length; i += 2) {
    const group = quarters.slice(i, i + 2);
    const period = group.map(row => row.period).join("、");
    const content = group.map(row =>
      module("券商報告", row.period, bullets(row.reports), "wide") +
      module("財報核對", "實績與仍待驗證的假設", esc(row.assessment), "note")
    ).join("");
    pages.splice(pages.length - 1, 0, {
      section: standardSection(`broker-review-${i + 1}`, `券商觀點與實績｜${period}`, [], false),
      content,
    });
  }
  if(!vm.forecasts.length){
    pages[5]={section:standardSection("public-actual-eps","公開財報 EPS 口徑",["actuals"]),
      content:module("EARNINGS PER SHARE","實績與基本 EPS",actualTable(vm),"wide")};
    pages[6]={section:standardSection("public-actual-notes","公開揭露核對",["claims"]),
      content:module("DISCLOSURE","資料核對重點",bullets(vm.claims.filter(row=>row.evidenceClass==="official").map(row=>row.text)),"wide")};
    if(vm.dashboard.historicalBrokerEpsReference){
      const reference=vm.dashboard.historicalBrokerEpsReference, sensitivity=vm.dashboard.brokerEpsSensitivity;
      const {chart,range,matrix}=renderHistoricalBrokerEpsReference(reference,sensitivity);
      pages[7]={section:standardSection("historical-single-broker-eps","歷史單一券商 EPS 預估",[],false),
        content:module("HISTORICAL BROKER EPS","歷史單一券商預估（非共識）",chart,"wide")
          +module("DISCLOSURE","預估日期與限制",'<p class="narrative">'+esc(vm.dashboard.estimateNote)+'</p>',"note")};
      pages[8]={section:standardSection("historical-broker-eps-range","EPS 假設情境與獲利觀察",[],false),
        content:module("FORECAST SCENARIO",sensitivity.year+"F EPS 示意情境",range,"wide")
          +module("LIMITS","情境並非券商樣本分布",'<p class="narrative">'+esc(sensitivity.note)+'</p>',"note")};
      pages[9]={section:standardSection("historical-broker-eps-pe-matrix","EPS × 本益比情境矩陣",[],false),
        content:module("VALUATION SENSITIVITY","假設估值敏感度",matrix,"wide")};
      pages[0].content=pages[0].content.replace(outlineGrid(forecastYearA,forecastYearB),outlineGrid(forecastYearA,forecastYearB,pages.map(row=>row.section.title)));
    }else if(vm.dashboard.anonymousBrokerEps){
      const liteonScenario = vm.company.slug === "liteon-2301";
      const emcScenarioPages = vm.company.slug === "emc-2383" || liteonScenario;
      pages[7]={section:standardSection("anonymous-broker-eps",emcScenarioPages || vm.profile.brokerReportHeadings ? "EPS 預估矩陣｜券商報告彙整" : "EPS 預估矩陣｜匿名券商彙整",[],false),
        content:module("BROKER EPS ESTIMATES","EPS 預估矩陣",
          (vm.company.slug === "delta-2308" ? brokerEpsMedianChart(vm.dashboard.anonymousBrokerEps) : "")
          +anonymousBrokerEpsTable(vm.dashboard.anonymousBrokerEps)
          +(vm.dashboard.brokerEpsSensitivity ? brokerEpsMedianChart(vm.dashboard.anonymousBrokerEps)+(emcScenarioPages ? "" : renderBrokerEpsSensitivity(vm.dashboard.anonymousBrokerEps,vm.dashboard.brokerEpsSensitivity)) : ""),"wide")
          +module("DISCLOSURE","預估與官方實績分開",`<p class="narrative">${esc(vm.dashboard.estimateNote)}</p>`,"note")};
      if (emcScenarioPages) {
        const sensitivity=vm.dashboard.brokerEpsSensitivity;
        const matrix=renderBrokerEpsSensitivity(vm.dashboard.anonymousBrokerEps,sensitivity,liteonScenario ? 2 : 3);
        if (!matrix) throw new Error("BROKER_SCENARIO_MATRIX_MISSING");
        const {year,eps}=sensitivity;
        pages[8]={section:standardSection("emc-forecast-range", "券商 EPS 情境與獲利觀察", [], false),
          content:module("FORECAST", year+"F 每股盈餘情境", table(
            ["情境","EPS（元）","樣本統計"],
            makeRows(eps.map((value,i)=>({value,i})),[
              row=>["低","基準","高"][row.i],row=>num(row.value,2),
              row=>["樣本最低值","樣本中位數","樣本最高值"][row.i]
            ]), "emc-eps-range"), "wide")
          +module("LIMITS","預估口徑與未列數據",bullets([
            liteonScenario ? "只用 2 份一般 EPS 建立區間；調整後預估另列，不混算。" : "僅以三份可比較券商預估整理 EPS 區間，不代表公司指引。",
            "沒有足夠的同口徑資料建立營收、毛利率或淨利三情境，故不填列。",
            "後續以公司公告的法定基本 EPS 檢視預估兌現程度。"
          ]),"note")};
        pages[9]={section:standardSection("emc-eps-pe-matrix", "EPS × 本益比情境矩陣", [], false),
          content:module("VALUATION","估值敏感度",matrix,"wide")};
      }
      if (vm.company.slug === "delta-2308" && vm.dashboard.brokerDerived) {
        const derived=vm.dashboard.brokerDerived;
        const emptyIndex=pages.findIndex(page=>page.section.id==="standard-sensitivity");
        if (emptyIndex < 0) throw new Error("Missing Delta scenario page");
        pages[emptyIndex]={
          section:standardSection("delta-eps-pe-matrix", "EPS × 本益比情境矩陣", [], false),
          content:deltaEpsPeMatrix(derived.valuation),
        };
        pages[8]={section:standardSection("delta-derived-calculations","歷史預估成長與估值敏感度",[],false),
          content:module("FORECAST EPS","同批歷史券商預估的年度變化",
            table(["2026F 中位數","2027F 中位數","預估年增"],"<tr><td>"+num(derived.cagr.baseEps,2)+"</td><td>"+num(derived.cagr.endEps,2)+"</td><td>"+num(derived.cagr.percent,2)+"%</td></tr>"),"wide")
          +module("HISTORICAL SENSITIVITY","2027F EPS × 歷史倍數試算",
            table(["試算本益比","試算（元）"],derived.valuation.rows.map(v=>"<tr><td>"+String(v.multiple)+" 倍</td><td>"+num(v.impliedPrice,2)+"</td></tr>").join("")),"wide")
          +module("LIMITS","歷史樣本，不是目標價",esc(derived.limitations),"note")};
        pages[0].content=pages[0].content.replace(outlineGrid(forecastYearA,forecastYearB),outlineGrid(forecastYearA,forecastYearB,pages.map(row=>row.section.title)));
      }
      if (vm.profile.brokerReportHeadings && vm.company.slug === "mpi-6223") {
        const publicClaims=vm.claims.filter(row=>row.evidenceClass==="official").map(row=>row.text);
        const checkPages=[];
        for(let offset=0; offset<publicClaims.length; offset+=12) {
          const part=checkPages.length+1;
          checkPages.push({section:standardSection("public-actual-notes-"+part,"公開揭露核對｜"+part,["claims"]),
            content:module("DISCLOSURE","資料核對重點",bullets(publicClaims.slice(offset,offset+12)),"wide")});
        }
        const derived=vm.dashboard.brokerDerived;
        pages[8]=derived ? {section:standardSection("mpi-derived-calculations","EPS 成長率與估值敏感度",[],false),
          content:module("FORECAST CAGR","券商預估 EPS ｜ "+derived.cagr.startYear+"F → "+derived.cagr.endYear+"F",
            table(["起點 EPS","終點 EPS","期間（年）","CAGR"],"<tr><td>"+num(derived.cagr.baseEps,2)+"</td><td>"+num(derived.cagr.endEps,2)+"</td><td>"+derived.cagr.years+"</td><td>"+num(derived.cagr.percent,2)+"%</td></tr>"),"wide")
          +module("VALUATION SENSITIVITY",derived.valuation.fiscalYear+"F EPS "+num(derived.valuation.eps,2)+" 元 × 假設本益比",
            table(["試算本益比","對應試算價格（元）"],derived.valuation.rows.map(v=>"<tr><td>"+num(v.multiple,0)+" 倍</td><td>"+num(v.impliedPrice,2)+"</td></tr>").join("")),"wide")
          +module("LIMITS","不是合理價或目標價",esc(derived.limitations),"note")}
        : {section:standardSection("mpi-valuation-policy","券商估值口徑",[],false),
          content:module("VALUATION BASIS","先對齊所用 EPS 的年度",bullets(["同一會計年度本益比，須與相同年度 EPS 對照。","跨期盈餘與剩餘收益法不可直接與單年本益比比較。","舊版目標價不代表現時估值；本報告不給自行目標價。"]),"wide")};
        pages[9]={section:standardSection("mpi-forecast-drivers","預估情境的觀察重點",[],false),
          content:module("ASSUMPTIONS","三項會改變預估的觀察",bullets(["高階探針卡放量須同時核對良率與毛利。","設備銷售應區分驗證、一次交機與量產重複下單。","擴產若只增加折舊且稼動率未起，勿將其視為已發生的 EPS 成長。"]),"wide")};
        pages.splice(6,1,...checkPages);
        pages[0].content=pages[0].content.replace(outlineGrid(forecastYearA,forecastYearB),outlineGrid(forecastYearA,forecastYearB,pages.map(row=>row.section.title)));
      }
    }else pages[7]={section:standardSection("public-evidence-scope","公開證據與研究範圍",["sources"],false),
      content:module("EVIDENCE SCOPE","本公開版不提供預估",`<p class="narrative">${esc(vm.dashboard.estimateNote)}</p><p class="narrative">${esc(vm.dashboard.currentView)}</p>`,"wide")};
  }
  if (["emc-2383","liteon-2301","lk-6139"].includes(vm.company.slug) && vm.earningsQuality?.periods?.length &&
      vm.earningsQuality.periods.every(r=>r.currency==="TWD" && r.scale==="million" &&
        Number.isFinite(r.pretaxIncome) && Number.isFinite(r.incomeTax))) {
    const rows = vm.earningsQuality.periods;
    pages.splice(pages.length-1,0,{
      section:standardSection("consolidated-income-tax","合併所得稅與稅後勾稽",["earningsQuality"],false),
      content:module("STATUTORY TAX BRIDGE","同期合併損益表（新台幣百萬元）",
        table(["期間","稅前淨利","合併所得稅費用","合併淨利"],makeRows(rows,[
          r=>esc(r.period),r=>num(r.pretaxIncome,3),r=>num(r.incomeTax,3),r=>num(r.pretaxIncome-r.incomeTax,3)
        ]),"consolidated-tax-bridge")+
        '<p class="narrative">每列均以同欄的稅前、所得稅費用與本期淨利三項勾稽。這是合併總額，非歸母淨利或逐項業外稅額，不據此推算正常化 EPS。</p>',"wide"),
    });
  }
  if (vm.company.slug === "lk-6139" && vm.dashboard.historicalBrokerEpsReference) {
    pages[1].content=financialMetrics+financialChangeMetrics(vm)+
      module("ACTUALS","季度／年度財務對照",actualTable(vm),"wide")+
      module("BRIDGE","營收到 EPS 的實績橋接",actualBridge(vm),"wide");
    const order=vm.claims.find(c=>c.id==="orders-2026h1");
    const qualification=vm.claims.find(c=>c.id==="qualified-review-q3");
    const components=vm.claims.find(c=>c.id==="l2-verified-pre-tax");
    const tracking=vm.claims.find(c=>c.id==="engineering-risk-tracking");
    if(!order||!qualification||!components||!tracking)throw new Error("LK_REQUIRED_CLAIMS_MISSING");
    pages[3]={section:standardSection("lk-business-orders","工程業務與訂單結構",["claims"],false),
      content:module("ORDERS","2026/6/30 訂單與地域結構",bullets([order.text,tracking.text]),"wide")};
    const notes=vm.claims.filter(c=>["bridge-2026q3","bridge-2026ytdq3","eps-2026q3","official-monthly-2026-11","qualified-review-q3"].includes(c.id));
    pages[6].content=module("DISCLOSURE","資料核對重點",bullets(notes.map(c=>c.text)),"wide");
    pages[10]={section:standardSection("lk-nonoperating-quality","業外收入警報與獲利品質",["earningsQuality"],false),
      content:module("EARNINGS QUALITY","已核實業外項目",bullets([components.text,vm.earningsQuality.l2.summary]),"wide")};
    pages[11]={section:standardSection("lk-evidence-completeness","財報核實完整度",["signalSnapshots"],false),
      content:module("VERIFICATION STATUS","財報核實完整度：黃燈",bullets([vm.earningsQuality.coverageNote,qualification.text,vm.earningsQuality.l2.summary]),"wide")};
    pages[12]={section:standardSection("lk-monitoring","後續追蹤條件",["claims"],false),
      content:module("MONITORING","可核實的後續指標",bullets([tracking.text,"以公司公告追蹤月營收、季度營益率及 EPS；接單與未施工合約只能間接觀察交付。新一季券商更新後再比較歷史預估。"]),"wide")};
    pages[0].content=pages[0].content.replace(outlineGrid(forecastYearA,forecastYearB),outlineGrid(forecastYearA,forecastYearB,pages.map(row=>row.section.title)));
  }
  if (vm.company.slug === "liteon-2301") {
    pages[1].content=financialMetrics+financialChangeMetrics(vm)+
      module("ACTUALS","季度／年度財務對照",actualTable(vm),"wide")+
      module("BRIDGE","營收到 EPS 的實績橋接",actualBridge(vm),"wide");
    const i=pages.findIndex(p=>p.section.id==="standard-capacity");
    if(i<0) throw new Error("LITEON_CASHFLOW_PAGE_MISSING");
    const facts=vm.claims.filter(c=>["cashflow-9m-compare","cash-milestones"].includes(c.id));
    if(facts.length!==2) throw new Error("LITEON_CASHFLOW_FACTS_MISSING");
    pages[i]={section:standardSection("liteon-cashflow","營業現金流與後續查核",["claims"],false),
      content:module("CASH FLOW","營收成長是否轉成現金",bullets(facts.map(c=>c.text)),"wide")};
    const notes=vm.claims.filter(c=>["bridge-2026q3","bridge-2026ytdq3","eps-2026q3",
      "official-monthly-2026-11","l2-2025q3-other-gains","cashflow-9m-compare"].includes(c.id));
    pages[6].content=module("DISCLOSURE","資料核對重點",bullets(notes.map(c=>c.text)),"wide");
    pages[0].content=pages[0].content.replace(outlineGrid(forecastYearA,forecastYearB),outlineGrid(forecastYearA,forecastYearB,pages.map(row=>row.section.title)));
  }
  if(vm.profile.omitEmptyCapacityPage && !vm.capacity.length){
    const capacityIndex=pages.findIndex(({section})=>section.id==="standard-capacity");
    if(capacityIndex>=0)pages.splice(capacityIndex,1);
    pages[0].content=pages[0].content.replace(outlineGrid(forecastYearA,forecastYearB),outlineGrid(forecastYearA,forecastYearB,pages.map(row=>row.section.title)));
  }
  if(vm.profile.splitHistoricalActuals){
    const rows=orderedActuals(vm);
    if(rows.length<12 || rows.length>20 || pages[1].section.id!=="standard-actuals") throw new Error("Invalid dense historical actuals profile");
    const recent={...vm,actuals:rows.slice(-7)},older={...vm,actuals:rows.slice(0,-7)};
    pages[1].content=financialMetrics+financialChangeMetrics(vm)+module("ACTUALS","近期季度／年度財務實績",`<div data-actuals-history="recent">${actualTable(recent)}</div>`,"wide")+
      module("BRIDGE","營收、EPS 與獲利橋接",actualBridge(vm),"wide");
    const annualQuarterTable=table(["年度","Q1","Q2","Q3","Q4"],quarterlyEpsGrid(rows).map(({year,values})=>`<tr><td>${year}</td>${values.map(v=>`<td>${esc(v)}</td>`).join("")}</tr>`).join(""),"historical-quarterly-eps");
    pages.splice(2,0,{section:standardSection("standard-actuals-history","已實現財務表現｜歷史明細",["actuals"],false),
      content:module("HISTORICAL ACTUALS","歷史季度／年度財務實績",`<div data-actuals-history="older">${actualTable(older)}</div>`,"wide")+
      module("QUARTERLY EPS",`單季法定基本 EPS（${vm.company.currency}/股）`,annualQuarterTable+
        "<small>未核實為尚無獨立單季法定基本 EPS；推導估值不列作法定實績。</small>","wide")});
    pages[0].content=pages[0].content.replace(outlineGrid(forecastYearA,forecastYearB),outlineGrid(forecastYearA,forecastYearB,pages.map(row=>row.section.title)));
  }
  return pages;
}



function deltaEpsPeMatrix(valuation) {
  // Keep this display scenario distinct from reported actuals and broker estimates.
  const {eps, fiscalYear, sampleCount, referenceMonth, referenceSampleCount, rows=multiplesMissing()}=valuation;
  function multiplesMissing() { throw new Error("Delta historical valuation multiples are missing"); }
  if (!Number.isFinite(eps) || eps<=0 || rows.length!==3 ||
      rows.some(row=>!Number.isFinite(row.multiple) || row.multiple<=0 ||
        Math.round(eps*100*row.multiple)/100!==row.impliedPrice)) {
    throw new Error("Delta scenario matrix requires three validated historical multiples");
  }
  const pe=[...rows].sort((a,b)=>a.multiple-b.multiple).map(row=>row.multiple);
  const baseCents=Math.round(eps*100);
  const cases=[["保守",90,"−10%"],["基準",100,"0%"],["樂觀",110,"+10%"]];
  const money=x=>new Intl.NumberFormat("en-US",{minimumFractionDigits:2,maximumFractionDigits:2}).format(x);
  const th="padding:9px 4px;text-align:center;white-space:nowrap";
  const td="padding:10px 4px;text-align:center;white-space:nowrap;color:#12243a";
  const htmlRows=cases.map(([label,pct,note],i)=>{
    const epsCents=Math.round(baseCents*pct/100);
    const bg=i===1?"#e9f4fb":i===0?"#f6f3ed":"#eef6f0";
    return '<tr data-eps-pe-scenario="'+pct+'"><th scope="row" style="'+td+';background:'+bg+';font-weight:700">'+label
      +'<br><small style="font-weight:500">'+money(epsCents/100)+' 元 · '+note+'</small></th>'
      +pe.map((multiple,j)=>'<td style="'+td+';background:'+(i===1&&j===1?"#ffe59b":bg)+';font-weight:'+(i===1&&j===1?800:500)+'">'
           +money(Math.round(epsCents*multiple)/100)+'</td>').join("")+'</tr>';
  }).join("");
  const grid='<table aria-label="EPS × 本益比估值敏感度矩陣" style="width:100%;min-width:0;table-layout:fixed;font-variant-numeric:tabular-nums">'
    +'<thead><tr><th scope="col" style="'+th+';width:31%">EPS 情境</th>'
    +pe.map(multiple=>'<th scope="col" style="'+th+'">'+multiple+' 倍</th>').join("")+'</tr></thead>'
    +'<tbody>'+htmlRows+'</tbody></table>';
  return module("EPS × P/E",fiscalYear+'F 估值敏感度｜每股新台幣元', grid, "wide")
    +module("BASE CASE","基準怎麼算",'<p class="narrative">基準 EPS '+money(eps)+' 元，是 '+sampleCount
      +' 家內資券商的歷史預估中位數。橫軸沿用 '+esc(referenceMonth)+' 的 '+referenceSampleCount
      +' 份歷史倍數參考，不代表當前市場本益比。中間高亮格是基準 EPS × '+pe[1]+' 倍。</p>',"note")
    +module("ASSUMPTIONS","讀圖前先看假設",'<p class="narrative">保守／樂觀以基準 EPS 乘以 90%／110%，先將 EPS 取至小數兩位，再乘本益比取至小數兩位。±10% 是示範壓力測試，不是券商預估高低值或機率區間。各格只供敏感度比較，不是目標價。</p>',"note");
}

export function renderHistoricalBrokerEpsReference(reference,sensitivity){
  const rows=[...(reference?.rows??[])].sort((a,b)=>a.fiscalYear-b.fiscalYear);
  const {year,eps,multiples,note}=sensitivity??{};
  if(reference?.sampleCount!==1||reference?.basis!=="as-presented"||!rows.length||rows.length>8||
    rows.some(r=>!Number.isInteger(r.fiscalYear)||!Number.isFinite(r.eps)||r.eps<=0)||
    new Set(rows.map(r=>r.fiscalYear)).size!==rows.length||
    ![eps,multiples].every(a=>Array.isArray(a)&&a.length===3&&a.every((v,i)=>Number.isFinite(v)&&v>0&&(!i||a[i-1]<v)))||
    !rows.some(r=>r.fiscalYear===year&&r.eps===eps[1]))throw new Error("HISTORICAL_BROKER_EPS_REFERENCE_INVALID");
  const max=Math.ceil(Math.max(...rows.map(r=>r.eps))/10)*10, width=360, left=85, height=35+rows.length*45;
  const bars=rows.map((r,i)=>{
    const y=35+45*i, w=Math.round(r.eps/max*width*100)/100;
    return '<g data-eps-forecast-year="'+r.fiscalYear+'"><text x="12" y="'+(y+14)+'" font-weight="700">'+r.fiscalYear+'F</text>'
      +'<rect x="'+left+'" y="'+y+'" width="'+w+'" height="22" rx="4" fill="#2763b5"/>'
      +'<text x="'+(left+w+7)+'" y="'+(y+15)+'">'+num(r.eps,2)+'</text></g>';
  }).join("");
  const chart='<figure style="margin:0 0 10px"><svg role="img" aria-label="歷史單一券商 EPS 預估，不是中位數或市場共識" viewBox="0 0 540 '+height+'" style="display:block;width:100%;height:auto;font:13px Arial,sans-serif">'
    +'<text x="12" y="18" font-weight="700">歷史預估 '+esc(reference.asOf)+'｜EPS（元）｜單一樣本</text>'+bars+'</svg>'
    +'<figcaption>歷史單一券商參考值，非公司實績、非市場共識。</figcaption></figure>';
  const range=table(["假設情境","EPS（元）","基準"],eps.map((value,i)=>'<tr><td>'+["低","中","高"][i]+'</td><td>'+num(value,2)+'</td><td>'+['假設低情境','單一歷史預估','假設高情境'][i]+'</td></tr>').join(""),"historical-eps-range");
  const matrix=table(["EPS 情境",...multiples.map(m=>num(m,0)+" 倍")],eps.map((value,i)=>'<tr><td>'+["低","中","高"][i]+' '+num(value,2)+'</td>'+multiples.map(m=>'<td>'+num(value*m,2)+'</td>').join("")+'</tr>').join(""),"broker-eps-sensitivity")+'<p class="narrative">'+esc(note)+'</p>';
  return {chart,range,matrix};
}

function brokerEpsMedianChart(aggregate) {
  const domesticRows=aggregate.rows.filter(row=>row.group==="domestic" && Number.isFinite(row.median) && row.sampleCount>0)
    .sort((a,b)=>a.fiscalYear-b.fiscalYear);
  if (domesticRows.length!==2 || domesticRows[0].fiscalYear===domesticRows[1].fiscalYear) return "";
  const min=Math.min(0,...domesticRows.map(row=>row.median));
  const max=Math.max(0,...domesticRows.map(row=>row.median));
  const step=Math.max(5,Math.ceil((max-min)/20)*5);
  const lower=Math.floor(min/step)*step, upper=Math.max(lower+step,Math.ceil(max/step)*step);
  const axisLeft=84, axisRight=510;
  const x=value=>Math.round((axisLeft+(axisRight-axisLeft)*(value-lower)/(upper-lower))*100)/100;
  const ticks=Array.from({length:Math.round((upper-lower)/step)+1},(_,i)=>lower+i*step);
  const grid=ticks.map(t=>'<line x1="'+x(t)+'" x2="'+x(t)+'" y1="32" y2="139" stroke="'+(t===0?"#869bb0":"#d9e5ef")+'"/><text x="'+x(t)+'" y="156" text-anchor="middle" fill="#4a657f">'+t+'</text>').join("");
  const rows=domesticRows.map((row,i)=>{
    const y=54+58*i, end=x(row.median), start=x(0);
    return '<g data-eps-forecast-year="'+row.fiscalYear+'"><text x="14" y="'+(y+4)+'" fill="#12243a" font-weight="700">'+row.fiscalYear+'F</text>'
      +'<text x="14" y="'+(y+19)+'" fill="#4a657f" font-size="10">n = '+row.sampleCount+'</text>'
      +'<rect x="'+Math.min(end,start)+'" y="'+(y-11)+'" width="'+Math.abs(end-start)+'" height="22" rx="4" fill="'+(i===0?"#2763b5":"#136f73")+'"/>'
      +'<text x="'+(end+8)+'" y="'+(y+4)+'" fill="#12243a" font-weight="700">'+num(row.median,2)+'</text></g>';
  }).join("");
  return '<figure style="margin:0 0 12px;padding:10px 12px;border:1px solid #d7e0e9;background:#f6f9fd">'
    +'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="broker-eps-title broker-eps-desc" viewBox="0 0 575 170" style="display:block;width:100%;height:auto;font:12px Arial,sans-serif">'
    +'<title id="broker-eps-title">歷史內資券商 EPS 預估中位數（新台幣元）</title>'
    +'<desc id="broker-eps-desc">'+domesticRows.map(row=>row.fiscalYear+' 年預估 '+num(row.median,2)+' 元，樣本 '+row.sampleCount+' 家').join('；')+'。非公司公布實績。</desc>'
    +'<text x="14" y="21" fill="#12243a" font-weight="700">歷史內資券商預估中位數｜EPS（元）</text>'+grid+rows+'</svg>'
    +'<figcaption class="narrative" style="margin:2px 0 0">柱長代表各年度預估中位數，n 為該年度有效樣本數。圖中不含公司實績；未揭露樣本高低值。</figcaption></figure>';
}

function renderBrokerEpsSensitivity(aggregate, sensitivity, minimumSamples=3){
  if(!sensitivity)return "";
  const {year,eps,multiples,note}=sensitivity;
  if(!aggregate.rows.some(r=>r.fiscalYear===year&&r.median===eps[1]&&r.sampleCount>=minimumSamples)
    || ![eps,multiples].every(a=>a.length===3&&a.every((v,i)=>Number.isFinite(v)&&v>0&&(!i||a[i-1]<v))))
    throw new Error("BROKER_EPS_SENSITIVITY_INVALID");
  const body=eps.map((v,i)=>'<tr><td>'+['低','中','高'][i]+' '+num(v,2)+'</td>'+multiples.map(m=>'<td>'+num(v*m,2)+'</td>').join('')+'</tr>').join('');
  return '<h3>'+year+'F EPS × 本益比情境矩陣（新台幣）</h3>'+table([`${year}F EPS 情境（元）`,...multiples.map(m=>num(m,0)+' 倍')],body,'broker-eps-sensitivity')+'<p class="narrative">'+esc(note)+'</p>';
}

function anonymousBrokerEpsTable(aggregate){
  const group={domestic:"內資券商",foreign:"外資券商","investment-bank":"投行"};
  const rows=aggregate.rows.map(row=>`<tr><td>${row.fiscalYear}F</td><td>${esc(group[row.group])}</td><td>${row.sampleCount} 家</td><td>${row.median==null?"樣本不足":num(row.median,2)}</td></tr>`).join("");
  return table(["年度","預估來源類型","有效樣本數","EPS 中位數（元）"],rows,"anonymous-broker-eps")
    +`<p class="narrative">資料截至 ${esc(aggregate.asOf)}。每家機構同年度只計一筆；同份資料口徑不一致者排除。${aggregate.rows.some(row=>row.sampleCount===2)?"兩家樣本的中位數是兩數平均，":""}不代表市場共識或公司指引。</p>`;
}

function sourceIds(vm,s){return [...new Set(s.payloadRefs.flatMap(ref=>ref==="earningsQuality"&&vm.earningsQuality
  ? [...vm.earningsQuality.periods.flatMap(p=>[...p.sourceIds,...p.adjustments.flatMap(a=>a.sourceIds)]),...vm.earningsQuality.l2.sourceIds]
  : Array.isArray(vm[ref])?vm[ref].flatMap(r=>r.sourceIds??[]):[]))]}
function railSources(vm,s){return sourceIds(vm,s).slice(0,5).map(id=>vm.sourceMap[id]).filter(Boolean)}
function page(vm,s,n,total,content){return ResearchPaper({vm,section:s,number:n,total,content,sources:railSources(vm,s)})}

const css=`:root{--ink:#12243a;--blue:#276ef1;--teal:#00a6a6;--green:#16856b;--amber:#d89316;--red:#cb4555;--line:#d7e0e9;--paper:#fbfcfe;--muted:#65778a}*{box-sizing:border-box}html,body{margin:0;height:100%;font-family:"Noto Sans TC","Microsoft JhengHei",Arial,sans-serif;background:#e9eef4;color:var(--ink)}body{overflow:hidden}.reader{height:100%;display:grid;grid-template-rows:54px minmax(0,1fr) 64px}.top{background:var(--ink);color:#fff;display:flex;align-items:center;justify-content:space-between;padding:0 18px}.brand{font-size:13px;font-weight:700;letter-spacing:.02em}.brand:before{content:"";display:inline-block;width:28px;height:3px;background:#35d0ba;margin:0 12px 3px 0}.zoom{display:flex;gap:6px;align-items:center}.top button,.nav>button{border:1px solid #cdd7e3;background:#fff;color:#31455d;border-radius:4px;height:34px;min-width:38px;padding:0 9px;font-weight:800}.top button.active{background:var(--blue);color:#fff;border-color:var(--blue)}.stage{overflow:auto;display:flex;justify-content:center;padding:14px}.wrap{width:794px;height:1123px;position:relative;flex:none}.page{width:794px;height:1123px;background:var(--paper);position:absolute;inset:0;overflow:hidden;transform-origin:top left;display:none;box-shadow:0 12px 34px #12243a29}.page.active{display:block}.page-inner{width:100%;height:100%;padding:34px 38px 28px;position:relative;overflow:hidden;background:linear-gradient(90deg,var(--paper) 0 76%,#f1f5f9 76%)}header{height:76px;border-top:5px solid var(--ink);border-bottom:1px solid #cad5e1;display:flex;justify-content:space-between;align-items:center}header>div{display:flex;align-items:center;gap:13px}header span{font:800 22px Arial;color:var(--blue)}h1{margin:0;font-size:22px;letter-spacing:-.02em}header p{font-size:10px;color:var(--muted);text-align:right;line-height:1.5}.layout{display:grid;grid-template-columns:minmax(0,3.15fr) minmax(145px,1fr);gap:20px;height:930px;padding-top:18px}.layout.no-rail{grid-template-columns:1fr}.layout main{min-width:0;overflow:hidden}h2{font-size:22px;line-height:1.48;margin:4px 0 10px;letter-spacing:-.02em}h3{font-size:12px;letter-spacing:.05em;margin:16px 0 8px}em{font:800 8px Arial;letter-spacing:.16em;color:var(--blue);font-style:normal}.thesis{border-left:5px solid var(--teal);padding:13px 16px;background:#eef9f8}.thesis p,.verdict p,.narrative{font-size:10px;line-height:1.7;color:#50657a}.chain{display:flex;gap:7px;margin:14px 0}.chain>div{flex:1;border-top:2px solid var(--blue);padding-top:7px}.chain b{display:block;color:var(--blue);font:800 9px Arial}.chain span{font-size:9px;line-height:1.4}.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px;margin:8px 0 12px}.metric{border:1px solid #d6e0ea;background:#fff;padding:9px;min-height:72px}.metric.green{border-top:4px solid var(--green)}.metric.yellow{border-top:4px solid var(--amber)}.metric.red{border-top:4px solid var(--red)}.metric small,.metric span{display:block;font-size:8px;line-height:1.35;color:var(--muted)}.metric strong{display:block;font:800 17px/1.45 Arial;color:var(--ink)}.module{margin:11px 0;padding:11px 12px;background:#fff;border:1px solid var(--line)}.module.note{background:#f3f7fb;border-left:4px solid var(--teal)}.module-head{display:flex;align-items:baseline;gap:10px;border-bottom:1px solid #e2e8ef;padding-bottom:6px;margin-bottom:8px}.module-head h3{margin:0;font-size:11px}.module-grid{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,.8fr);gap:14px}.outline-grid{display:grid;grid-template-columns:1fr 1fr;column-gap:18px}.outline-item{display:grid;grid-template-columns:22px 1fr;gap:5px;align-items:center;padding:5px 0;border-bottom:1px solid #e2e8ef}.outline-item b{font:800 9px Arial;color:var(--blue)}.outline-item span{font-size:8px;line-height:1.35}.analysis-list{padding:0;margin:0;list-style:none}.analysis-list li{font-size:9px;line-height:1.55;padding:5px 0 5px 12px;border-bottom:1px solid #e2e8ef;position:relative}.analysis-list li:before{content:"";position:absolute;left:0;top:10px;width:5px;height:5px;background:var(--teal)}table{width:100%;border-collapse:collapse;font-size:8.4px;background:#fff}th,td{padding:6px 5px;border-bottom:1px solid #dfe6ee;text-align:right;vertical-align:top;line-height:1.35}th{background:var(--ink);color:#fff;font-weight:700}th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}.bars{display:grid;gap:5px}.bars>div{display:grid;grid-template-columns:48px 1fr 66px;gap:6px;align-items:center;font-size:8px}.bars i{height:11px;background:#e2e9f0}.bars i b{display:block;height:100%;background:linear-gradient(90deg,var(--blue),var(--teal))}.bars strong{text-align:right}.mix-bars{display:grid;gap:5px}.mix-bars>div{display:grid;grid-template-columns:145px 1fr 38px;align-items:center;gap:7px;font-size:8px}.mix-bars i{height:9px;background:#e4eaf0}.mix-bars i b{display:block;height:100%;background:var(--teal)}.mix-bars strong{text-align:right}.segment-cards{display:grid;grid-template-columns:repeat(3,1fr);gap:7px}.segment-cards article{padding:10px;border-top:3px solid var(--teal);background:#f3f7fb}.segment-cards b,.segment-cards span{display:block}.segment-cards b{font-size:10px;margin:5px 0}.segment-cards span{font-size:8px;color:var(--muted)}.layout aside{border-left:1px solid #c9d4df;padding-left:14px;overflow:hidden}.layout aside ol{list-style:none;padding:0;margin:10px 0}.layout aside li{font-size:8px;line-height:1.4;margin-bottom:12px}.layout aside li>b{display:table;background:#dfe8f2;padding:2px 4px;margin-bottom:3px}.layout aside small{display:block;color:var(--muted)}.layout aside p{font-size:8px;line-height:1.55;color:var(--muted)}.signals{display:grid;gap:5px}.signals article{display:grid;grid-template-columns:1fr 45px 1.25fr;gap:7px;padding:7px 8px;border-left:4px solid var(--muted);background:#f8fafc;font-size:8.5px}.signals article.green{border-color:var(--green)}.signals article.yellow{border-color:var(--amber)}.signals article.red{border-color:var(--red)}.signals article strong{color:var(--blue)}.signals article small{grid-column:1/-1;color:var(--muted)}.rule-grid{display:grid;grid-template-columns:1fr 1fr;gap:7px}.rule-grid article{padding:8px;border:1px solid var(--line);background:#fbfcfe}.rule-grid article>div{display:flex;justify-content:space-between;font-size:9px;margin-bottom:5px}.rule-grid article small{color:var(--muted)}.rule-grid p{display:grid;grid-template-columns:34px 1fr;gap:5px;font-size:7.5px;line-height:1.35;margin:3px 0}.rule-grid p span{font-weight:800}.rule-grid .green span{color:var(--green)}.rule-grid .yellow span{color:var(--amber)}.rule-grid .red span{color:var(--red)}.twocol{display:grid;grid-template-columns:1fr 1fr;gap:10px}.split{padding:10px;background:#fff;border-top:4px solid var(--green)}.split.bad{border-color:var(--red)}.split h3{margin-top:0}.split article{border-top:1px solid #dfe6ee;padding:8px 0}.split p{font-size:8.5px;line-height:1.45;margin:4px 0}.split small{font-size:7.5px;color:var(--muted)}.verification-chain{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;margin-top:12px}.verification-chain div{display:flex;gap:7px;align-items:flex-start;padding:8px;background:#eef4fb;border-top:2px solid var(--blue)}.verification-chain b{font:800 9px Arial;color:var(--blue)}.verification-chain span{font-size:8px;line-height:1.35}.checklist{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin:12px 0}.checklist article{display:flex;gap:10px;padding:10px;background:#f3f7fb;border-left:3px solid var(--teal)}.checklist b{font:800 10px Arial;color:var(--blue)}.checklist span{font-size:9px}.sources{display:grid;grid-template-columns:1fr 1fr;column-gap:18px}.sources article{display:grid;grid-template-columns:26px 1fr;gap:7px;border-bottom:1px solid #dbe4ed;padding:8px 0}.sources article>b{font:800 12px Arial;color:var(--blue)}.sources strong{font-size:9px}.sources p{font-size:8px;color:var(--muted);margin:3px 0}.evidence-legend{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-bottom:14px}.evidence-legend span{padding:10px;background:#f3f7fb;font-size:8px;line-height:1.4}.evidence-legend b{display:block;margin-bottom:4px;color:var(--blue)}.source-boundary{margin-top:14px;padding:12px;border-left:4px solid var(--amber);background:#fff8e9}.source-boundary p{font-size:9px;line-height:1.5;margin:4px 0}.verdict{padding:20px;border-top:6px solid var(--blue);background:#fff}.verdict h2{font-size:24px}.fineprint{font-size:8px;line-height:1.5;color:var(--muted);margin:8px 0}footer{position:absolute;left:38px;right:38px;bottom:14px;border-top:1px solid #cad5e1;padding-top:6px;display:flex;justify-content:space-between;font-size:8px;color:var(--muted)}.nav{min-width:0;background:#f8fafc;border-top:1px solid #d9e2ed;display:grid;grid-template-columns:40px minmax(0,560px) 40px;gap:12px;align-items:center;justify-content:center;padding:7px 12px}.nav-progress{min-width:0}.nav-meta{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:6px}.chapter{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:9px;font-weight:700;color:#52657a}.count{flex:none;font:800 10px Arial;color:var(--ink)}.dots{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:4px;min-width:0}.dot{display:block;width:100%;min-width:0;height:7px;padding:0;border:0;border-radius:999px;background:#d2dce7;color:transparent;font-size:0;cursor:pointer}.dot.active{background:var(--blue)}.dot:focus-visible,.top button:focus-visible,.nav>button:focus-visible{outline:3px solid #35d0ba;outline-offset:2px}@media(max-width:700px){.top{padding:0 8px}.brand{max-width:220px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:10px}.stage{padding:8px}.zoom button{min-width:31px;padding:0 6px;font-size:10px}.zoom button:not(.active){display:none}.nav{grid-template-columns:34px minmax(0,1fr) 34px;gap:8px;padding-inline:8px}.nav>button{min-width:34px;padding:0}.chapter{font-size:8px}}@media print{body{overflow:visible;background:#fff}.reader{display:block}.top,.nav{display:none}.stage{display:block;padding:0;overflow:visible}.wrap{width:auto;height:auto}.page{display:block!important;position:relative;box-shadow:none;width:210mm;height:297mm;page-break-after:always;transform:none!important}}`;

const responsiveCss=`.page-inner.no-rail-page{background:var(--paper)}.layout.no-rail main{height:100%}.conclusion-page,.source-page{height:100%;display:grid;grid-template-rows:auto minmax(0,1fr) auto;gap:16px}.decision-summary{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(220px,.75fr);gap:20px;padding:20px;background:#fff;border-top:6px solid var(--blue)}.decision-summary h2{margin:0 0 8px;font-size:24px}.decision-summary p{margin:0;font-size:10px;line-height:1.7;color:#50657a}.status-strip{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;align-self:stretch}.status-strip article{display:flex;flex-direction:column;justify-content:center;padding:10px;background:#f4f7fb;border-top:4px solid var(--muted)}.status-strip article.green{border-color:var(--green)}.status-strip article.yellow{border-color:var(--amber)}.status-strip article.red{border-color:var(--red)}.status-strip strong{font:800 24px/1 Arial}.status-strip span{margin-top:7px;font-size:8px;color:var(--muted)}.closing-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px;min-height:0}.closing-panel,.source-directory,.evidence-method{min-width:0;padding:14px;background:#fff;border:1px solid var(--line)}.closing-panel{display:flex;flex-direction:column}.closing-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;padding-bottom:8px;border-bottom:1px solid #dfe6ee}.closing-head h3{margin:0;font-size:12px;letter-spacing:.03em}.closing-head span{font-size:8px;color:var(--muted);white-space:nowrap}.claim-list,.update-list{display:grid;gap:0;padding:0;margin:6px 0 0;list-style:none}.claim-list{grid-template-rows:repeat(4,minmax(0,1fr));height:100%}.claim-list li,.update-list li{display:grid;grid-template-columns:28px 1fr;gap:9px;padding:9px 0;border-bottom:1px solid #e1e8ef}.claim-list li:last-child,.update-list li:last-child{border-bottom:0}.claim-list li>b,.update-list li>b{font:800 11px Arial;color:var(--blue)}.claim-list strong{display:block;font-size:8px;color:var(--teal)}.claim-list p{font-size:9px;line-height:1.5;margin:3px 0}.claim-list small{font-size:7.5px;color:var(--muted)}.update-list{grid-template-rows:repeat(7,minmax(0,1fr));height:100%}.update-list li{align-items:center}.update-list span{font-size:9px;line-height:1.4}.decision-boundary{padding:13px 15px;background:#eef5fb;border-top:2px solid var(--ink);display:grid;grid-template-columns:112px 1fr;gap:4px 14px}.decision-boundary b{grid-row:1/3;font-size:10px}.decision-boundary p,.decision-boundary small{margin:0;font-size:8.5px;line-height:1.5}.decision-boundary small{color:var(--muted)}.research-meta{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}.research-meta article{padding:12px;background:#eef4fb;border-top:3px solid var(--blue)}.research-meta span,.research-meta strong{display:block}.research-meta span{font-size:8px;color:var(--muted)}.research-meta strong{margin-top:5px;font:800 15px Arial}.source-layout{display:grid;grid-template-columns:minmax(0,1.75fr) minmax(210px,.75fr);gap:12px;min-height:0}.source-directory,.evidence-method{display:flex;flex-direction:column}.source-records{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:minmax(0,1fr);column-gap:14px;flex:1}.source-record{display:grid;grid-template-columns:27px 1fr;gap:8px;padding:10px 0;border-bottom:1px solid #dfe6ee;min-width:0}.source-record>b{font:800 12px Arial;color:var(--blue)}.source-record strong{display:block;font-size:8.5px;line-height:1.35}.source-record p{font-size:7.7px;line-height:1.4;color:#50657a;margin:4px 0}.source-record small{display:block;font-size:7px;line-height:1.35;color:var(--muted)}.method-row{padding:11px 0;border-bottom:1px solid #dfe6ee}.method-row:last-child{border-bottom:0}.method-row>div{display:flex;justify-content:space-between;gap:8px}.method-row b{font-size:9px;color:var(--blue)}.method-row span{font-size:7.5px;color:var(--muted)}.method-row p{font-size:8px;line-height:1.45;margin:5px 0 0}.source-page .source-boundary{margin:0;padding:13px 15px;background:#fff8e9;border:0;border-top:2px solid var(--amber)}.source-page .source-boundary b{font-size:10px}.source-page .source-boundary p{font-size:8.5px;line-height:1.5;margin:4px 0}.source-page .source-boundary small{display:block;font-size:7.5px;line-height:1.45;color:#7b6841}`;
// Code-owned layout profiles only. Never accept arbitrary CSS from report data.
const uisSourcePageCss = `@media(min-width:701px),print{.source-page{gap:5px}.source-page .source-layout{grid-template-columns:minmax(0,1fr);gap:5px}.source-page .source-records{grid-template-columns:repeat(2,minmax(0,1fr));gap:0 12px}.source-page .source-record{grid-template-columns:20px minmax(0,1fr);padding-block:2px;gap:4px;overflow-wrap:anywhere}.source-page .source-record>div{min-width:0;overflow-wrap:anywhere}.source-page .source-record p,.source-page .source-record small,.source-page .source-record strong{line-height:1.25}.source-page .source-boundary p,.source-page .source-boundary small{line-height:1.28}.source-page .evidence-method{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0 8px}.source-page .evidence-method .closing-head{grid-column:1/-1}.source-page .method-row{padding-block:2px}.source-page .source-boundary{padding:7px 10px}.source-page .evidence-next{padding:7px 10px;margin-top:0}}`;
const allowedLayoutRepairs = new Set(["compact-cover", "compact-sources", "compact-cover-sources", "compact-cover-checklist"]);
const layoutRepairCss = `@media (min-width:701px), print {
  body[data-layout-repair="compact-cover-checklist"] .emc-eps-preview{margin-top:12px;font-size:12px;line-height:1.7}
  body[data-layout-repair="compact-cover-checklist"] .page[data-page="7"] .analysis-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-flow:row;gap:4px 16px;margin-block:4px}
  body[data-layout-repair="compact-cover-checklist"] .page[data-page="7"] .analysis-list li{margin:0;padding-block:0;break-inside:avoid}
  body[data-layout-repair*="cover"] .page[data-page="1"] .company-identity{padding-bottom:5px}
  body[data-layout-repair*="cover"] .page[data-page="1"] .thesis-chain{margin-block:8px;padding-block:6px}
  body[data-layout-repair*="cover"] .page[data-page="1"] .module{margin-block:6px}
  body[data-layout-repair*="cover"] .page[data-page="1"] .outline-item{padding-block:2px}
  body[data-layout-repair*="sources"] .source-page{gap:8px}
  body[data-layout-repair*="sources"] .source-page .source-layout{grid-template-columns:minmax(0,1fr);gap:5px}
  body[data-layout-repair*="sources"] .source-page .source-records{grid-template-columns:repeat(3,minmax(0,1fr));gap:0 10px}
  body[data-layout-repair*="sources"] .source-records:has(.source-record:nth-child(20)){grid-template-columns:repeat(4,minmax(0,1fr))}
  body[data-layout-repair*="sources"] .source-records:has(.source-record:nth-child(24)){grid-template-columns:repeat(5,minmax(0,1fr));column-gap:8px}
  body[data-layout-repair*="sources"] .source-records:has(.source-record:nth-child(24)) .source-record{padding-block:2px}
  body[data-layout-repair*="sources"] .source-page .source-record{grid-template-columns:17px minmax(0,1fr);gap:4px;padding-block:4px;overflow-wrap:anywhere}
  body[data-layout-repair*="sources"] .source-page .evidence-method{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0 8px}
  body[data-layout-repair*="sources"] .source-page .evidence-method .closing-head{grid-column:1/-1}
  body[data-layout-repair*="sources"] .source-page .method-row{padding-block:3px}
  body[data-layout-repair*="sources"] .source-page .evidence-next{margin-top:0;padding:9px 12px}
}`;

function shell(vm,items){const repair=vm.profile.layout==="research-standard-v2"&&allowedLayoutRepairs.has(vm.profile.layoutRepair)?vm.profile.layoutRepair:"";const total=items.length,final={...vm,profile:{...vm.profile,expectedPages:total,renderedPages:total}},pages=items.map((x,i)=>page(final,x.section,i+1,total,x.content)),dots=items.map((item,i)=>`<button class="dot${i?"":" active"}" data-page="${i}" aria-label="第 ${i+1} 頁：${esc(item.section.title)}" title="${esc(item.section.title)}"></button>`).join(""),title=`${vm.company.name} ${vm.company.ticker}｜${vm.company.slug==="micron-mu"&&vm.report.status==="draft"?"官方資料草稿":"Full Research"}`;return `<!doctype html><html lang="zh-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=5,user-scalable=yes"><title>${esc(title)}</title><style>${fullResearchCss}${repair?layoutRepairCss:""}${vm.company.slug==="uis-2404"?uisSourcePageCss:""}</style></head><body${repair?` data-layout-repair="${repair}"`:""} data-research-profile="${esc(vm.profileName)}"><div class="reader"><div class="top"><div class="top-primary"><a class="back-to-library" href="/research" aria-label="回到研究報告列表"><b aria-hidden="true">←</b><span>報告列表</span></a><div class="brand">${esc(title)}</div></div>${zoomControlsMarkup}</div>${ChapterNavigation(items)}<main class="stage" id="stage"><div class="wrap" id="wrap">${pages.join("\n")}</div></main><nav class="nav" aria-label="報告頁面導覽"><button id="prev" aria-label="上一頁">← <span>Previous</span></button><div class="nav-progress"><div class="nav-meta"><span class="chapter" id="chapter">${esc(items[0]?.section.title??"")}</span><span class="count" id="count">1 / ${total}</span></div><div class="dots">${dots}</div></div><button id="next" aria-label="下一頁"><span>Next</span> →</button></nav></div><pre hidden id="research-qc-result"></pre><script id="research-report-payload" type="application/json">${json(final)}</script><script>${runtime}</script></body></html>`}

const runtime=`(()=>{const pages=[...document.querySelectorAll('.page')],stage=document.getElementById('stage'),wrap=document.getElementById('wrap'),count=document.getElementById('count'),chapter=document.getElementById('chapter'),dots=[...document.querySelectorAll('.dot')],rail=[...document.querySelectorAll('.chapter-rail button')],range=document.getElementById('zoom-range'),value=document.getElementById('zoom-value'),fit=document.querySelector('[data-z=fit]');let active=0,zoom='fit';
const mobile=()=>matchMedia('(max-width:700px)').matches;
const fitScale=()=>Math.max(0.1,Math.min((stage.clientWidth-28)/794,(stage.clientHeight-28)/1123));
const syncZoomControl=n=>{if(range){const percent=Math.round(Math.max(50,Math.min(150,n*100))),label=zoom==='fit'?'FIT':percent+'%';range.value=String(percent);range.setAttribute('value',String(percent));range.setAttribute('aria-valuenow',String(percent));range.setAttribute('aria-valuetext',label)}if(value)value.textContent=zoom==='fit'?'FIT':Math.round(n*100)+'%'};
const scale=()=>{if(mobile()){wrap.style.width='100%';wrap.style.height='auto';pages.forEach(p=>p.style.transform='none');syncZoomControl(1);return}const n=zoom==='fit'?fitScale():Number(zoom);wrap.style.width=794*n+'px';wrap.style.height=1123*n+'px';pages.forEach(p=>p.style.transform='scale('+n+')');syncZoomControl(n);if(zoom==='fit'){stage.scrollLeft=0;stage.scrollTop=0}};
const show=i=>{active=Math.max(0,Math.min(pages.length-1,i));pages.forEach((p,n)=>p.classList.toggle('active',n===active));dots.forEach((d,n)=>d.classList.toggle('active',n===active));rail.forEach((d,n)=>d.classList.toggle('active',n===active));count.textContent=(active+1)+' / '+pages.length;chapter.textContent=pages[active]?.dataset.title||'';stage.scrollTop=0;stage.scrollLeft=0;scrollTo({top:0,behavior:'auto'})};
const collectQc=()=>{const overflows=[],overlaps=[],clippings=[],before=active;pages.forEach((p,i)=>{show(i);const inner=p.querySelector('.page-inner'),box=inner.getBoundingClientRect(),blocks=[...inner.children].filter(x=>!['SCRIPT','STYLE'].includes(x.tagName));for(const area of [inner,p.querySelector('.layout main'),p.querySelector('.layout aside')].filter(Boolean))if(area.scrollHeight>area.clientHeight+1)overflows.push({page:i+1,pixels:area.scrollHeight-area.clientHeight,element:area.tagName});const rects=blocks.map(x=>({name:x.tagName,rect:x.getBoundingClientRect()}));for(const item of rects)if(item.rect.left<box.left-1||item.rect.right>box.right+1||item.rect.top<box.top-1||item.rect.bottom>box.bottom+1)clippings.push({page:i+1,element:item.name});for(let a=0;a<rects.length;a++)for(let b=a+1;b<rects.length;b++){const x=Math.min(rects[a].rect.right,rects[b].rect.right)-Math.max(rects[a].rect.left,rects[b].rect.left),y=Math.min(rects[a].rect.bottom,rects[b].rect.bottom)-Math.max(rects[a].rect.top,rects[b].rect.top);if(x>1&&y>1)overlaps.push({page:i+1,a:rects[a].name,b:rects[b].name})}});show(before);const result={version:'p1.6-layout-qc',pages:pages.length,dots:dots.length,profile:document.body.dataset.researchProfile,fallbacks:document.querySelectorAll('.layout-fallback').length,overflows,overlaps,clippings,horizontalOverflow:Math.max(0,document.documentElement.scrollWidth-innerWidth),viewport:{width:innerWidth,height:innerHeight}};document.getElementById('research-qc-result').textContent=JSON.stringify(result);return result};
document.addEventListener('click',e=>{const z=e.target.closest('[data-z]');if(z){zoom=z.dataset.z;fit?.classList.toggle('active',zoom==='fit');fit?.setAttribute('aria-pressed',String(zoom==='fit'));scale()}const d=e.target.closest('[data-page]');if(d)show(Number(d.dataset.page))});if(range)range.addEventListener('input',()=>{zoom=String(Number(range.value)/100);fit?.classList.remove('active');fit?.setAttribute('aria-pressed','false');scale()});document.getElementById('prev').onclick=()=>show(active-1);document.getElementById('next').onclick=()=>show(active+1);addEventListener('resize',scale);addEventListener('keydown',e=>{if(e.altKey||e.ctrlKey||e.metaKey||e.target?.closest?.('input,textarea,select,[contenteditable]'))return;if(['ArrowRight','PageDown'].includes(e.key)){e.preventDefault();show(active+1)}if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();show(active-1)}if(e.key==='Home'){e.preventDefault();show(0)}});show(0);scale();window.__researchLayout={version:'p1.11-institutional-research',totalPages:pages.length,activePage:()=>active+1,showPage:n=>show(n-1),collectQc}})();`;

const special={ranking:{id:"generated-ranking",type:"signals",title:"Research Signal Ranking",sortOrder:1,payloadRefs:["signalSnapshots"],showSources:true},"panel-summary":{id:"generated-summary",type:"summary",title:"Panel Summary",sortOrder:2,payloadRefs:["thesis","forecasts"],showSources:true}};
// Research-standard shell and QC remain unchanged. Only explicitly unreviewed MU private draft can use this reader preview.
function micronPreviewBody(text){
 let out='', buffer=[];
 function flush(){if(!buffer.length)return;const cols=buffer[0].split('|').slice(1,-1).map(x=>x.trim()), rows=buffer.slice(2).map(l=>l.split('|').slice(1,-1).map(x=>x.trim()));out+=table(cols,rows.map(r=>'<tr>'+r.map(c=>'<td>'+esc(c)+'</td>').join('')+'</tr>').join(''),'');buffer=[];}
 for(const l of text.split('\n')){if(l.startsWith('|')){buffer.push(l);continue;}flush();if(l.trim())out+='<p style="margin:7px 0">'+esc(l)+'</p>';}flush();return out;
}
function micronActualChart(vm,field,label){
 const rows=vm.actuals.filter(x=>x.quarter).sort((a,b)=>a.fiscalYear-b.fiscalYear||a.quarter-b.quarter),v=rows.map(x=>x[field]),lo=Math.min(0,...v),hi=Math.max(1,...v),x=i=>42+i*46,y=a=>12+110*(hi-a)/(hi-lo);
 const points=v.map((a,i)=>x(i)+','+y(a)).join(' ');
 return ResearchChart('<svg viewBox="0 0 820 154" style="width:100%;height:auto;max-height:74px" role="img" aria-label="'+esc(label)+'"><line x1="30" y1="'+y(0)+'" x2="800" y2="'+y(0)+'" stroke="#888" stroke-width="1"/><polyline points="'+points+'" fill="none" stroke="#236e78" stroke-width="3"/>'+rows.map((r,i)=>'<circle cx="'+x(i)+'" cy="'+y(v[i])+'" r="3.5" fill="#236e78"><title>'+esc(r.period+': '+v[i])+'</title></circle>'+(i%4===0||i===rows.length-1?'<text x="'+x(i)+'" y="148" font-size="10" text-anchor="middle">'+esc(r.period)+'</text>':'')).join('')+'</svg>',label);
}
function micronPrivatePages(vm){
 const p=vm.dashboard.micronPrivatePreview;if(!['micron-mu','mu'].includes(vm.company.slug)||vm.report.status!=='draft'||vm.report.visibility!=='unlisted'||p.status!=='NOT_REVIEWED')throw new Error('MU private preview must remain unreviewed draft');
 return p.sections.map(s=>({section:vm.sections.find(x=>x.sortOrder===s.n),content:'<p class="fineprint">PRIVATE DRAFT · 尚未獨立審查與發布</p>'+micronPreviewBody(s.body)+(s.n===5?micronActualChart(vm,'revenue','Official fiscal-quarter revenue (USD million)'):s.n===6?micronActualChart(vm,'eps','US GAAP diluted EPS (USD)'):'')}));
}
// US fiscal variant of research-standard-v2. Content is generated from verified structured data,
// never by relabeling an unreviewed private preview. Existing shell/navigation/QC are reused.
function micronFormalPages(vm){
 const u=vm.dashboard.usFiscalResearch,b=u.brokerCoverage,f=u.issuerFacts;
 if(vm.dashboard.micronPrivatePreview||!["micron-mu","mu"].includes(vm.company.slug)||b.independentlyReviewed!==b.taskSources||b.validBrokerReports<5)throw new Error("US formal research source review incomplete");
 const quarters=vm.actuals.filter(r=>r.quarter).sort((a,b)=>a.fiscalYear-b.fiscalYear||a.quarter-b.quarter),annual=vm.actuals.filter(r=>!r.quarter).sort((a,b)=>a.fiscalYear-b.fiscalYear),q=quarters.at(-1),prior=quarters.at(-2),yearAgo=quarters.find(r=>r.fiscalYear===q.fiscalYear-1&&r.quarter===q.quarter);
 const para=x=>'<p style="margin:7px 0">'+esc(x)+'</p>',n=(x,d=0)=>num(x,d),t=(heads,rows)=>table(heads,rows.map(r=>'<tr>'+r.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join(''),''),flowRows=rr=>rr.map(r=>[r.period,n(r.revenue),n(r.grossProfit),n(r.operatingIncome),n(r.netIncome),n(r.eps,2)]);
 const histHeads=['財年期間','營收','毛利','營業利益','GAAP淨利','稀釋EPS USD'];
 const change=(a,b)=>((a/b-1)*100).toFixed(2)+'%';
 const cf=f.cashFlow,bal=f.balance,g=f.guidance,op=f.nonOperating,sca=f.sca;
 const ref=u.cohorts.find(c=>c.fiscalYear===q.fiscalYear&&c.periodScope==='FY'&&c.currency==='USD'&&c.accountingBasis==='issuer-non-GAAP'&&c.shareBasis==='diluted'&&c.strictComparable),center=ref?(ref.sampleCount===1?ref.singleEstimate:ref.median):null;
 const epsScenarios=center?[center*.9,center,center*1.1].map(x=>Math.round(x*100)/100):[];
 const matrix=center?t(['EPS USD','4×','5×','6×'],epsScenarios.map(x=>[n(x,2),...([4,5,6].map(m=>n(x*m,2)))])):para('目前券商年度估計的會計基礎未能核實，不能與法定GAAP EPS勾稽，也沒有已獨立查核的同口徑P/E基準。僅保留具日期的單一家券商EPS參考；不推算本益比估值矩陣、目標價或預估CAGR。');
 const pages=[
 ['研究摘要',metrics([metric('FY'+q.period+' 營收',n(q.revenue)+' USDm','官方GAAP'),metric('GAAP 稀釋EPS',n(q.eps,2),'官方 USD'),metric('非GAAP 稀釋EPS',n(f.nonGaapDilutedEps,2),'公司調整 USD')])+para('本期營收季增 '+change(q.revenue,prior.revenue)+'、年增 '+change(q.revenue,yearAgo.revenue)+'。財季、曆年及會計基礎分開；研究資料來源已独立逐件查核，正式上架仍依簽章與驗證閘門。')],
 ['公司定位與產業結構',para('Micron 的主要產品為 DRAM、NAND 及高頻寬記憶體；產品競爭涉及容量、價格、製程與先進封裝。公司披露1γ量產、1δ與G11預期於CY2027下半年爬坡（法說pp2、10），不當作已完成產能。')],
 ['產品結構與需求',t(['產品','FY27Q1營收約 USDm','占合併營收約'],[['DRAM',n(f.productMix.dramRevenueApprox),n(100*f.productMix.dramRevenueApprox/q.revenue,1)+'%'],['NAND',n(f.productMix.nandRevenueApprox),n(100*f.productMix.nandRevenueApprox/q.revenue,1)+'%']])+para('產品組合與價格、位元出貨及製程爬坡皆可能改變收入，不將任何單一因子外推為固定營收。公司法說p7。')],
 ['事業部門',t(['事業部門','營收 USDm','毛利率','營益率'],f.segments.map(x=>[x.name,n(x.revenue),x.grossMargin+'%',x.operatingMargin+'%']))+para('分部營收合計差4百萬美元保留原件數字；部門毛利率不當作GAAP合併毛利。官方發稿表3。')],
 ['完整歷史財季',micronActualChart(vm,'revenue','Official fiscal-quarter revenue (USD million)')+t(histHeads,flowRows(quarters))+para('官方財年季度，USD million；公司未披露逐月營收，不以季度除三或造值。')],
 ['年度與稀釋EPS',t(histHeads,flowRows(annual))+micronActualChart(vm,'eps','US GAAP diluted EPS (USD)')+para('GAAP稀釋 EPS 21 個期間原件回讀；FY2023–25 Q4基本EPS尚無原件，故不展示。年度與單季EPS不相加。')],
 ['現金流與資產負債',t(['項目','USDm'],[['營業現金流',n(cf.cashFromOperations)],['淨Capex',n(cf.netCapex)],['調整後FCF',n(cf.adjustedFreeCashFlow)],['現金',n(bal.cash)],['總資產',n(bal.assets)],['總負債',n(bal.liabilities)],['總權益',n(bal.equity)]])+para('客戶現金存款約 '+n(cf.customerDepositsFinancingApprox)+' 百萬美元列融資活動，不列FCF。資產負債表：發稿表7；現金流及調整後FCF：表8、10；客戶融資存款：法說p8；現金與債務摘要：法說p9。')],
 ['券商預估口徑',t(['年度','財／曆年','會計基礎','股數基礎','樣本','中位／單筆 USD'],u.cohorts.map(c=>[String(c.fiscalYear),c.periodScope,c.accountingBasis==='unclear'?'未明確揭露':c.accountingBasis,c.shareBasis==='unclear'?'未明確揭露':c.shareBasis,String(c.sampleCount),c.singleEstimate!==null?n(c.singleEstimate,2):c.median!==null?n(c.median,2):c.descriptiveMedian!==null?n(c.descriptiveMedian,2)+'（描述）':'—']))+para('任務 '+b.taskSources+' 份文件全部獨立查核，合格券商研究 '+b.validBrokerReports+' 份，直接研究 '+b.directReports+' 份；樣本1只是單一券商參考，不代表市場共識。')+para('估計來源日期：'+[...new Set(u.cohorts.map(c=>c.sampleDateFrom===c.sampleDateTo?c.sampleDateFrom:c.sampleDateFrom+' 至 '+c.sampleDateTo))].join('、')+'；會計基礎未能核實者不與GAAP或Non-GAAP混算。')],
 ['獲利情境與公司展望',t(['公司FY27Q2指引','低','高'],[['營收 USDm',n(g.revenueLow),n(g.revenueHigh)],['GAAP 稀釋EPS',n(g.gaapDilutedEpsLow,2),n(g.gaapDilutedEpsHigh,2)],['非GAAP 稀釋EPS',n(g.nonGaapDilutedEpsLow,2),n(g.nonGaapDilutedEpsHigh,2)]])+ (center?metrics(epsScenarios.map((x,i)=>metric(['保守敏感度 -10%','參考','樂觀敏感度 +10%'][i],n(x,2),'USD，非GAAP稀釋FY'))):para('沒有同口徑年度參考，不製造情境。'))+para('±10%為示意敏感度；不是三家券商、公司預估或機率分布。')],
 ['EPS × P/E 情境矩陣',matrix+para('以相同財年、非GAAP稀釋美元數據作參考；4/5/6倍為示意敏感度而非目標價。')],
 ['設備、資本支出與產能',para('公司FY27上半年淨Capex指引約 '+n(sca.fy27H1CapexGuidanceApprox)+' USDm，下半年預期更高。區分已發生支出、管理層指引、良率與實際量產。法說p10。')],
 ['業外收入警報與盈餘品質',t(['GAAP項目','USDm'],[['利息收入',n(op.interestIncome)],['其他業外淨額',n(op.otherNonOperatingNet)],['稅前盈餘',n(op.pretaxIncome)],['股權投資調整',n(op.equityInvestmentAdjustment)],['股權報酬調整',n(op.shareBasedCompensationAdjustment)]])+para('業外淨額占稅前 '+n((op.interestIncome+op.otherNonOperatingNet)/op.pretaxIncome*100,2)+'%。部分核實；各項稅額、實現及現金流穿透不足，不推估正常化EPS。')],
 ['長約與催化劑',t(['公司管理層披露','數字'],[['已簽SCA',String(sca.signed)],['前季期末',String(sca.priorQuarterEnd)],['前次法說',String(sca.previousCall)],['剩餘履約義務 USDm',n(sca.remainingPerformanceObligationsApprox)],['累積財務承諾 USDm',n(sca.financialCommitmentsApprox)]])+para('長約與RPO不是當期營收；交付、價格與客戶付款條件仍應持續追蹤。累積財務承諾中絕大多數是現金存款，但不等於全部現金；未揭露精確現金承諾金額。公司法說p7。')],
 ['風險與反向論證',para('記憶體景氣反轉、AI支出或客戶集中、供給競爭、製程良率、封裝與Capex執行變化。預估必須按財年、股數與會計方法分開；估值僅供參考。')],
 ['核對完整度',para('原始官方財報覆蓋17個財季及4完整財年；所有法定稀釋EPS保留原件值。FY2024Q3之中心比值0.29564依原件揭露精度四捨五入0.30。Q4基本EPS三個歷史缺口不展示。原始券商文件限私人驗證；公開內容不包含券商名稱、檔名或路徑。')],
 ['研究結論',para('追蹤下季實際營收、GAAP及非GAAP EPS、價格與產品組合、資本支出與長約履約情形。單一券商參考不可等同市場共識，不代表投資建議。')],
 ['官方來源',table(['原始來源','公告/簽署日期'],vm.sources.map(x=>'<tr><td><a href="'+esc(x.url)+'" target="_blank" rel="noopener noreferrer">'+esc(x.title+' · '+x.id)+'</a></td><td>'+esc(x.publishedDate??'—')+'</td></tr>').join(''),'')+para('所有官方文件網址及原始SHA-256在本報告來源資料；研究原件與券商原文未公開。')]
 ];
 return pages.map(([title,content],i)=>({section:{id:'mu-standard-'+(i+1),type:'summary',title,sortOrder:i+1,showSources:false,payloadRefs:['thesis']},content}));
}
export function renderGeneratedReport(vm){
 if(vm.dashboard.micronPrivatePreview){const pages=micronPrivatePages(vm);if(pages.length!==17||vm.profile.expectedPages!==17)throw new Error("MU private draft requires 17 chapters");return shell(vm,pages);}
  if(vm.profile.layout==="research-standard-v2"){
    const rendered=vm.dashboard.usFiscalResearch?micronFormalPages(vm):standardPages(vm);
    if(vm.profile.expectedPages!==undefined&&rendered.length!==vm.profile.expectedPages)throw new Error(`Expected ${vm.profile.expectedPages} generated pages, got ${rendered.length}`);
    return shell(vm,rendered);
  }
  const selected=vm.profile.sections.includes("package-sections")?[...vm.sections].sort((a,b)=>a.sortOrder-b.sortOrder):vm.profile.sections.map(key=>special[key]??vm.sections.find(s=>s.id===key||s.type===key)).filter(Boolean);
  if(!vm.profile.sections.includes("package-sections")&&selected.length!==vm.profile.sections.length)throw new Error("One or more report sections could not be resolved");
  const rendered=selected.map(section=>{const render=renderers[section.type];if(!render)throw new Error(`Unknown report section renderer: ${section.type}`);return{section,content:render(vm,section)}});
  if(vm.profile.expectedPages!==undefined&&rendered.length!==vm.profile.expectedPages)throw new Error(`Expected ${vm.profile.expectedPages} generated pages, got ${rendered.length}`);
  return shell(vm,rendered);
}

const zoomControlsMarkup='<div class="zoom"><button type="button" data-z="fit" class="fit-button active" aria-pressed="true" aria-label="縮放至適合大小">FIT</button><label class="zoom-label" for="zoom-range">ZOOM</label><input id="zoom-range" class="zoom-range" type="range" min="50" max="150" step="1" value="100" aria-label="報告縮放比例" aria-valuetext="FIT"><output id="zoom-value" class="zoom-value" for="zoom-range" aria-live="polite">FIT</output></div>';

// Versioned EPC draft renderer. This is never a signing or publication authority.
const epcScope={consolidated_company:"合併公司",goods_inventory_only:"商品存貨銷售（非工程）",issuer_engineering_order_pipeline:"公司自結工程訂單"};
const epcMissing=x=>x?.status==="not_disclosed"?"未揭露":x?.status==="not_applicable"?"不適用":"尚無可核實資料";
function epcAmount(x,scale){
 if(x?.value===null||x?.value===undefined)return epcMissing(x);
 const value=Number(x.value)/(scale==="thousand"?100000:100);
 return value.toLocaleString("zh-TW",{minimumFractionDigits:2,maximumFractionDigits:Math.abs(value)<.01?5:2})+" 億元";
}
const epcRate=x=>x?.value===null||x?.value===undefined?epcMissing(x):Number(x.value).toFixed(2)+"%";
const epcTimes=x=>x?.value===null||x?.value===undefined?epcMissing(x):Number(x.value).toFixed(2)+" 次";
const epcPeriod=x=>x.startDate+" 至 "+x.endDate;
function epcSourceRefs(vm,records){
 const list=new Map();for(const v of records)for(const r of v?.sourceRefs??[]){const s=vm.sourceMap[r.sourceId];if(!s)throw new Error("Unknown EPC source");list.set(r.sourceId+":"+r.pdfPage,s.title+" PDF p."+r.pdfPage)}
 return list.size?"<p class='fineprint'>官方來源："+[...list.values()].map(esc).join("；")+"</p>":"";
}
function epcStructuredPages(vm){
 const m=vm.epcContractRealization;
 const page=(id,title,content)=>({section:standardSection(id,title,["epcContractRealization"],false),content});
 const cells=arr=>"<tr>"+arr.map(v=>"<td>"+esc(v)+"</td>").join("")+"</tr>";
 const periodRows=m.financialPeriods.map(r=>cells([epcPeriod(r.period),epcScope[r.scopeId]??r.scopeId,
   epcAmount(r.opening.contractLiabilityTotal,r.scale),epcAmount(r.closing.contractLiabilityTotal,r.scale),
   epcAmount(r.closing.contractLiabilityCurrent,r.scale),epcAmount(r.closing.contractLiabilityNoncurrent,r.scale),epcAmount(r.closing.contractAssetTotal,r.scale),epcAmount(r.closing.netContractLiability,r.scale)]));
 const cashRows=m.financialPeriods.map(r=>cells([epcPeriod(r.period),epcAmount(r.flows.recognizedRevenue,r.scale),epcAmount(r.flows.operatingCashFlowNet,r.scale),epcAmount(r.flows.customerCashReceipts,r.scale),epcRate(r.derived.ocfToRevenuePct),epcRate(r.derived.liabilityYoYPct),epcRate(r.derived.liabilityQoQPct),epcTimes(r.derived.receivablesTurnoverTimes)]));
 const balanceSources=m.financialPeriods.flatMap(r=>[r.opening.contractLiabilityTotal,r.closing.contractLiabilityTotal,r.closing.contractLiabilityCurrent,r.closing.contractLiabilityNoncurrent,r.closing.contractAssetTotal,r.flows.operatingCashFlowNet]);
 const receivables=m.financialPeriods.map(r=>cells([epcPeriod(r.period),epcAmount(r.closing.tradeReceivablesNet,r.scale),epcAmount(r.closing.notesReceivableNet,r.scale),epcAmount(r.closing.relatedTradeReceivablesNet,r.scale),epcTimes(r.derived.receivablesTurnoverTimes)]));
 const receivableSources=m.financialPeriods.flatMap(r=>[r.closing.tradeReceivablesNet,r.closing.notesReceivableNet,r.closing.relatedTradeReceivablesNet]);
 const recognition=m.financialPeriods.flatMap(r=>r.recognitionCohorts.map(v=>({r,v})));
 const cohortRows=recognition.map(({r,v})=>cells([epcPeriod(v.recognitionPeriod),epcScope[v.scopeId]??v.scopeId,v.openingDate,epcAmount(v.openingContractLiability,r.scale),epcAmount(v.recognizedRevenueFromOpening,r.scale),epcRate(v.realizationRatePct)]));
 const cohortSources=recognition.flatMap(({v})=>[v.openingContractLiability,v.recognizedRevenueFromOpening]);
 const pages=[
 page("epc-balance-structured","工程履約｜合約負債、合約資產與現金",
  "<p class='fineprint'>合約負債、應收、實際營收及現金回收為不同口徑。合約負債不代表保證收款；未揭露不是零。</p>"+
  module("EPC POSITION","開期、期末合約負債與合約資產",table(["財報期間","範圍","期初負債","期末負債","期末流動","期末非流動","期末合約資產","淨合約負債"],periodRows.join("")),"wide")+
  module("EPC CASH","營收與營業現金流分列",table(["財報期間","本期營收","營業現金流","客戶實際收款","OCF/營收","負債YoY","負債QoQ","應收周轉"],cashRows.join("")),"wide")+epcSourceRefs(vm,balanceSources)),
 page("epc-cohort-structured","工程履約｜期初合約負債實際轉列營收",
  "<p class='fineprint'>兌現率＝財報明列本期由期初同口徑負債認列收入 ÷ 期初餘額。不得用負債餘額差、在手訂單或總營收當作替代值；非現金回收率。</p>"+
  module("EPC COHORT","期初負債兌現（同期間／同範圍）",table(["本期認列期間","適用範圍","期初日","期初負債","轉列本期營收","兌現率"],cohortRows.join("")),"wide")+
  "<p>"+esc("若只揭露商品銷售合約，就不能據此推估工程或整體轉列。")+"</p>"+epcSourceRefs(vm,cohortSources)+module("EPC COLLECTION", "期末應收與收款觀察",table(["期間","應收帳款淨額","應收票據淨額","關係人應收淨額","應收周轉"],receivables.join("")),"wide")+epcSourceRefs(vm,receivableSources))
 ];
 const pRows=m.pipelinePeriods.map(r=>cells([epcPeriod(r.period),epcScope[r.scopeId]??r.scopeId,epcAmount(r.openingIssuerBacklog,r.scale),epcAmount(r.newSignedOrders,r.scale),epcAmount(r.closingIssuerBacklog,r.scale),epcAmount(r.openingBacklogCohort.recognizedRevenueFromOpeningBacklog,r.scale),epcRate(r.openingBacklogCohort.backlogRealizationRatePct),epcAmount(r.remainingPerformanceObligations,r.scale)]));
 const pRefs=m.pipelinePeriods.flatMap(r=>[r.openingIssuerBacklog,r.newSignedOrders,r.closingIssuerBacklog,r.remainingPerformanceObligations]);
 const typedPipeline=(vm.industryMetrics??[]).filter(r=>r.profileId==="cleanroom_epc"&&["new_orders","backlog"].includes(r.metricId)&&r.evidenceStatus==="official_actual");
 const typedLabel={new_orders:"新簽訂單",backlog:"在手訂單"};
 const typedAmount=r=>{const scales={unit:1,thousand:1e3,million:1e6,billion:1e9};if(r.unit!=="money"||!scales[r.scale])throw new Error("Unknown typed pipeline monetary basis");return num(r.value*scales[r.scale]/1e8)+" "+r.currency+" 億"};
 const typedRows=typedPipeline.map(r=>cells([typedLabel[r.metricId],epcPeriod(r.period),typedAmount(r),r.definitionNote]));
 pages.push(page("epc-order-structured","工程履約｜在手訂單、新簽與未履約義務",
 "<p>公司自結在手訂單不等同合約負債或 IFRS 15 尚未履行之履約義務（RPO）。本頁皆按原始揭露區分，不能用總營收 ÷ 在手訂單推算兌現。未披露RPO年度分配時不推估。</p>"+
 ThesisChain(["取得訂單","工程施作","依會計政策認列營收","請款與收款追蹤"])+
 (typedRows.length?module("ISSUER PIPELINE UPDATE","公司最新工程訂單揭露",table(["指標","期間","金額","口徑與來源"],typedRows.join("")),"wide"):"")+
 (pRows.length?module("EPC PIPELINE","公司訂單與IFRS 15 分別呈現",table(["期間","範圍","期初在手","新簽","期末在手","期初在手轉營收","訂單兌現率","IFRS15 RPO"],pRows.join("")),"wide")+epcSourceRefs(vm,pRefs):"<p>本次私有原件未取得可核實的在手訂單／新簽及 IFRS 15 RPO 時序，不補零、不估算。</p>")+
 (m.pipelinePeriods.some(r=>r.expectedRevenueSchedule.length)?module("EPC RPO","原始公告預計認列年度",table(["期間","明列年度","金額"],m.pipelinePeriods.flatMap(r=>r.expectedRevenueSchedule.map(v=>cells([epcPeriod(r.period),String(v.year),epcAmount(v.amount,r.scale)]))).join("")),"wide"):"<p>未取得可核實的 IFRS 15 RPO 預計收入年度明細；不自行分配。</p>")));
 return pages;
}

function epcQuarterReconciliationPages(vm){
 const factor={unit:1,thousand:1e3,million:1e6,billion:1e9},monthly=new Map(vm.monthlyRevenue.map(r=>[`${r.year}-${r.month}`,r]));const rows=[];
 for(const a of vm.actuals){if(!Number.isInteger(a.quarter)||a.quarter<1||a.quarter>4)continue;const months=[1,2,3].map(i=>monthly.get(`${a.fiscalYear}-${(a.quarter-1)*3+i}`));if(months.some(m=>!m))continue;if(!factor[a.scale]||months.some(m=>!factor[m.scale]||m.currency!==a.currency))throw new Error("EPC quarter/month reconciliation basis mismatch");const sum=months.reduce((total,m)=>total+m.revenue*factor[m.scale]/1e6,0),official=a.revenue*factor[a.scale]/1e6,diff=official-sum,pct=official===0?null:100*Math.abs(diff)/Math.abs(official);const disclosedReference=vm.company.slug==="lk-6139"&&vm.company.ticker==="6139"&&a.period==="2025Q4"&&pct!==null&&pct>1&&vm.claims.some(c=>c.id==="lk-2025q4-monthly-statutory-discrepancy"&&c.sourceIds.includes("lk-6139-fy2025-board-revenue-confirmation")&&c.text.includes("以正式財報為準")&&c.text.includes("差異原因未經官方直接證實"));rows.push(`<tr data-quarter-reconciliation="${esc(a.period)}"${disclosedReference?' data-comparison-basis="monthly-reference-statutory-primary"':""}><td>${esc(a.period+(a.evidenceClass==="research_inference"?" (FY-9M衝生)":""))}</td><td>${esc(num(sum,3))}</td><td>${esc(num(official,3))}</td><td>${esc(num(diff,3))}</td><td>${pct===null?"未定義":esc(num(pct,4))+"%"}</td><td>${pct!==null&&pct<=1+1e-9?"容許範圍":disclosedReference?"自結參考／法定為準":"需進一步核對"}</td></tr>`)}
 const pages=[];for(let i=0;i<rows.length;i+=8)pages.push({section:standardSection("epc-quarter-reconciliation-"+(i/8+1),"月營收與季財報勾稽",["monthlyRevenue","actuals"],false),content:module("OFFICIAL RECONCILIATION","原始公告月營收與法定財報口徑，單位 TWD 百萬",table(["季度","三月合計","法定季報","差額","相對季報","判讀"],rows.slice(i,i+8).join("")),"wide")+"<p>差額＝法定季報減三月合計；比率以法定季報為分母。保留兩組原始公告數值，不擅自推斷差異原因，不用估算數取代。</p>"});
 const explanations=vm.claims.filter(c=>/lk-2025q4-(?:monthly-statutory-discrepancy|jv-scope-hypothesis)$/.test(c.id));if(explanations.length)pages.push({section:standardSection("epc-reconciliation-scope-note","月營收差異｜公司揭露與可能口徑",["claims","monthlyRevenue","actuals"],false),content:module("CROSS-SOURCE DISCLOSURE","原始資料與尚未定論的差異原因",explanations.map(c=>`<article class="split"><p>${esc(c.text)}</p><small>${c.sourceIds.map(id=>{const src=vm.sourceMap[id];return `<a href="${esc(src.url)}" target="_blank" rel="noopener noreferrer">${esc(src.title)}</a>`}).join(" | ")}</small></article>`).join(""),"wide")});return pages;
}
function epcAuthorPages(vm,existing){
 const groups={readerthesis:"投資論點與分析",industrydrivers:"產業驅動與訂單動能",riskitems:"風險與反證條件",catalysts:"後續可核對催化",sourceboundearningsnarrative:"財報實績與獲利解讀",valuationscenarioexplanation:"估值情境與口徑",contractliabilityrealizationnarrative:"工程履約與收款解讀"};
 const text=existing.map(x=>x.content).join("\n");const records=vm.claims.filter(c=>c.id.includes("-epc-author-"));const pages=[];
 for(const [key,title] of Object.entries(groups)){
  const matching=records.filter(c=>new RegExp("-epc-author-"+key+"-\\d+$").test(c.id));
  const remaining=matching.filter(c=>!text.includes(esc(c.text)));
  for(let i=0;i<remaining.length;i+=3){const chunk=remaining.slice(i,i+3);const body=chunk.map(c=>{const refs=c.sourceIds.map(id=>{const src=vm.sourceMap[id];if(!src||src.evidenceClass!=="official")throw new Error("EPC author claim source not public official");return `<a href="${esc(src.url)}" target="_blank" rel="noopener noreferrer">${esc(src.title)}</a>`});return `<article data-epc-author-claim="${esc(c.id)}" class="split"><p>${esc(c.text)}</p><small>${SourceLabel(c.evidenceClass)} ${refs.join(" ; ")}</small></article>`}).join("");pages.push({section:standardSection("epc-author-analysis-"+key+"-"+(i/3+1),title,["claims"],false),content:module("RESEARCH ANALYSIS",title,body,"wide")})}
 }
 const final=existing.map(x=>x.content).concat(pages.map(x=>x.content)).join("\n");
 if(records.some(c=>!final.includes(esc(c.text))))throw new Error("EPC authored claim display coverage missing");
 return pages;
}

import { EPC_READER_PROFILE_NAME, epcReaderProfileHash, renderEpcReaderDraft, renderEpcReaderFormalCandidate } from "./epc-reader-renderer.mjs";
export const EPC_FORMAL_RENDER_ACTIVATION=false;
export function renderEpcDraft(pkg, profileName, profile, { feature = false, readerProfile = null } = {}) {
 if(readerProfile!==null){if(readerProfile!==EPC_READER_PROFILE_NAME||profileName!=="full-research")throw new Error("Unknown versioned reader selector");return renderEpcReaderDraft(pkg,{feature,profile:readerProfile});}
 if(feature!==true || pkg.schemaVersion!=="1.1.0" || pkg.report.status!=="draft" || pkg.report.visibility!=="unlisted") throw new Error("EPC v1.1 draft preview disabled or non-draft package");
 return renderEpcVersioned(pkg,profileName,profile);
}
export function renderEpcFormalCandidate(pkg,profileName,profile,authorization){
 if(!EPC_FORMAL_RENDER_ACTIVATION)throw new Error("EPC formal render feature off");
 if(pkg.schemaVersion!=="1.1.0"||pkg.report.status!=="published"||pkg.report.visibility!=="listed"||!pkg.report.publishedAt||authorization?.slug!==pkg.company.slug||authorization.packageHash!==sha256(pkg)||authorization.reportVersion!==pkg.report.version||authorization.mode!=="FORMAL_PRIVATE_CANDIDATE_RENDER")throw new Error("EPC formal candidate render authorization mismatch");
 if(profile.readerProfile!==undefined){if(profile.readerProfile!==EPC_READER_PROFILE_NAME||profileName!=="full-research"||profile.readerProfileHash!==epcReaderProfileHash()||profile.epcExpectedPages!==14)throw new Error("Unknown formal reader selector");return renderEpcReaderFormalCandidate(pkg,{authorization});}
 const html=renderEpcVersioned(pkg,profileName,profile);
 const payload=JSON.parse(/<script[^>]*id=["']research-report-payload["'][^>]*>([\s\S]*?)<\/script>/i.exec(html)?.[1]||"null");
 if(!Number.isInteger(profile.epcExpectedPages)||payload.profile.expectedPages!==profile.epcExpectedPages||payload.report.status!=="published")throw new Error("EPC formal rendered page/schema identity");
 return html;
}
function renderEpcVersioned(pkg, profileName, profile) {
 if(profile.layout!=="research-standard-v2" || !pkg.epcContractRealization || !pkg.industryProfiles?.some(p=>p.profileId==="cleanroom_epc"&&p.role==="primary")) throw new Error("EPC profile required");
 const splitActuals=Array.isArray(pkg.actuals)&&pkg.actuals.length>=19&&!pkg.dashboard.brokerStudy&&!profile.splitHistoricalActuals;
 const draftProfile=splitActuals?{...profile,splitHistoricalActuals:true}:profile;
 const vm=buildReportViewModel(pkg,profileName,draftProfile);
 vm.schemaVersion=pkg.schemaVersion;
 vm.epcContractRealization=pkg.epcContractRealization;
 for(const key of ["industryProfiles","industryMetrics","segmentGroups","estimateCohorts","priceSnapshots","valuationReferences","reportCoverage","sectionEligibility","publicFindings","brokerCoveragePublic","sourcePrivacy"])vm[key]=pkg[key];
 const isMonthly=s=>/\/t21sc03_/.test(s.url??"")&&s.coveredPeriods?.length===1&&/^\d{4}-\d{2}$/.test(s.coveredPeriods[0]);
 const months=vm.sources.filter(isMonthly),otherSources=vm.sources.filter(s=>!isMonthly(s));
 const directoryHead=otherSources.slice(0,6),directoryTail=otherSources.slice(6);
 vm.epcSourceDirectoryIds=[...months,...directoryHead].map(s=>s.id);
 const legacy=standardPages(vm);
 const scenarioYear=vm.dashboard?.brokerEpsSensitivity?.year;
 if(Number.isInteger(scenarioYear)){for(const page of legacy){page.content=page.content.replace(/(<table class="research-table broker-eps-sensitivity"><thead><tr><th>)EPS \u60c5\u5883(<\/th>)/g,`$1${scenarioYear}F EPS \u60c5\u5883$2`)}}
 if(profile.expectedPages!==undefined&&legacy.length!==profile.expectedPages+(splitActuals?1:0))throw new Error(`Legacy base page count mismatch: ${legacy.length} expected ${profile.expectedPages+(splitActuals?1:0)}`);
 const priceRows=(vm.priceSnapshots??[]).map(r=>"<tr><td>"+esc(r.tradeDate)+"</td><td>"+esc(num(r.price))+" "+esc(r.currency)+"</td><td>"+esc(r.priceBasis==="official_close"?"官方收盤":r.priceBasis)+"</td></tr>");
 // Preserve full thesis but move metrics/navigation to their own readable pages.
 legacy[0].content=`<div class="company-identity"><div><em>COMPANY DOSSIER</em><h2>${esc(vm.company.ticker)} ${esc(vm.company.name)}</h2><p>${esc(vm.company.industry)}</p></div><dl><div><dt>Research date</dt><dd>${esc(vm.asOfDate)}</dd></div><div><dt>Version</dt><dd>${esc(vm.report.version)}</dd></div></dl></div>${renderers.summary(vm)}`;
 legacy.splice(1,0,{section:standardSection("epc-key-metrics","關鍵財務座標與行情",["actuals","priceSnapshots"],false),content:renderers["kpi-grid"](vm)+(priceRows.length?module("MARKET SNAPSHOT","官方收盤行情參考",table(["交易日","股價","口徑"],priceRows.join("")),"wide"):"")});
 const riskIndex=legacy.findIndex(x=>x.section.id==="standard-risks"||x.section.title==="催化劑與風險矩陣");
 if(riskIndex>=0){const riskPages=[];for(const [label,items,tone] of [["催化劑",vm.catalysts,"good"],["風險與反證",vm.risks,"bad"]]){for(let j=0;j<items.length;j+=3){const rows=items.slice(j,j+3).map(r=>`<article class="split ${tone}"><b>${esc(r.title)}</b><p>${esc(r.notes??r.impact)}</p><small>影響 ${esc(r.impact)} | ${esc(r.status)}${r.probability?" | 機率 "+esc(r.probability):""}</small></article>`).join("");riskPages.push({section:standardSection("epc-risk-"+tone+"-"+(j/3+1),label,[tone==="good"?"catalysts":"risks"],false),content:rows})}}
 riskPages.push({section:standardSection("epc-risk-boundary","方針與判讀邊界",["thesis"],false),content:module("CURRENT VIEW","目前研究觀點",`<p>${esc(vm.dashboard.currentThesis??vm.dashboard.currentView)}</p><p>${esc(vm.dashboard.currentView)}</p><p>${esc(vm.dashboard.estimateNote)}</p>`,"wide")});legacy.splice(riskIndex,1,...riskPages)}
 const conclusionIndex=legacy.findIndex(x=>x.section.id==="standard-conclusion"||x.section.title==="研究結論");
 if(conclusionIndex>=0){const counts={green:0,yellow:0,red:0};vm.ranking.forEach(r=>{if(r.status in counts)counts[r.status]++});const claimRows=vm.claims.slice(0,4);const conclusionPages=[{section:standardSection("epc-conclusion-summary","研究結論",["thesis","signalSnapshots"],false),content:module("DECISION","核心結論",`<p>${esc(vm.dashboard.conclusion)}</p><p>${esc(vm.thesis.summary)}</p>`,"wide")+metrics([metric("支持訊號",counts.green),metric("待確認",counts.yellow),metric("風險訊號",counts.red)])}, {section:standardSection("epc-conclusion-evidence","支持結論的證據",["claims"],false),content:module("EVIDENCE","支持判讀",bullets(claimRows.map(c=>c.text)),"wide")}];
 for(let j=0;j<vm.dashboard.verificationChain.length;j+=4)conclusionPages.push({section:standardSection("epc-conclusion-followup-"+(j/4+1),"後續追蹤項目",["thesis"],false),content:module("TRACKING","下一次研究須核對",bullets(vm.dashboard.verificationChain.slice(j,j+4)),"wide")});legacy.splice(conclusionIndex,1,...conclusionPages)}
 legacy.splice(legacy.length-1,0,...epcQuarterReconciliationPages(vm),...epcStructuredPages(vm));
 legacy.splice(legacy.length-1,0,...epcAuthorPages(vm,legacy));
 // Explicit source appendix: paginate official records without shrinking type or losing a source.
 for(let i=0;i<directoryTail.length;i+=8){const rows=directoryTail.slice(i,i+8);const body=rows.map((source,index)=>`<article class="source-record"><b>${String(i+index+7).padStart(2,"0")}</b><div>${SourceLabel(source.evidenceClass)}<strong>${esc(source.provider)} | <a href="${esc(source.url)}" target="_blank" rel="noopener noreferrer">${esc(source.title)}</a></strong><small>${esc(source.id)} | ${esc(source.publishedDate??source.accessedDate??"日期未揭露")} | ${esc(source.coveredPeriods.join(" / "))}</small>${officialCrossTableDisclosure(vm.company,source)?`<p>${esc(officialCrossTableDisclosure(vm.company,source))}</p>`:""}</div></article>`).join("");legacy.push({section:standardSection("epc-source-appendix-"+(i/8+1),"公開資料來源｜續頁",["sources"],false),content:`<div class="source-records">${body}</div>`})}
 const roster=[...vm.epcSourceDirectoryIds,...directoryTail.map(s=>s.id)];if(roster.length!==vm.sources.length||new Set(roster).size!==vm.sources.length)throw new Error("EPC source directory coverage mismatch");
 // Navigation inherits every actual rendered chapter; summary outline must match it.
 const indexPage={section:standardSection("epc-complete-index","完整研究章節索引",["sections"],false),content:""};legacy.splice(2,0,indexPage);indexPage.content=module("RESEARCH MAP","全部章節",outlineGrid("","",legacy.map(row=>row.section.title)),"wide");
 vm.profile={...draftProfile,expectedPages:legacy.length};
 return shell(vm,legacy);
}
