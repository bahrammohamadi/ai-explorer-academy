const {test,expect}=require('@playwright/test');
const axe=require('axe-core');
test('WCAG 2.2 automated A/AA checks on primary views',async({page},info)=>{
 test.setTimeout(120000);
 await page.setViewportSize({width:390,height:844});
 const violations=[],incomplete=[];
 await page.goto('http://127.0.0.1:8080/');
 await page.addScriptTag({content:axe.source});
 async function check(name){
   await page.evaluate(()=>document.fonts.ready);
   const report=await page.evaluate(()=>axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}}));
   violations.push(...report.violations.map(v=>({view:name,id:v.id,impact:v.impact,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))})));
   incomplete.push(...report.incomplete.map(v=>({view:name,id:v.id,nodes:v.nodes.map(n=>n.target)})));
   expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 }
 await check('home');
 await page.getByRole('button',{name:/شروع مأموریت/}).click();await check('lesson');
 await page.getByRole('button',{name:'آزمایشگاه',exact:true}).click();await page.getByRole('button',{name:'چالش‌ها',exact:true}).click();await check('quiz');
 await page.getByRole('button',{name:'آزمایشگاه',exact:true}).click();await check('lab');
 await page.getByRole('button',{name:/فرمانده ربات/}).click();await check('maze');
 await page.getByRole('button',{name:'آزمایشگاه',exact:true}).click();await page.getByRole('button',{name:'کارت‌ها',exact:true}).click();await check('cards');
 await page.getByRole('button',{name:'اختراع‌ها',exact:true}).click();await check('projects');
 await page.getByRole('button',{name:'بخش والد'}).click();await check('gate');
 await page.getByLabel('رمز والد',{exact:true}).fill('1234');await page.getByRole('button',{name:'باز کردن پنل'}).click();await check('parent');
 await page.getByRole('button',{name:'ارزیابی',exact:false}).first().click();await check('assessment');
 await page.getByRole('button',{name:'صدا و رمز'}).click();await check('settings');
 await info.attach('axe-report',{body:JSON.stringify({violations,incomplete},null,2),contentType:'application/json'});
 expect(violations,JSON.stringify(violations,null,2)).toEqual([]);
});
test('keyboard navigation and no external runtime requests',async({page})=>{
 const external=[];
 page.on('request',r=>{if(!r.url().startsWith('http://127.0.0.1:8080/')&&!r.url().startsWith('data:'))external.push(r.url());});
 await page.goto('http://127.0.0.1:8080/');
 await page.keyboard.press('Tab');
 await expect(page.locator('.skip')).toBeFocused();
 await page.keyboard.press('Enter');
 await expect(page.locator('main')).toBeFocused();
 await page.getByRole('button',{name:/شروع مأموریت/}).click();
 expect(await page.evaluate(()=>document.documentElement.lang)).toBe('fa');
 expect(external).toEqual([]);
});
