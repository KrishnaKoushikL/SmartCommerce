// Model Vercel's static-file precedence and SPA fallback entirely in Chrome.
import assert from "node:assert/strict";
import fs from "node:fs";
import { chromium } from "playwright-core";

const config = JSON.parse(fs.readFileSync("vercel.json", "utf8"));
assert.deepEqual(config.rewrites, [
  { source: "/(.*)", destination: "/index.html" },
]);
const headers = Object.fromEntries(
  config.headers
    .find((h) => h.source === "/(.*)")
    .headers.map(({ key, value }) => [key, value]),
);
assert.equal(headers["X-Frame-Options"], "DENY");
assert.equal(headers["X-Content-Type-Options"], "nosniff");
assert.match(headers["Content-Security-Policy"], /frame-ancestors 'none'/);
const origin = "https://example.vercel.app";
const api = "https://example.onrender.com/api/v1/";
const browser = await chromium.launch({ channel: "chrome" });
try {
  const context = await browser.newContext({ serviceWorkers: "block" });
  const errors = [];
  context.on("weberror", (e) => errors.push(e.error().name));
  context.on("requestfailed", (r) => errors.push(new URL(r.url()).pathname));
  await context.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.href.startsWith(api))
      return route.fulfill({
        headers: { "Access-Control-Allow-Origin": origin },
        json: { items: [], total: 0, categories: [] },
      });
    if (url.origin !== origin) return route.abort();
    const file = "dist/vercel-check" + url.pathname;
    return route.fulfill({
      headers,
      path: fs.statSync(file, { throwIfNoEntry: false })?.isFile()
        ? file
        : "dist/vercel-check" + config.rewrites[0].destination,
    });
  });
  const page = await context.newPage();
  const response = page.waitForResponse((r) =>
    r.url().startsWith(api + "products"),
  );
  await page.goto(origin + "/");
  assert.equal((await response).status(), 200);
  await page.getByText("No products found. Try another search.").waitFor();
  assert.equal(
    await page.evaluate(async () => {
      const icon = new Image();
      icon.src = document.querySelector('link[rel="icon"]').href;
      await icon.decode();
      return icon.naturalWidth > 0;
    }),
    true,
  );
  // Keep the storefront open so navigation cannot cancel Chrome's favicon request.
  const admin = await context.newPage();
  await admin.goto(origin + "/admin");
  await admin.getByText("Admin sign in", { exact: true }).first().waitFor();
  assert.deepEqual(errors, []);
  console.log("Local Vercel simulation passed");
} finally {
  await browser.close();
}
