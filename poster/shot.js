const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:2});
await p.goto('file:///home/user/RedShadow/poster/poster-lime.html');await p.waitForTimeout(800);
await p.screenshot({path:'/home/user/RedShadow/poster/gives-you-wings-poster-lime.png'});await b.close()})();
