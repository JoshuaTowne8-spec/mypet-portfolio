const fs = require("fs");
const path = require("path");
const vm = require("vm");

const sourcePath = path.join(__dirname, "..", "prototype", "app.js");
const source = fs.readFileSync(sourcePath, "utf8");

const store = new Map();
const documentListeners = {};
const sandbox = {
  console,
  localStorage: {
    getItem: (key) => store.get(key) ?? null,
    setItem: (key, value) => store.set(key, String(value)),
    removeItem: (key) => store.delete(key),
  },
  window: {
    location: { hash: "#/welcome" },
    addEventListener: () => {},
  },
  document: {
    addEventListener: (eventName, handler) => { documentListeners[eventName] = handler; },
    getElementById: () => ({
      innerHTML: "",
      textContent: "",
      scrollTop: 0,
      classList: { add: () => {}, remove: () => {} },
    }),
  },
  history: { back: () => {} },
  setTimeout: () => 0,
  clearTimeout: () => {},
};

vm.createContext(sandbox);
vm.runInContext(source, sandbox, { filename: sourcePath });

const rendered = JSON.parse(
  vm.runInContext(
    "JSON.stringify(Object.fromEntries(Object.entries(renderers).map(([key, render]) => [key, render()])))",
    sandbox,
  ),
);
const knownRoutes = new Set(Object.keys(rendered));
const missingTargets = [];

for (const [route, html] of Object.entries(rendered)) {
  if (typeof html !== "string" || html.length < 40) {
    throw new Error(`Route ${route} did not render meaningful HTML.`);
  }

  for (const match of html.matchAll(/data-route="([^"]+)"/g)) {
    if (!knownRoutes.has(match[1])) {
      missingTargets.push(`${route} -> ${match[1]}`);
    }
  }
}

if (missingTargets.length) {
  throw new Error(`Missing route targets:\n${missingTargets.join("\n")}`);
}

const questionnaire = {
  querySelectorAll: (selector) => selector === "[data-frequency]"
    ? [{ dataset: { frequency: "running" }, value: "daily" }]
    : [{ dataset: { schedule: "activeStart" }, value: "18:00" }],
};
const actionTarget = {
  dataset: { action: "save-activity-questionnaire" },
  closest: (selector) => {
    if (selector === "[data-route]") return null;
    if (selector === "[data-action]") return actionTarget;
    if (selector === ".questionnaire-screen") return questionnaire;
    return null;
  },
};
documentListeners.click({ target: actionTarget });
const savedProfile = JSON.parse(store.get("mypet-activity-profile") || "{}");
if (store.get("mypet-activity-questionnaire-completed") !== "true" || savedProfile.activeStart !== "18:00" || savedProfile.frequencies?.running !== "daily") {
  throw new Error("Activity questionnaire answers were not persisted.");
}

console.log(`Prototype check passed: ${knownRoutes.size} routes rendered, 0 broken links, questionnaire persisted.`);
