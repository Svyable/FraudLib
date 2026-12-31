// SPDX-License-Identifier: 0BSD
import {chromium} from 'playwright';import assert from 'node:assert/strict';
const browser=await chromium.launch({headless:true});const base=process.env.BASE_URL||'http://127.0.0.1:4178';
try{for(const width of [320,390,1280]){
 const page=await browser.newPage({viewport:{width,height:900}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(base+'/rng-match/');
 await page.getByText('Compatible with this model',{exact:true}).waitFor();
 assert.match(await page.locator('#fit-result').innerText(),/Witness a = -2, b = 8/);assert.match(await page.locator('#fit-result').innerText(),/Synthetic false negative/);
 await page.getByRole('button',{name:'Incompatible intervals'}).click();assert.match(await page.locator('#fit-result').innerText(),/No fit under this model/);
 await page.getByRole('button',{name:'Repeated x conflict'}).click();assert.match(await page.locator('#fit-result').innerText(),/Incompatible intervals at equal x/);
 await page.getByRole('button',{name:'Negative slope fit'}).click();assert.match(await page.locator('#fit-result').innerText(),/b = -1/);
 await page.locator('#rows').fill('0,2,1');await page.getByRole('button',{name:'Check exact affine fit'}).click();assert.match(await page.locator('#fit-error').innerText(),/lower endpoint exceeds/);
 await page.getByRole('button',{name:'Least-squares miss'}).click();
 const before=await page.locator('#fit-result').innerText();await page.locator('#semantics').selectOption('raw');assert.match(await page.locator('#semantic-result').innerText(),/Raw records/);assert.equal(await page.locator('#fit-result').innerText(),before);
 assert.match(await page.locator('#budget-result').innerText(),/Union probability at most 1\/5/);
 await page.locator('#bounds').fill('3/4,3/4');await page.getByRole('button',{name:'Compute conditional union bound'}).click();assert.match(await page.locator('#budget-result').innerText(),/Union probability at most 1/);
 await page.locator('#bounds').fill('1.2');await page.getByRole('button',{name:'Compute conditional union bound'}).click();assert.match(await page.locator('#budget-error').innerText(),/probability bound/);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);assert.deepEqual(errors,[]);
 await page.close();console.log(width+'px exact fit/no-fit, negative control, model context, conditional bound and no overflow PASS');
}}finally{await browser.close();}
