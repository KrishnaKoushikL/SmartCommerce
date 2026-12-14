import "@testing-library/jest-dom/vitest";
import {
  render,
  screen,
  cleanup,
  waitFor,
  fireEvent,
} from "@testing-library/react";
import { beforeEach, afterEach, expect, test, vi } from "vitest";
import userEvent from "@testing-library/user-event";
import App from "../src/App";
import { api, money } from "../src/api";

// jsdom has no layout engine. Real chart geometry is checked by Playwright.
vi.mock("recharts", () => ({
  ResponsiveContainer: () => null,
  BarChart: () => null,
  Bar: () => null,
  Tooltip: () => null,
  XAxis: () => null,
  YAxis: () => null,
  CartesianGrid: () => null,
}));

const product = {
  id: 8,
  sku: "SC-8",
  name: "Desk lamp",
  price: "100.00",
  stock_quantity: 4,
  category: "Office",
  image_url: "/lamp.svg",
};
const line = { ...product, quantity: 1 };
const order = {
  id: 17,
  user_id: 4,
  created_at: "2026-12-01",
  total_amount: "100.00",
  status: "pending",
  items: [
    {
      id: 7,
      product_id: 8,
      product_name: "Original lamp",
      quantity: 1,
      unit_price: "100.00",
      subtotal: "100.00",
    },
  ],
};
const page = (items) => ({
  items,
  total: items.length,
  page: 1,
  total_pages: 1,
});
const button = (name) => screen.findByRole("button", { name });
const enter = (name, value) =>
  fireEvent.change(screen.getByLabelText(name), { target: { value } });
let actor, role, respond, requests;
const original = api.defaults.adapter;
beforeEach(() => {
  actor = userEvent.setup();
  role = "customer";
  requests = [];
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  vi.stubGlobal("scrollTo", vi.fn());
  respond = (url) => {
    if (url === "/auth/login")
      return {
        access_token:
          "test." +
          btoa(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + 3600 })) +
          ".fixture",
      };
    if (url === "/auth/me")
      return {
        id: 4,
        role,
        name: "Sam",
        email: "sam@example.com",
        created_at: "2026-01-01",
      };
    if (url === "/categories") return ["Office"];
    if (url === "/cart/validate") return { valid: true, items: [] };
    if (url.startsWith("/products?")) return page([product]);
    if (url.startsWith("/orders?") || url.startsWith("/orders/admin"))
      return page([order]);
    if (url.startsWith("/orders")) return order;
    if (url === "/admin/overview")
      return {
        products: 123,
        customers: 15,
        orders: 1,
        units: 25,
        revenue: "99",
        inventory: [
          { name: "Out", value: 0 },
          { name: "Low", value: 0 },
        ],
        statuses: [],
        sales: [],
        alerts: [],
      };
    return {};
  };
  api.defaults.adapter = async (config) => {
    requests.push(config);
    return {
      data: await respond(config.url, config),
      status: 200,
      headers: {},
      config,
    };
  };
});
afterEach(() => {
  cleanup();
  localStorage.clear();
  delete api.defaults.headers.common.Authorization;
  api.defaults.adapter = original;
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});
function open(path) {
  window.history.replaceState(null, "", path);
  return render(<App />);
}
async function signIn(path, admin = false) {
  if (admin) role = "admin";
  open(path);
  await screen.findByLabelText("Email");
  enter("Email", "sam@example.com");
  enter("Password", "sample-value");
  await actor.click(await button("Sign in"));
}
test.each([
  ["/checkout", "Welcome back"],
  ["/orders", "Welcome back"],
  ["/admin/products", "Admin sign in"],
])("guards %s", async (path, title) => {
  open(path);
  expect(await screen.findByRole("heading", { name: title })).toBeVisible();
  expect(requests).toHaveLength(0);
});
test("registers and signs in without persisting credentials", async () => {
  open("/register");
  enter("Full name", " Sam ");
  enter("Email", "sam@example.com");
  enter("Password", "sample-value");
  await actor.click(await button("Create account"));
  expect(await screen.findByRole("link", { name: "Orders" })).toBeVisible();
  expect(requests.slice(0, 3).map((r) => r.url)).toEqual([
    "/auth/register",
    "/auth/login",
    "/auth/me",
  ]);
  expect(JSON.parse(requests[0].data).name).toBe("Sam");
  expect(JSON.stringify(localStorage)).not.toMatch(/fixture|sample-value/);
  expect(screen.queryByText("Dashboard")).toBeNull();
});
test("customer credentials cannot open the admin console", async () => {
  await signIn("/admin");
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "customer sign-in",
  );
  expect(screen.queryByText("Overview")).toBeNull();
});
test("catalogue renders text safely and submits filters", async () => {
  const base = respond;
  respond = (url) =>
    url.startsWith("/products?")
      ? page([{ ...product, name: "<b>Desk</b>", stock_quantity: 0 }])
      : base(url);
  open("/shop");
  expect(await screen.findByText("<b>Desk</b>")).toBeVisible();
  expect(await button("Sold out")).toBeDisabled();
  enter("Search products", "Desk");
  await actor.selectOptions(screen.getByLabelText("Category"), "Office");
  await actor.click(await button("Search"));
  await waitFor(() =>
    expect(
      requests.some((r) => r.url.includes("search=Desk&category=Office")),
    ).toBe(true),
  );
});
test("loading, network error, retry and empty catalogue", async () => {
  let fail;
  const base = respond;
  respond = (url) =>
    url.startsWith("/products?")
      ? new Promise((_, reject) => {
          fail = reject;
        })
      : base(url);
  open("/shop");
  expect(screen.getByLabelText("Loading")).toBeInTheDocument();
  await waitFor(() => expect(fail).toBeDefined());
  fail(new Error("offline"));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Connection interrupted",
  );
  respond = () => page([]);
  await actor.click(await button("Retry"));
  expect(await screen.findByText(/No products found/)).toBeVisible();
});
test("cart persists changes and removes a product", async () => {
  const view = open("/shop");
  await actor.click(await button("Add to cart"));
  view.unmount();
  open("/cart");
  await actor.click(await button("Increase Desk lamp"));
  expect(JSON.parse(localStorage.getItem("sc.cart.guest"))[0].quantity).toBe(2);
  await actor.click(await button("Decrease Desk lamp"));
  await actor.click(await button("Remove"));
  expect(await screen.findByText(/Your cart is empty/)).toBeVisible();
});
test("stock exception blocks checkout", async () => {
  localStorage.setItem("sc.cart.guest", JSON.stringify([line]));
  const base = respond;
  respond = (url) =>
    url === "/cart/validate"
      ? {
          valid: false,
          items: [{ id: 8, stock_quantity: 0, issue: "Unavailable" }],
        }
      : base(url);
  await signIn("/checkout");
  expect(await screen.findByRole("alert")).toHaveTextContent("Unavailable");
  expect(await button("Place demo order")).toBeDisabled();
});
test("after a lost response, retry reuses the order key and cart", async () => {
  localStorage.setItem("sc.cart.guest", JSON.stringify([line]));
  const base = respond;
  let lost = true;
  respond = (url) => {
    if (url === "/orders" && lost) {
      lost = false;
      throw Error("offline");
    }
    return base(url);
  };
  await signIn("/checkout");
  await waitFor(async () =>
    expect(await button("Place demo order")).toBeEnabled(),
  );
  await actor.click(await button("Place demo order"));
  await actor.click(await button("Retry order"));
  expect(await screen.findByText(/Order placed/)).toBeVisible();
  const attempts = requests.filter((r) => r.url === "/orders");
  expect(attempts).toHaveLength(2);
  expect(attempts[0].headers["Idempotency-Key"]).toBeTruthy();
  expect(attempts[0].headers["Idempotency-Key"]).toBe(
    attempts[1].headers["Idempotency-Key"],
  );
  expect(attempts[0].data).toBe(attempts[1].data);
  expect(localStorage.getItem("sc.retry.4")).toBeNull();
});
test("history links to a cancellable snapshot", async () => {
  vi.spyOn(window, "confirm").mockReturnValue(true);
  await signIn("/orders");
  await actor.click(await screen.findByText("Order #17"));
  expect(await screen.findByText(/Original lamp/)).toBeVisible();
  await actor.click(await button("Cancel order"));
  expect(
    requests.some((r) => r.url === "/orders/17/cancel" && r.method === "post"),
  ).toBe(true);
});
test("a 401 expires the authenticated session", async () => {
  const base = respond;
  respond = (url, config) => {
    if (url.startsWith("/orders?")) throw { response: { status: 401 }, config };
    return base(url);
  };
  await signIn("/orders");
  expect(await screen.findByText(/Session expired/)).toBeVisible();
  expect(api.defaults.headers.common.Authorization).toBeUndefined();
});
test("admin metrics and sidebar follow the API", async () => {
  await signIn("/admin", true);
  expect(
    await screen.findByText(money(99), {}, { timeout: 5000 }),
  ).toBeVisible();
  expect(screen.getByText("123")).toBeVisible();
  await actor.click(await button("Toggle sidebar"));
  expect(await button("Toggle sidebar")).toHaveAttribute(
    "aria-expanded",
    "false",
  );
});
test("admin edits price and restocks by product ID", async () => {
  await signIn("/admin/products", true);
  await actor.click(await button("Edit"));
  enter("Price (INR)", "125");
  await actor.click(await button("Save"));
  expect(
    requests.some(
      (r) =>
        r.method === "patch" &&
        r.url === "/products/8" &&
        JSON.parse(r.data).price === "125",
    ),
  ).toBe(true);
  await actor.click(await button("Restock"));
  enter("Units to add", "2");
  await actor.click(await button("Save"));
  expect(
    JSON.parse(requests.find((r) => r.url === "/inventory/restock").data),
  ).toEqual({ product_id: 8, quantity: 2 });
});
