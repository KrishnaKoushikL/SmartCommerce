import assert from "node:assert/strict";
import fs from "node:fs";
import { chromium, firefox, webkit } from "playwright-core";
import { preview } from "vite";
const { email, admin, password, product, title } = JSON.parse(
  fs.readFileSync(0, "utf8"),
);
const host = "http://127.0.0.1:15173",
  api = "http://127.0.0.1:18000/api/v1";
const server = await preview({
  mode: "test",
  build: { outDir: "dist/test" },
  preview: { host: "127.0.0.1", port: 15173, strictPort: true },
});
try {
  const root = await fetch(host);
  assert.equal(root.status, 200, "Unexpected preview HTTP " + root.status);
  assert.match(await root.text(), /id="root"/);
  const ready = await fetch(api + "/ready", { headers: { Origin: host } });
  assert.equal(ready.status, 200, "Test API unavailable");
  assert.equal(ready.headers.get("access-control-allow-origin"), host);
} catch (error) {
  await server.close();
  throw error;
}
const target = process.argv[2] || "chrome";
const engine = { chrome: chromium, firefox, webkit }[target];
const browser = await engine.launch(
  target === "chrome"
    ? { channel: "chrome", headless: true }
    : { headless: true },
);
const errors = [];
async function open(path) {
  const p = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  p.setDefaultTimeout(20000);
  p.on("pageerror", (e) => errors.push(e.name));
  p.on("console", (msg) => {
    if (msg.type() === "error") console.warn("Browser console error", target);
  });
  p.on("requestfailed", (r) =>
    console.warn("Request failed", r.method(), new URL(r.url()).pathname),
  );
  p.on("dialog", (d) => d.accept());
  await p.route("**/*", (r) =>
    r
      .request()
      .url()
      .startsWith(host + "/") ||
    r
      .request()
      .url()
      .startsWith(api + "/")
      ? r.continue()
      : r.abort(),
  );
  assert.equal((await p.goto(host + path)).status(), 200);
  return p;
}
const click = (p, name) =>
  p.getByRole("button", { name, exact: true }).first().click();
const link = (p, name) =>
  p.getByRole("link", { name, exact: true }).first().click();
const fill = (p, name, v) => p.getByLabel(name, { exact: true }).fill(v);
const see = (p, text) => p.getByText(text, { exact: true }).first().waitFor();
async function shot(p, name) {
  await p.waitForTimeout(900);
  assert(
    await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
    "Horizontal overflow: " + name,
  );
  await p.screenshot({
    path: "dist/browser/" + target + "-" + name + ".png",
    fullPage: true,
  });
}
async function credentials(p, account) {
  await fill(p, "Email", account);
  await fill(p, "Password", password);
}
try {
  const p = await open("/");
  await see(p, product.name);
  const headers = (await p.request.get(host)).headers();
  assert.equal(headers["x-content-type-options"], "nosniff");
  await shot(p, "store");
  await p.keyboard.press("Tab");
  assert(
    await p.evaluate(() =>
      ["A", "BUTTON"].includes(document.activeElement.tagName),
    ),
  );
  await p.setViewportSize({ width: 768, height: 1024 });
  await shot(p, "tablet");
  await p.route(api + "/products?*", (r) => r.abort(), { times: 1 });
  await link(p, "Shop");
  await p.getByRole("alert").waitFor();
  await click(p, "Retry");
  await see(p, product.name);
  await p.goto(host + "/");
  await see(p, product.name);
  await p.setViewportSize({ width: 390, height: 844 });
  await shot(p, "mobile");
  await link(p, "Shop");
  await fill(p, "Search products", product.name);
  await p.getByLabel("Category", { exact: true }).selectOption("Audio");
  await click(p, "Search");
  await see(p, "1 product");
  await p.getByText(product.name).click();
  await see(p, "5 available");
  await click(p, "Add to cart");
  await link(p, "Cart (1)");
  await p.reload();
  await click(p, "Increase " + product.name);
  await link(p, "Checkout");
  await link(p, "Create account");
  await fill(p, "Full name", "Browser Customer");
  await credentials(p, email);
  await click(p, "Create account");
  await see(p, "Place demo order");
  console.log("Registration, mobile browse and persistent cart passed");
  const keys = [];
  await p.route(api + "/orders", async (r) => {
    if (r.request().method() !== "POST") return r.continue();
    keys.push(r.request().headers()["idempotency-key"]);
    if (keys.length === 1) {
      await r.fetch();
      return r.abort();
    }
    return r.continue();
  });
  const submit = p.getByRole("button", { name: "Place demo order" });
  await p.waitForFunction(() =>
    [...document.querySelectorAll("button")].some(
      (b) => b.textContent.includes("Place demo order") && !b.disabled,
    ),
  );
  await submit.evaluate((b) => {
    b.click();
    b.click();
  });
  await p.getByRole("button", { name: "Retry order" }).waitFor();
  assert.equal(keys.length, 1);
  await click(p, "Retry order");
  await p.getByText(/Order placed/).waitFor();
  assert(keys[0] && keys[0] === keys[1]);
  async function stock(n) {
    const res = await p.request.get(api + "/products/" + product.id);
    assert.equal((await res.json()).stock_quantity, n);
  }
  await stock(3);
  await click(p, "Cancel order");
  await see(p, "cancelled");
  await stock(5);
  await link(p, "Profile");
  await see(p, email);
  await click(p, "Sign out");
  await link(p, "Sign in");
  await credentials(p, email);
  await click(p, "Sign in");
  await p.getByText(product.name, { exact: true }).click();
  await click(p, "Add to cart");
  await link(p, "Cart (1)");
  await link(p, "Checkout");
  await click(p, "Place demo order");
  await p.getByText(/Order placed/).waitFor();
  assert(keys[2] && keys[2] !== keys[0]);
  const id = p.url().split("/").pop();
  await link(p, "Orders");
  await see(p, "Order #" + id);
  console.log(
    "Lost response, retry, stock, cancellation and new checkout passed",
  );
  const a = await open("/admin");
  await credentials(a, admin);
  await click(a, "Sign in");
  await see(a, "Demo revenue");
  await see(a, "Recent orders");

  await link(a, "Orders");
  await fill(a, "Search orders", "#" + id);
  await click(a, "Search orders");
  await a.waitForURL(/search=/);
  await a.getByText("Order #" + id, { exact: true }).click();
  await see(a, product.name + " (#" + product.id + ")");
  const statusUrl = api + "/orders/" + id + "/status";
  await a.route(
    statusUrl,
    (r) => r.continue({ postData: JSON.stringify({ status: "shipped" }) }),
    { times: 1 },
  );
  const rejected = a.waitForResponse(
    (r) => r.url() === statusUrl && r.status() === 409,
  );
  await click(a, "Mark confirmed");
  await rejected;
  await a.getByText(/Cannot change order status/).waitFor();
  for (const status of ["confirmed", "shipped", "delivered"]) {
    await click(a, "Mark " + status);
    await see(a, "Current · " + status);
  }
  await p.getByText("Order #" + id, { exact: true }).click();
  await see(p, "Current · delivered");
  await link(a, "Overview");
  await see(a, "Recent orders");
  await a.mouse.move(1, 1);
  await a.locator(".recharts-bar-rectangle path").first().waitFor();
  await a
    .getByRole("list", { name: "Orders by status" })
    .getByText(/delivered/i)
    .waitFor({ state: "attached" });
  await shot(a, "dashboard");
  await a.setViewportSize({ width: 768, height: 1024 });
  await shot(a, "admin-tablet");
  await a.setViewportSize({ width: 390, height: 844 });
  await shot(a, "admin-mobile");
  await a.setViewportSize({ width: 1440, height: 960 });
  await link(p, "Admin sign in");
  await p.waitForURL(host + "/");
  await p.evaluate(() => {
    history.pushState({}, "", "/admin");
    window.dispatchEvent(new PopStateEvent("popstate"));
  });
  await p.waitForURL(host + "/");
  assert.equal(await p.getByText("Demo revenue").count(), 0);
  // Match the list URL including the empty query and let FastAPI return 401.
  await p.route(api + "/orders*", (r) =>
    r.continue({
      headers: { ...r.request().headers(), authorization: "Bearer invalid" },
    }),
  );
  const unauthorized = p.waitForResponse(
    (r) => r.url().startsWith(api + "/orders") && r.status() === 401,
  );
  await link(p, "Orders");
  await unauthorized;
  await see(p, "Welcome back");
  console.log("Role guard and 401 redirect passed");
  await link(a, "Products");
  await click(a, "New product");
  await fill(a, "Name", title);
  await fill(a, "Category", "Office");
  await fill(a, "Price (INR)", "299");
  await fill(a, "Initial stock", "2");
  await click(a, "Save");
  await see(a, title);
  await fill(a, "Search products", title);
  await click(a, "Search");
  await a.waitForURL(/search=/);
  const row = a.getByRole("row").filter({ hasText: title });
  await row.getByText("Edit").click();
  await fill(a, "Price (INR)", "399");
  await click(a, "Save");
  await row.getByText(/399\.00/).waitFor();
  await row.getByText("Restock").click();
  await fill(a, "Units to add", "6");
  await click(a, "Save");
  await row.getByText("8", { exact: true }).last().waitFor();
  const pid = await row.locator("td").first().innerText();
  await row.getByText("Archive").click();
  await see(a, "No matching records");
  await link(a, "Inventory logs");
  await fill(a, "Product ID", pid);
  await click(a, "Filter");
  await a.waitForURL(/product_id=/);
  await see(a, "RESTOCK");
  await see(a, "INITIAL_STOCK");
  await click(a, "Sign out");
  await see(a, "Admin sign in");
  assert.equal(errors.length, 0);
  console.log("Admin charts, lifecycle, archive, inventory and audit passed");
} finally {
  await browser.close();
  await server.close();
}
