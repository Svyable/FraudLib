// SPDX-License-Identifier: 0BSD
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch({headless:true});
const base=process.env.BASE_URL||'http://127.0.0.1:4178';
async function checkLayout(page,width,stage){
  const layout=await page.evaluate(()=>{
    const viewport=innerWidth,scrollWidth=document.documentElement.scrollWidth;
    const offenders=[...document.querySelectorAll('body *')].flatMap(e=>{
      const r=e.getBoundingClientRect();
      if(!e.getClientRects().length||(!r.width&&!r.height))return [];
      return r.left<0||r.right>viewport||e.scrollWidth>e.clientWidth+1
        ? [{tag:e.tagName,id:e.id,className:String(e.className),left:Math.round(r.left),
          right:Math.round(r.right),scroll:e.scrollWidth,client:e.clientWidth}]:[];
    }).slice(0,30);
    return {viewport,scrollWidth,offenders};
  });
  assert.equal(layout.scrollWidth<=layout.viewport,true,
    width+'px '+stage+' layout overflow: '+JSON.stringify(layout));
}
try{
 for(const width of [320,390,1280]){
  const page=await browser.newPage({viewport:{width,height:900}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'/trial-design-audit/');
  await page.getByText('Two benchmark cases recomputed with exact fractions.').waitFor();
  const results=page.locator('#results'),first=results.locator('article').nth(0),second=results.locator('article').nth(1);
  assert.equal(await results.locator('article').count(),2);
  assert.match(await first.innerText(),/24\.533546/);
  assert.match(await second.innerText(),/34\.829415/);
  assert.match(await first.innerText(),/Eligibility in the original capped problem is unknown/);
  await first.locator('summary').first().click();
  assert.match(await first.locator('pre').first().innerText(),/383336658484072353\/15625000000000000/);
  await checkLayout(page,width,'expanded exact fractions');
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
  await checkLayout(page,width,'final inclusive reading');
  assert.deepEqual(errors,[]);
  assert.equal(await page.getByRole('link',{name:'Explore LibLib'}).getAttribute('href'),'https://svyable.github.io/LibLib/');
  await page.close();console.log(width+'px: primary values, strict/cap controls, exact fractions, invalid cap and no overflow PASS');
 }
}finally{await browser.close()}
