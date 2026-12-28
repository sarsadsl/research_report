// Isolated MU historical raw filing precision; exact source pins, never generic tolerance.
import {readFileSync} from 'node:fs';
export const history=JSON.parse(readFileSync(new URL('./fixtures/micron-raw-history-pins.json',import.meta.url),'utf8'));
export const micronDetails=JSON.parse(readFileSync(new URL("./fixtures/micron-public-fy27q1-details.json",import.meta.url),"utf8"));
export function micronHistoryRoundedEps(record,sources){
 const p=history.periods[record.period],c=record.epsCalculation,n=c?.numerator,d=c?.denominator,s=sources?.find(x=>x.id===p?.sourceId),pin=history.sources[p?.sourceId];
 if(!p||!pin||record.currency!=='USD'||record.scale!=='million'||record.evidenceClass!=='official'||c.accountingBasis!=='US GAAP consolidated'||c.basis!=='diluted'||c.roundingDecimals!==2||c.roundingMode!=='half-up'||n.kind!=='dilutedProfitForEPS'||d.kind!=='weightedAverageDilutedShares'||n.scale!=='million'||d.scale!=='million'||n.currency!=='USD'||n.sourceId!==p.sourceId||d.sourceId!==p.sourceId||n.location!==p.numeratorLocation||d.location!==p.denominatorLocation||s?.url!==pin.url||s.evidenceClass!=='official'||s.publishedDate!==pin.asOfDate||!s.notes?.includes(pin.sha256)||JSON.stringify([n.value,d.value,record.eps])!==JSON.stringify(p.values)||!Number.isInteger(n.value)||!Number.isInteger(d.value)||d.value<=.5||!p.flowSources.every(x=>record.sourceIds.includes(x)))return false;
 if(Object.entries(p.financials).some(([k,v])=>record[k]!==v))return false;
 for(const sid of p.flowSources){const f=sources.find(x=>x.id===sid),z=history.sources[sid];if(!f||!z||f.evidenceClass!=='official'||f.url!==z.url||f.publishedDate!==z.asOfDate||!f.notes?.includes(z.sha256))return false;}
 const a=n.value,b=d.value,r=record.eps, ratios=[(a-.5)/(b-.5),(a-.5)/(b+.5),(a+.5)/(b-.5),(a+.5)/(b+.5)],lo=Math.min(...ratios),hi=Math.max(...ratios),ctr=a/b;
 const rounded=Math.sign(ctr)*Math.floor(Math.abs(ctr)*100+.500000001)/100;
 return r!==0 && Math.sign(r)===Math.sign(ctr) && hi>=r-.005 && lo<=r+.005 && Math.abs(rounded-r)<=Math.abs(r)*.01+1e-9;
}
