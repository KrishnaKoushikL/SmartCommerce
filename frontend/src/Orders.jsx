import { useState, useRef, useEffect } from "react";
import {
  Link,
  useParams,
  useLocation,
  useSearchParams,
  useNavigate,
} from "react-router-dom";
import { api, useData, money, message, steps, statuses } from "./api";
import { useSession, useCart, useNotice } from "./context";
import { Load, Pager, Empty, Badge } from "./UI";
import { Picture } from "./Storefront";

export function Cart({ checkout }) {
  const { user } = useSession(),
    { items, change, clear } = useCart(),
    go = useNavigate();
  const [busy, wait] = useState(false),
    [error, set] = useState(""),
    lock = useRef(false);
  const key = "sc.retry." + user?.id;
  const payload = items
    .map(({ id, quantity, price }) => ({
      product_id: id,
      quantity,
      expected_price: price,
    }))
    .sort((a, b) => a.product_id - b.product_id);
  const pending = JSON.parse(localStorage.getItem(key) || "null");
  const same =
    pending &&
    (JSON.stringify(pending.items) === JSON.stringify(payload) ||
      JSON.stringify(pending.items) ===
        JSON.stringify(
          payload.map(({ product_id, quantity }) => ({ product_id, quantity })),
        ));
  const body = JSON.stringify(payload);
  const [preview, show] = useState(null);
  const [revision, recheck] = useState(0);
  const current =
    preview?.body === body && preview.revision === revision ? preview : null;
  useEffect(() => {
    if (body === "[]" || same) return;
    const controller = new AbortController();
    api
      .post(
        "/cart/validate",
        { items: JSON.parse(body) },
        { signal: controller.signal },
      )
      .then(({ data }) => show({ ...data, body, revision }))
      .catch((e) => {
        if (!controller.signal.aborted)
          show({ body, revision, error: message(e) });
      });
    return () => controller.abort();
  }, [body, revision, same]);
  const blocked = !same && !current?.valid;

  async function place() {
    if (lock.current || blocked) return;
    lock.current = true;
    wait(true);
    set("");
    try {
      const attempt = JSON.parse(localStorage.getItem(key) || "null") || {
        items: payload,
        key: crypto.randomUUID(),
      };
      if (!same && JSON.stringify(attempt.items) !== JSON.stringify(payload))
        throw Error("Check order history before starting another checkout.");
      localStorage.setItem(key, JSON.stringify(attempt));
      const { data } = await api.post(
        "/orders",
        { items: attempt.items },
        { headers: { "Idempotency-Key": attempt.key } },
      );
      clear();
      localStorage.removeItem(key);
      go("/orders/" + data.id, { replace: true, state: { placed: true } });
    } catch (e) {
      if ([400, 404, 409, 422].includes(e.response?.status)) {
        localStorage.removeItem(key);
        recheck((x) => x + 1);
      }
      set(e.isAxiosError ? message(e) : e.message);
    } finally {
      lock.current = false;
      wait(false);
    }
  }
  return (
    <>
      <h1>{checkout ? "Checkout" : "Shopping cart"}</h1>
      {pending && !same && (
        <div className="panel stack">
          An earlier checkout is unresolved.{" "}
          <Link className="link" to="/orders">
            Check your orders
          </Link>
          <button
            onClick={() => {
              if (
                confirm(
                  "Have you checked whether this order was placed? A new attempt can create another order.",
                )
              ) {
                localStorage.removeItem(key);
                go("/cart");
              }
            }}
          >
            Start a new attempt
          </button>
        </div>
      )}
      {!items.length ? (
        <Empty>
          Your cart is empty.{" "}
          <Link className="link" to="/shop">
            Browse products
          </Link>
        </Empty>
      ) : (
        <div className="split">
          <section className="stack">
            {items.map((i) => (
              <div className="panel row" key={i.id}>
                <div className="w-24">
                  <Picture product={i} />
                </div>
                <div className="flex-1">
                  <h3>{i.name}</h3>
                  <p>
                    {money(i.price)} × {i.quantity}
                  </p>
                </div>
                {!checkout && (
                  <div className="row">
                    <button
                      className="quiet"
                      aria-label={"Decrease " + i.name}
                      onClick={() => change(i, i.quantity - 1)}
                    >
                      −
                    </button>
                    {i.quantity}
                    <button
                      className="quiet"
                      aria-label={"Increase " + i.name}
                      disabled={i.quantity >= Math.min(10000, i.stock_quantity)}
                      onClick={() => change(i, i.quantity + 1)}
                    >
                      +
                    </button>
                    <button className="quiet" onClick={() => change(i, 0)}>
                      Remove
                    </button>
                  </div>
                )}
              </div>
            ))}
          </section>
          <section className="panel stack">
            <h2>Order summary</h2>
            <strong className="block">
              Estimate{" "}
              {money(
                items.reduce(
                  (s, i) => s + Math.round(Number(i.price) * 100) * i.quantity,
                  0,
                ) / 100,
              )}
            </strong>
            <p>
              Demo checkout · No payment or delivery. The server confirms
              current prices and stock on submission.
            </p>
            {!same && !current && (
              <p role="status">Checking stock and prices...</p>
            )}
            {!same && current?.error && (
              <div role="alert">
                {current.error}
                <button onClick={() => recheck((x) => x + 1)}>
                  Retry validation
                </button>
              </div>
            )}
            {!same &&
              current?.items
                ?.filter((line) => line.issue)
                .map((line) => {
                  const item = items.find((i) => i.id === line.id);
                  return (
                    <div key={line.id} role="alert">
                      {item.name}: {line.issue}. {line.stock_quantity}{" "}
                      available.
                      {!checkout && line.stock_quantity > 0 && (
                        <button
                          onClick={() =>
                            change(
                              {
                                ...item,
                                price: line.price,
                                stock_quantity: line.stock_quantity,
                              },
                              Math.min(item.quantity, line.stock_quantity),
                            )
                          }
                        >
                          Use {money(line.price)} x{" "}
                          {Math.min(item.quantity, line.stock_quantity)}
                        </button>
                      )}
                    </div>
                  );
                })}
            {error && <p role="alert">{error}</p>}
            {checkout ? (
              <>
                <button
                  disabled={busy || blocked || !!(pending && !same)}
                  onClick={place}
                >
                  {busy
                    ? "Submitting…"
                    : same
                      ? "Retry order"
                      : "Place demo order"}
                </button>
                <Link className="link block" to="/cart">
                  Edit cart
                </Link>
              </>
            ) : (
              <Link className="btn" to="/checkout">
                Checkout
              </Link>
            )}
          </section>
        </div>
      )}
    </>
  );
}
export function Profile() {
  const { user, logout } = useSession();
  return (
    <div className="panel stack">
      <h1>{user.name}</h1>
      <p>{user.email}</p>
      <p>Customer since {new Date(user.created_at).toLocaleDateString()}</p>
      <button onClick={logout}>Sign out</button>
    </div>
  );
}

export function OrderList({ admin }) {
  const [params, set] = useSearchParams();
  function filter(field, value) {
    const next = new URLSearchParams(params);
    next.delete("page");
    if (value) next.set(field, value);
    else next.delete(field);
    set(next);
  }
  const query = useData(
    (admin ? "/orders/admin/all" : "/orders") + "?" + params,
  );
  return (
    <>
      <h1>{admin ? "Orders" : "My orders"}</h1>
      <div className="filters">
        <select
          aria-label="Order status"
          value={params.get("status") || ""}
          onChange={(e) => filter("status", e.target.value)}
        >
          <option value="">All statuses</option>
          {statuses.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <form
          key={params.toString()}
          className="filters"
          onSubmit={(e) => {
            e.preventDefault();
            filter("search", e.currentTarget.elements.term.value.trim());
          }}
        >
          <input
            aria-label="Search orders"
            placeholder="Order ID or product name"
            name="term"
            maxLength={150}
            defaultValue={params.get("search") || ""}
          />
          <button>Search orders</button>
          <button type="button" className="quiet" onClick={() => set({})}>
            Reset
          </button>
        </form>
      </div>
      <Load query={query}>
        {(d) => {
          const rows = d.items;
          return (
            <>
              {rows.length ? (
                rows.map((o) => (
                  <Link
                    key={o.id}
                    className="panel row between"
                    to={(admin ? "/admin" : "") + "/orders/" + o.id}
                  >
                    <strong>Order #{o.id}</strong>
                    {admin && <span>Customer #{o.user_id}</span>}
                    <p>{new Date(o.created_at).toLocaleDateString()}</p>
                    <Badge value={o.status} />
                    <b>{money(o.total_amount)}</b>→
                  </Link>
                ))
              ) : (
                <Empty>No matching orders</Empty>
              )}
              <Pager data={d} />
            </>
          );
        }}
      </Load>
    </>
  );
}
export function OrderDetail({ admin }) {
  const { id } = useParams(),
    { state } = useLocation(),
    path = "/orders/" + id,
    q = useData(path),
    notify = useNotice();
  const [busy, wait] = useState(false);
  async function update(status) {
    if (
      status === "cancelled" &&
      !confirm("Cancel this order and restore stock?")
    )
      return;
    wait(true);
    try {
      if (status === "cancelled") await api.post(path + "/cancel");
      else await api.patch(path + "/status", { status });
      notify("Order updated");
      q.reload();
    } catch (e) {
      notify(message(e));
      q.reload();
    } finally {
      wait(false);
    }
  }
  return (
    <Load query={q}>
      {(o) => {
        const index = steps.indexOf(o.status);
        return (
          <>
            <Link to={admin ? "/admin/orders" : "/orders"}>← Orders</Link>
            <h1>
              {state?.placed && index === 0 ? "Order placed · " : ""}Order #
              {o.id}
            </h1>
            <p>
              {new Date(o.created_at).toLocaleString()} · Customer #{o.user_id}
            </p>
            <div className="panel stack">
              <div className="row">
                {index < 0 ? (
                  <Badge value="cancelled" />
                ) : (
                  steps.map((s, i) => (
                    <span
                      key={s}
                      className={"badge " + (i <= index ? "delivered" : "")}
                      aria-current={i === index ? "step" : undefined}
                    >
                      {i < index ? "✓ " : i === index ? "Current · " : ""}
                      {s}
                    </span>
                  ))
                )}
              </div>
              {o.items.map((i) => (
                <div className="row between" key={i.id}>
                  <Link className="link" to={"/products/" + i.product_id}>
                    {i.product_name} (#{i.product_id})
                  </Link>
                  <span>
                    {money(i.unit_price)} × {i.quantity}
                  </span>
                  {money(i.subtotal)}
                </div>
              ))}
              <h2>Total {money(o.total_amount)}</h2>
            </div>
            <div className="row">
              {admin && index >= 0 && index < 3 && (
                <button
                  disabled={busy}
                  onClick={() => update(steps[index + 1])}
                >
                  Mark {steps[index + 1]}
                </button>
              )}
              {index >= 0 && index < 2 && (
                <button
                  className="danger"
                  disabled={busy}
                  onClick={() => update("cancelled")}
                >
                  Cancel order
                </button>
              )}
            </div>
          </>
        );
      }}
    </Load>
  );
}
