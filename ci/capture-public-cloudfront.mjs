import { chromium } from 'playwright';
import { writeFile, mkdir } from 'node:fs/promises';
import path from 'node:path';
const base = 'https://d6oennms0h6ql.cloudfront.net';
const out = 'coursework/ci-evidence';
await mkdir(out, {recursive:true});
const browser = await chromium.launch({headless:true});
const page = await browser.newPage({viewport:{width:1365,height:900},deviceScaleFactor:1});
const checks=[];
const targets = [
 ['home','/'], ['atlas','/atlas/'], ['pipeline','/pipeline/'],
 ['journey','/research/'], ['guestbook','/guestbook/'], ['contact','/contact/']
];
try {
  for(const [name,route] of targets){
    const record={page:name,route,url:base+route,origin:'PUBLIC CLOUDFRONT (not AWS console)',utc:new Date().toISOString()};
    try {
      const response=await page.goto(base+route,{waitUntil:'domcontentloaded',timeout:20000});
      await page.waitForTimeout(1200);
      record.httpStatus=response?.status()??null;
      if(name==='atlas'){
        record.dataSourceStatus=await page.locator('#status').textContent().catch(()=>null);
      }
      if(name==='pipeline'){
        record.dataSourceStatus=await page.locator('#source-status').textContent().catch(()=>null);
      }
      if(name==='guestbook'){
        record.widgetStatus=await page.locator('#read-status').textContent().catch(()=>null);
      }
      const screenshot=path.join(out,'public-cloudfront-'+name+'.png');
      await page.screenshot({path:screenshot,fullPage:true,animations:'disabled'});
      record.screenshot=screenshot;
    } catch (e) {
      record.error=String(e.message||e).slice(0,400);
    }
    checks.push(record);
  }
} finally {
  await browser.close();
}
await writeFile(path.join(out,'public-cloudfront-browser-checks.json'),
  JSON.stringify({provenance:'Direct anonymous Chromium browser against published CloudFront domain; not AWS console or live DynamoDB proof',
  recordedAtUTC:new Date().toISOString(),checks},null,2));
console.log(checks.map(x=>x.page+': '+(x.httpStatus??x.error)).join('\n'));
