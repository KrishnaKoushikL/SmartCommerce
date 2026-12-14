import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, useData, message, money } from "../api";
import { useNotice } from "../context";
import { Field, Load, Pager, Empty } from "../UI";
function Editor({ product: p, mode, close }) {
  const [error, set] = useState(""),
    [busy, wait] = useState(false);
  async function submit(e) {
    e.preventDefault();
    wait(true);
    const body = Object.fromEntries(new FormData(e.currentTarget));
    try {
      if (mode === "Restock")
        await api.post("/inventory/restock", {
          product_id: p.id,
          quantity: Number(body.quantity),
        });
      else if (p.id) await api.patch("/products/" + p.id, body);
      else await api.post("/products", body);
      close(true);
    } catch (err) {
      set(message(err));
    } finally {
      wait(false);
    }
  }
  return (
    <form className="panel" onSubmit={submit}>
      <h2>
        {mode} product {p.id && "#" + p.id}
      </h2>
      {mode === "Restock" ? (
        <Field
          type="number"
          min="1"
          max="2147483647"
          name="quantity"
          label="Units to add"
        />
      ) : (
        <div className="pair">
          <Field
            label="Name"
            name="name"
            minLength={2}
            maxLength={150}
            defaultValue={p.name}
          />
          <Field
            label="Category"
            name="category"
            minLength={2}
            maxLength={100}
            defaultValue={p.category}
          />
          <Field
            label="Price (INR)"
            name="price"
            type="number"
            min="0"
            step=".01"
            defaultValue={p.price}
          />
          {!p.id && (
            <Field
              label="Initial stock"
              name="stock_quantity"
              type="number"
              min="0"
              max="2147483647"
            />
          )}
          <Field
            label="Image URL (HTTPS or local path)"
            name="image_url"
            required={false}
            maxLength={500}
            defaultValue={p.image_url || ""}
          />
          <label>
            Description
            <textarea
              name="description"
              maxLength={5000}
              defaultValue={p.description}
            />
          </label>
        </div>
      )}
      {error && <p role="alert">{error}</p>}
      <div className="row">
        <button disabled={busy}>Save</button>
        <button type="button" className="quiet" onClick={() => close(false)}>
          Close
        </button>
      </div>
    </form>
  );
}
function Table({ columns, rows, render }) {
  return rows.length ? (
    <div className="panel overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr>
            {columns.map((c) => (
              <th className="p-3" key={c}>
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((p) => (
            <tr key={p.id} className="border-t border-slate-200">
              {render(p).map((v, i) => (
                <td key={columns[i]} className="p-3">
                  {v}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <Empty>No matching records</Empty>
  );
}
export function Products() {
  const [params, set] = useSearchParams(),
    q = useData("/products?" + params),
    notify = useNotice();
  const [editor, edit] = useState(null);
  function open(mode, product = {}) {
    edit({ mode, product });
    window.scrollTo(0, 0);
  }
  function close(saved) {
    edit(null);
    if (saved) {
      notify("Inventory updated");
      q.reload();
    }
  }
  async function remove(p) {
    if (!confirm("Hide " + p.name + " from the catalogue?")) return;
    try {
      await api.delete("/products/" + p.id);
      notify("Product archived");
      q.reload();
    } catch (e) {
      notify(message(e));
    }
  }
  return (
    <>
      <div className="row between">
        <h1>Products</h1>
        <button onClick={() => open("New")}>New product</button>
      </div>
      {editor && (
        <Editor
          key={editor.mode + editor.product.id}
          {...editor}
          close={close}
        />
      )}
      <form
        className="filters"
        key={params.toString()}
        onSubmit={(e) => {
          e.preventDefault();
          set([...new FormData(e.currentTarget)].filter(([, v]) => v));
        }}
      >
        <input
          aria-label="Search products"
          placeholder="Search products"
          name="search"
          defaultValue={params.get("search") || ""}
        />
        <input
          aria-label="Category filter"
          placeholder="Category"
          name="category"
          defaultValue={params.get("category") || ""}
        />
        <button>Search</button>
        <button className="quiet" type="button" onClick={() => set({})}>
          Reset
        </button>
      </form>
      <Load query={q}>
        {(d) => (
          <>
            <Table
              columns={[
                "ID",
                "Product",
                "SKU",
                "Category",
                "Price",
                "Stock",
                "Actions",
              ]}
              rows={d.items}
              render={(p) => [
                p.id,
                p.name,
                p.sku,
                p.category,
                money(p.price),
                <b key="stock" className={p.stock_quantity <= 5 ? "warn" : ""}>
                  {p.stock_quantity}
                </b>,
                <div key="actions" className="row">
                  <button className="quiet" onClick={() => open("Edit", p)}>
                    Edit
                  </button>
                  <button onClick={() => open("Restock", p)}>Restock</button>
                  <button className="danger" onClick={() => remove(p)}>
                    Archive
                  </button>
                </div>,
              ]}
            />
            <Pager data={d} />
          </>
        )}
      </Load>
    </>
  );
}
export function Logs() {
  const [params, set] = useSearchParams(),
    q = useData("/inventory/logs?" + params);
  return (
    <>
      <h1>Inventory logs</h1>
      <form
        className="filters"
        onSubmit={(e) => {
          e.preventDefault();
          const id = e.currentTarget.elements.product_id.value;
          set(id ? { product_id: id } : {});
        }}
      >
        <input
          aria-label="Product ID"
          placeholder="Product ID"
          type="number"
          min="1"
          name="product_id"
          defaultValue={params.get("product_id") || ""}
        />
        <button>Filter</button>
      </form>
      <Load query={q}>
        {(d) => (
          <>
            <Table
              columns={["Event", "Product ID", "Operation", "Change", "Date"]}
              rows={d.items}
              render={(r) => [
                r.id,
                r.product_id,
                r.operation_type,
                r.quantity_change,
                new Date(r.created_at).toLocaleString(),
              ]}
            />
            <Pager data={d} />
          </>
        )}
      </Load>
    </>
  );
}
