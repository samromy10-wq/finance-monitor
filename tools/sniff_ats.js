// Render pages in a browser and report every ATS endpoint they load or link to.
const { chromium } = require('playwright');
const fs = require('fs');
const urls = JSON.parse(fs.readFileSync(process.argv[2]));   // [[name, url], ...]
const out = {};
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({userAgent:'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'});
  await ctx.route('**/*', r => ['image','font','media'].includes(r.request().resourceType()) ? r.abort() : r.continue());
  let i = 0;
  async function worker() {
    const p = await ctx.newPage();
    while (i < urls.length) {
      const [name, url] = urls[i++];
      const reqs = new Set();
      const h = r => reqs.add(r.url());
      p.on('request', h);
      try {
        await p.goto(url, {waitUntil:'domcontentloaded', timeout:40000});
        await p.waitForLoadState('networkidle', {timeout:12000}).catch(()=>{});
        const links = await p.$$eval('a,iframe', as => as.map(a => a.href || a.src));
        const html = await p.content();
        out[name] = {url, final: p.url(), reqs:[...reqs].filter(u=>!/\.(css|png|jpg|svg|woff2?)(\?|$)/.test(u)).slice(0,400), links:[...new Set(links)].slice(0,600), html: html.slice(0,400000)};
      } catch (e) { out[name] = {url, err: String(e).slice(0,120)}; }
      p.off('request', h);
    }
    await p.close();
  }
  await Promise.all([1,2,3,4,5].map(worker));
  fs.writeFileSync(process.argv[3], JSON.stringify(out));
  await b.close();
})();
