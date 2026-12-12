const {test,expect}=require('@playwright/test');
for(const width of [320,390,768,1280])test('mobile product design '+width,async({page},info)=>{
 await page.setViewportSize({width,height:844});await page.goto('http://127.0.0.1:8080/');
 await expect(page.locator('#nav .systemIcon')).toHaveCount(6);
 await expect(page.locator('.chapter')).toHaveCount(4);
 await expect(page.locator('.chapter .world')).toHaveCount(12);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
 const sizes=await page.locator('#nav button').evaluateAll(bs=>bs.map(b=>({w:b.getBoundingClientRect().width,h:b.getBoundingClientRect().height})));
 expect(sizes.every(s=>s.w>=48&&s.h>=48)).toBeTruthy();
 const pos=await page.locator('#nav').evaluate(n=>getComputedStyle(n).position);
 if(width<=720)expect(pos).toBe('fixed');
 await page.getByRole('button',{name:/شروع مأموریت/}).click();
 await expect(page.getByRole('progressbar',{name:'مرحله درس'})).toHaveAttribute('aria-valuenow','1');
 await page.getByRole('button',{name:/قدم بعدی/}).click();
 await expect(page.getByRole('progressbar',{name:'مرحله درس'})).toHaveAttribute('aria-valuenow','2');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
 await info.attach('lesson-'+width,{body:await page.screenshot({fullPage:true}),contentType:'image/png'});
});
