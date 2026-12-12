import { useSearchParams } from "react-router-dom";
import { PackageOpen } from "lucide-react";
export function Load({ query, children }) {
  if (query.error)
    return (
      <div role="alert" className="panel">
        {query.error} <button onClick={query.reload}>Retry</button>
      </div>
    );
  return query.data ? (
    children(query.data)
  ) : (
    <div aria-label="Loading" role="status" className="grid3">
      {[1, 2, 3].map((i) => (
        <div className="skeleton motion-safe:animate-pulse" key={i} />
      ))}
    </div>
  );
}
export function Empty({ children }) {
  return (
    <div className="panel empty">
      <PackageOpen size={36} />
      {children}
    </div>
  );
}
export function Pager({ data }) {
  const [params, set] = useSearchParams();
  function go(n) {
    params.set("page", n);
    set(params);
  }
  return (
    data.total_pages > 1 && (
      <div className="row center">
        <button disabled={data.page <= 1} onClick={() => go(data.page - 1)}>
          Previous
        </button>
        {data.page} / {data.total_pages}
        <button
          disabled={data.page >= data.total_pages}
          onClick={() => go(data.page + 1)}
        >
          Next
        </button>
      </div>
    )
  );
}
export function Badge({ value }) {
  return <span className={"badge " + value}>{value}</span>;
}
export function Field({ label, ...props }) {
  return (
    <label>
      {label}
      <input required {...props} />
    </label>
  );
}
