const assert = require('node:assert/strict');
const fs = require('node:fs');
const estimate = require('../docs/calculator.js');
const cases = [75000,63750,90000].map((peak, i) => {
  const downloads = [...Array(9).fill(25000), peak,peak,peak];
  const {low,high,b2,excess} = estimate(10000,25000,downloads);
  return {scenario:['direct','free_partner_15_percent_peak','peak_growth_20_percent'][i],
    direct_gb_by_month:downloads, excess_gb:excess, r2_cents:[low,high],
    b2_with_move_cents:b2, stay_savings_cents:[b2-high,b2-low]};
});
const report = {synthetic:true,year:2027,currency:'USD',constant_storage_gb:10000,
  move_cents:25000,existing_r2:true,operations_within_free_tiers:true,
  incremental_partner_fees_cents:0,source:'https://natezhn.github.io/bucketbrief/sample.html',cases};
if (process.argv.includes('--write')) fs.writeFileSync('docs/sample.json',JSON.stringify(report,null,2)+'\n');
assert.deepEqual(require('../docs/sample.json'),report);
const page = fs.readFileSync('docs/sample.html','utf8');
for (const amount of [cases[0].b2_with_move_cents, ...cases[0].r2_cents, ...cases[0].stay_savings_cents,
    cases[1].b2_with_move_cents, -cases[1].stay_savings_cents[1], cases[2].b2_with_move_cents,
    cases[2].stay_savings_cents[0]]) {
  assert.ok(page.includes((amount / 100).toLocaleString('en-US',{style:'currency',currency:'USD'})));
}
