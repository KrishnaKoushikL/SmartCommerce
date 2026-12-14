import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  ArrowRight,
  Plus,
  Package,
  Monitor,
  Lightbulb,
  Watch,
  Headphones,
} from "lucide-react";
import { useData, money } from "./api";
import { useSession, useCart, useNotice } from "./context";
import { Load, Pager, Empty } from "./UI";
import { useState } from "react";

export function Picture({ product: p }) {
  const [bad, fail] = useState(false);
  const url = /^(https:\/\/|\/(?!\/))/.test(p.image_url)
    ? p.image_url
    : /mouse/i.test(p.name)
      ? "/mouse.svg"
      : null;
  const Icon =
    {
      Electronics: Monitor,
      Lifestyle: Watch,
      Office: Lightbulb,
      Audio: Headphones,
    }[p.category] || Package;
  return (
    <div className={"picture tint" + (p.id % 4)}>
      {url && !bad ? (
        <img
          alt={p.name}
          src={url}
          referrerPolicy="no-referrer"
          onError={() => fail(true)}
        />
      ) : (
        <Icon size={84} strokeWidth={1.1} />
      )}
    </div>
  );
}
function Buy({ p }) {
  const { items, change } = useCart(),
    notify = useNotice(),
    { user } = useSession();
  const n = items.find((i) => i.id === p.id)?.quantity || 0;
  if (user?.role === "admin") return null;
  return (
    <button
      disabled={
        n >= Math.min(p.stock_quantity, 10000) || (!n && items.length >= 100)
      }
      onClick={() => {
        change(p, n + 1);
        notify("Added to cart");
      }}
    >
      <Plus size={16} />
      {!p.stock_quantity
        ? "Sold out"
        : n >= p.stock_quantity
          ? "At limit"
          : "Add to cart"}
    </button>
  );
}
function Cards({ items }) {
  return items.length ? (
    <div className="grid4">
      {items.map((p) => (
        <article key={p.id} className="panel card">
          <Link to={"/products/" + p.id}>
            <Picture product={p} />
            <small>{p.category}</small>
            <h3>{p.name}</h3>
          </Link>
          <strong>{money(p.price)}</strong>
          <Buy p={p} />
        </article>
      ))}
    </div>
  ) : (
    <Empty>No products found. Try another search.</Empty>
  );
}
export function Home() {
  const featured = useData("/products?page_size=4");
  return (
    <>
      <section className="hero">
        <div>
          <small>THE WORKSPACE COLLECTION</small>
          <h1>
            Better tools.
            <br />
            Better workdays.
          </h1>
          <p>Everyday essentials for your desk and beyond.</p>
          <Link to="/shop" className="btn">
            Shop collection <ArrowRight size={18} />
          </Link>
        </div>
        <img src="/audio.svg" alt="Illustration of over-ear headphones" />
      </section>
      <div className="row between">
        <h2>Latest arrivals</h2>
        <Link className="link" to="/shop">
          View all
        </Link>
      </div>
      <Load query={featured}>{(d) => <Cards items={d.items} />}</Load>
    </>
  );
}
export function Shop() {
  const [params, set] = useSearchParams(),
    categories = useData("/categories"),
    products = useData("/products?page_size=12&" + params);
  return (
    <>
      <h1>Shop all products</h1>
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
          maxLength={150}
          defaultValue={params.get("search") || ""}
        />
        <select
          aria-label="Category"
          name="category"
          key={categories.data?.length}
          defaultValue={params.get("category") || ""}
        >
          <option value="">All categories</option>
          {categories.data?.map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
        <button>Search</button>
        <Link to="/shop">Reset</Link>
      </form>
      {categories.error && (
        <button onClick={categories.reload}>Retry categories</button>
      )}
      <Load query={products}>
        {(d) => (
          <>
            <p>
              {d.total} {d.total === 1 ? "product" : "products"}
            </p>
            <Cards items={d.items} />
            <Pager data={d} />
          </>
        )}
      </Load>
    </>
  );
}
export function Detail() {
  const { id } = useParams(),
    product = useData("/products/" + id);
  return (
    <>
      <Link to="/shop">← All products</Link>
      <Load query={product}>
        {(p) => (
          <section className="pair panel">
            <Picture product={p} />
            <div className="stack">
              <small>{p.category}</small>
              <h1>{p.name}</h1>
              <small>SKU {p.sku}</small>
              <h2>{money(p.price)}</h2>
              <p>{p.description}</p>
              <p>{p.stock_quantity} available</p>
              <Buy p={p} />
            </div>
          </section>
        )}
      </Load>
    </>
  );
}
