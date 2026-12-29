export function validateBrokerStudy(study,sensitivity,asOf,errors){
  const fail=m=>errors.push('dashboard.brokerStudy: '+m);
  const day=v=>typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&Number.isFinite(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v;
  const s=study;if(!s||!day(s.asOf)||!day(asOf)||s.asOf>asOf||s.basis!=='ordinary'){fail('report cutoff or basis invalid');return;}
  const count=s.allCandidateDocuments,reviewed=s.independentlyReviewedDocuments,valid=s.validBrokerReports;
  if(![count,reviewed,valid,s.excludedOrUnverifiedDocuments].every(Number.isInteger)||valid<5||valid>reviewed||reviewed>count||s.excludedOrUnverifiedDocuments!==count-valid)fail('overall valid report threshold or coverage invalid');
  if(s.latestFinancialRelease!==null&&(!day(s.latestFinancialRelease)||s.latestFinancialRelease>s.asOf))fail('invalid financial release date');
  const fields=['historicalReference','latestComparable'];
  for(const field of fields){const rows=s[field];if(!Array.isArray(rows)||rows.length>8){fail('invalid cohort');continue;}
    const seen=new Set();for(const r of rows){if(!Number.isInteger(r.fiscalYear)||seen.has(r.fiscalYear)||!Number.isInteger(r.sampleCount)||r.sampleCount<1||r.sampleCount>valid||!day(r.sampleDateFrom)||!day(r.sampleDateTo)||r.sampleDateFrom>r.sampleDateTo||r.sampleDateTo>s.asOf||(field==='latestComparable'&&(!s.latestFinancialRelease||r.sampleDateFrom<s.latestFinancialRelease)))fail('invalid sample identity/date/count');seen.add(r.fiscalYear);
      if(r.sampleCount===1){if(r.median!==null||r.min!==null||r.max!==null||!Number.isFinite(r.singleEstimate))fail('single estimate cannot be consensus');}
      else if(r.singleEstimate!==null||![r.min,r.median,r.max].every(Number.isFinite)||r.min>r.median||r.median>r.max)fail('invalid range');
    }
  }
  if(!fields.includes(s.sensitivityCohort)||!sensitivity){fail('missing sensitivity');return;}
  const row=s[s.sensitivityCohort]?.find(r=>r.fiscalYear===sensitivity.year);const base=row?.median??row?.singleEstimate;
  if(!Number.isFinite(base)||base<=0||sensitivity.year<=Number(asOf.slice(0,4))||!Array.isArray(sensitivity.eps)||sensitivity.eps.length!==3||sensitivity.eps[1]!==base||![sensitivity.eps,sensitivity.multiples].every(a=>Array.isArray(a)&&a.length===3&&a.every((x,i)=>Number.isFinite(x)&&x>0&&(i===0||x>a[i-1]))))fail('sensitivity requires positive matching future base and axes');
  if(Number.isFinite(base)){const cents=Math.round(base*100),expected=[Math.round(cents*90/100)/100,base,Math.round(cents*110/100)/100];if(JSON.stringify(expected)!==JSON.stringify(sensitivity.eps))fail('EPS sensitivity assumptions do not match ±10%');}
  if(JSON.stringify(sensitivity.multiples)!==JSON.stringify([10,15,20]))fail('reference PE assumptions changed');
  if(s.sensitivityCohort==='historicalReference'&&s.latestComparable?.some(r=>r.fiscalYear>Number(asOf.slice(0,4))&&(r.median??r.singleEstimate)>0))fail('current comparable data cannot be replaced by historical');
}

export function renderBrokerStudyCharts(s,x,currency){
  if(!/^[A-Z]{3}$/.test(currency??""))throw new Error("EPS currency required");
  const errs=[];validateBrokerStudy(s,x,s.asOf,errs);if(errs.length)throw new Error(errs.join('; '));
  const h=s.historicalReference,cur=s.latestComparable;const safe=t=>String(t).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));const n=v=>Number(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
  const reportRows=group=>group.length?group.map(r=>`<tr><td>${r.fiscalYear}F</td><td>${r.sampleCount}</td><td>${n(r.median??r.singleEstimate)}${r.sampleCount===1?'（單筆）':''}</td><td>${safe(r.sampleDateFrom)}～${safe(r.sampleDateTo)}</td></tr>`).join(''):'<tr><td colspan="4">無已核實可比較樣本</td></tr>';
  const table=(head,body,id='')=>`<table ${id?'aria-label="'+safe(id)+'"':''}><thead><tr>${head.map(v=>'<th>'+safe(v)+'</th>').join('')}</tr></thead><tbody>${body}</tbody></table>`;
  const cohort=s[x? s.sensitivityCohort:'historicalReference'];const chartRows=cohort.filter(r=>(r.median??r.singleEstimate)>0),max=Math.max(1,...chartRows.map(r=>r.median??r.singleEstimate));
  const chart=`<figure><svg role="img" aria-label="券商預估EPS與樣本數" viewBox="0 0 570 ${32+chartRows.length*45}" style="width:100%;height:auto;font:13px Arial">${chartRows.map((r,i)=>{const v=r.median??r.singleEstimate, y=20+i*45,w=v/max*340;return `<text x="10" y="${y+15}">${r.fiscalYear}F</text><rect x="68" y="${y}" width="${w}" height="22" rx="4" fill="${r.sampleCount===1?'#8995ae':'#386fbc'}"/><text x="${75+w}" y="${y+15}">${n(v)} (n=${r.sampleCount})</text>`}).join('')}</svg><figcaption>券商年度預估（非實績）；${s.sensitivityCohort==='historicalReference'?'歷史參考，非最新共識':'財報發布後可比較預估'}；單筆不是共識。</figcaption></figure>`;
  const range=table([`${x.year}F 試算情境`,`EPS（${currency}/股）`,'假設'],x.eps.map((v,i)=>`<tr><td>${['保守','基準','樂觀'][i]}</td><td>${n(v)}</td><td>${['−10%','參考值','+10%'][i]}</td></tr>`).join(''),'EPS三情境');
  const matrix=table([`${x.year}F EPS（${currency}）`,...x.multiples.map(v=>v+'倍')],x.eps.map((v,i)=>`<tr><td>${['保守','基準','樂觀'][i]} ${n(v)}</td>${x.multiples.map(m=>`<td>${n(v*m)}</td>`).join('')}</tr>`).join(''),'EPS × P/E 九格')+'<p class="narrative">試算區間 '+n(x.eps[0]*x.multiples[0])+' ～ '+n(x.eps[2]*x.multiples[2])+'；基準情境 '+n(x.eps[1]*x.multiples[1])+'。</p>';
  return {historyTable:table(['年度','樣本數','EPS','樣本日期'],reportRows(h)),currentTable:table(['年度','樣本數','EPS','樣本日期'],reportRows(cur)),chart,range,matrix};
}
