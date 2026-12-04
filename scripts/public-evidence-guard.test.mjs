import assert from 'node:assert/strict';
import test from 'node:test';
import { assertPublicResearch } from './public-evidence-guard.mjs';

const issuer = 'https://www.mpi.com.tw';
const official = (url, company = {slug:'mpi-6223',ticker:'6223'}) => ({
  company, sources:[{id:'mpi-filing',evidenceClass:'official',url}],
  actuals:[{sourceIds:['mpi-filing']}],
});
const pdf = issuer + "/wp-content/uploads/2026/05/%E6%97%BA%E7%9F%BD115.Q1%E5%90%88%E4%BD%B5%E8%B2%A1%E7%B0%BDIFRS%E6%AD%A3%E7%A8%BFV2.pdf";
test('admit only checked issuer pages and exact filings for MPI 6223', () => {
  for (const url of [pdf, issuer+'/about/',issuer+'/investors-relationship/monthly-revenue/'])
    assert.doesNotThrow(() => assertPublicResearch(official(url)));
});
test('reject unknown issuer paths, crafted URL variants and other companies', () => {
  for (const url of [issuer+'/wp-content/uploads/2026/11/unconfirmed.pdf',
    issuer+'/wp-admin/', issuer+'/about/?x=1', issuer+'/about/#x',
    issuer+'/%2fabout/', issuer+'/unknown/../about/', 'https://x@www.mpi.com.tw/about/', 'https://drive.google.com/file/d/x/'])
    assert.throws(() => assertPublicResearch(official(url)), /blocked/);
  assert.throws(() => assertPublicResearch(official(pdf,{slug:'avc-3017',ticker:'3017'})), /blocked/);
});
test('keep source IDs, verifier material and official evidence class gates', () => {
  const x=official(pdf);
  assert.throws(() => assertPublicResearch({...x,actuals:[{sourceIds:['private']}]}),/blocked/);
  assert.throws(() => assertPublicResearch({...x,notes:'file:///not-public'}),/blocked/);
  assert.throws(() => assertPublicResearch({...x,sources:[{...x.sources[0],evidenceClass:'market_consensus'}]}),/blocked/);
});
