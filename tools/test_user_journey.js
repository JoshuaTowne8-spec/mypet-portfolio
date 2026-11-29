const { chromium } = require("playwright");
const path = require("path");
const { pathToFileURL } = require("url");

async function expectRoute(page, route) {
  await page.waitForFunction((expected) => location.hash === `#/${expected}`, route);
  if (page.url().split("#/")[1] !== route) throw new Error(`Expected ${route}, got ${page.url()}`);
}

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  });
  const page = await browser.newPage({ viewport: { width: 430, height: 900 } });
  const baseUrl = pathToFileURL(path.join(__dirname, "..", "prototype", "index.html")).href;
  await page.goto(`${baseUrl}#/home`, { waitUntil: "load" });
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  const app = page.locator("#app");

  await app.locator('[data-route="serviceProduct"]').click();
  await expectRoute(page, "serviceProduct");
  await app.locator('[data-action="choose-plan"][data-plan="complete"]').click();
  await expectRoute(page, "profile");
  await app.locator('[data-action="save-profile"]').click();
  await expectRoute(page, "materials");

  await page.goto(`${baseUrl}#/upload`, { waitUntil: "load" });
  await app.locator('[data-action="complete-materials"]').click();
  await expectRoute(page, "activityQuestionnaire");
  await app.locator('[data-frequency="running"]').selectOption("daily");
  await app.locator('[data-schedule="activeStart"]').fill("18:00");
  await app.locator('[data-action="save-activity-questionnaire"]').click();
  await expectRoute(page, "studio");
  const questionnaireSaved = await page.evaluate(() => ({
    complete: localStorage.getItem("mypet-activity-questionnaire-completed"),
    profile: JSON.parse(localStorage.getItem("mypet-activity-profile") || "{}"),
  }));
  if (questionnaireSaved.complete !== "true" || questionnaireSaved.profile.activeStart !== "18:00") {
    throw new Error("Activity questionnaire did not persist its answers.");
  }

  await app.locator('[data-route="preview"]').last().click();
  await expectRoute(page, "preview");
  await app.locator('[data-route="publish"]').click();
  await expectRoute(page, "publish");
  await app.locator('[data-action="publish"]').click();
  await expectRoute(page, "agent");
  await app.locator('[data-route="agentTest"]').first().click();
  await expectRoute(page, "agentTest");
  await app.locator('[data-action="publish-agent"]').click();
  await expectRoute(page, "interact");
  await app.locator('[data-route="shop"]').click();
  await expectRoute(page, "shop");
  await app.locator('[data-route="deviceDetail"]').last().click();
  await expectRoute(page, "deviceDetail");
  await app.locator('[data-action="order"]').click();
  await expectRoute(page, "bind");
  await app.locator('[data-action="bind"]').click();
  await expectRoute(page, "network");
  await app.locator('[data-action="network"]').click();
  await expectRoute(page, "sync");
  await app.locator('[data-action="sync"]').click();
  await expectRoute(page, "control");

  console.log("Sequential complete-service journey passed: home -> product -> pet -> model -> agent -> interaction -> PetBox.");
  await browser.close();
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
