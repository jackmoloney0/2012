// Render HTML files to PDF with Chromium (Playwright).  Usage: node render_pdf.js jobs.json
// jobs.json = [{html, pdf, header, footer}]
const { chromium } = require('playwright');
const fs = require('fs');

(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch();
  const context = await browser.newContext();
  for (const j of jobs) {
    const page = await context.newPage();
    await page.goto('file://' + j.html, { waitUntil: 'load' });
    await page.evaluate(async () => { await document.fonts.ready; });
    await page.waitForTimeout(150);
    await page.pdf({
      path: j.pdf,
      format: 'A4',
      printBackground: true,
      displayHeaderFooter: true,
      headerTemplate: j.header,
      footerTemplate: j.footer,
      preferCSSPageSize: true,
      outline: true,
      tagged: true,
    });
    await page.close();
    process.stdout.write('rendered ' + j.pdf + '\n');
  }
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
