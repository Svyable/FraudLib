// SPDX-License-Identifier: 0BSD
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch({headless:true});
const base=process.env.BASE_URL||'http://127.0.0.1:4178';
try{
 for(const width of [320,390,1280]){
  const page=await browser.newPage({viewport:{width,height:900}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'/trial-design-audit/');
  await page.getByText('Two benchmark cases recomputed with exact fractions.').waitFor();
  const results=page.locator('#results'),first=results.locator('article').nth(0),second=results.locator('article').nth(1);
  assert.equal(await results.locator('article').count(),2);
  assert.match(await first.innerText(),/24\.533546/);
  assert.match(await second.innerText(),/34\.829414/);
  assert.match(await first.innerText(),/Eligibility in the original capped problem is unknown/);
  await first.locator('summary').first().click();
  assert.match(await first.locator('pre').first().innerText(),/383336658484072353\/15625000000000000/);
  await page.locator('#scope').selectOption('capped');
  assert.match(await first.innerText(),/comparator exceeds this hypothetical cap/);
  assert.match(await second.innerText(),/cap excludes the printed row itself/);
  await page.locator('#cap').fill('63');
  await page.locator('#cap').press('Tab');
  await page.getByText('Comparator is feasible in this selected comparison class',{exact:false}).first().waitFor();
  assert.match(await second.innerText(),/Comparator is feasible/);
  await page.locator('#scope').selectOption('uncapped');
  await page.locator('#reading').selectOption('strict');
  assert.match(await first.innerText(),/0\.739924/);assert.match(await second.innerText(),/0\.863457/);
  assert.match(await first.innerText(),/Selected interpretation does not meet/);
  await page.locator('#scope').selectOption('capped');
  await page.locator('#cap').fill('');await page.locator('#cap').press('Tab');
  assert.match(await page.locator('#error').innerText(),/integer hypothetical cap/);
  assert.equal(await results.locator('article').count(),0);
  await page.locator('#scope').selectOption('unknown');
  await page.locator('#reading').selectOption('inclusive');
  assert.match(await first.innerText(),/All four rounded values reproduce/);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.deepEqual(errors,[]);
  assert.equal(await page.getByRole('link',{name:'Explore LibLib'}).getAttribute('href'),'https://svyable.github.io/LibLib/');
  await page.close();console.log(width+'px: primary values, strict/cap controls, exact fractions, invalid cap and no overflow PASS');
 }
}finally{await browser.close()}
