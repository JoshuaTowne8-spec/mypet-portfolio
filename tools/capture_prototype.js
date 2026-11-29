const { chromium } = require("playwright");
const path = require("path");
const { pathToFileURL } = require("url");

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  });
  const page = await browser.newPage({ viewport: { width: 430, height: 1600 }, deviceScaleFactor: 1 });
  const baseUrl = pathToFileURL(path.join(__dirname, "..", "prototype", "index.html")).href;
  await page.goto(`${baseUrl}#/home`, { waitUntil: "load" });
  const routes = ["home", "digitalProduct", "serviceProduct", "me"];
  const dimensions = {};
  for (const route of routes) {
    await page.goto(`${baseUrl}#/${route}`, { waitUntil: "load" });
    await page.waitForTimeout(250);
    await page.screenshot({ path: path.join(__dirname, "..", "prototype", `${route}-preview.png`), fullPage: true });
    dimensions[route] = await page.locator("#app").evaluate((node) => ({
      clientWidth: node.clientWidth,
      scrollWidth: node.scrollWidth,
      clientHeight: node.clientHeight,
      scrollHeight: node.scrollHeight,
    }));
  }
  await page.goto(`${baseUrl}#/home`, { waitUntil: "load" });
  console.log(JSON.stringify({
    title: await page.title(),
    url: page.url(),
    tabs: await page.locator(".tab-button").allTextContents(),
    products: await page.locator(".product-card").count(),
    stages: await page.locator(".journey-stage").count(),
    dimensions,
  }));
  await browser.close();
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
