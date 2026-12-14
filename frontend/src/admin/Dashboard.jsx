import { Link } from "react-router-dom";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import { useData, money } from "../api";
import { Load, Badge, Empty } from "../UI";
function Chart({ title, data, sales, color }) {
  return (
    <section className="panel">
      <h3>{title}</h3>
      <ul className="sr-only" aria-label={title}>
        {data.map(({ name, value }) => (
          <li key={name}>
            {name}: {sales ? money(value) : value}
          </li>
        ))}
      </ul>
      {data.length ? (
        <ResponsiveContainer width="100%" height={220}>
          <BarChart
            data={data}
            margin={{ top: 24, right: 10, left: 0, bottom: 20 }}
          >
            <CartesianGrid vertical={false} stroke="#edf1f5" />
            <XAxis
              dataKey="name"
              tick={{ fontSize: 11 }}
              angle={-25}
              textAnchor="end"
              interval={0}
            />
            <YAxis
              allowDecimals={!!sales}
              width={48}
              tick={{ fontSize: 11 }}
              tickFormatter={(n) =>
                Intl.NumberFormat("en", { notation: "compact" }).format(n)
              }
            />
            <Tooltip
              formatter={(v) => [
                sales ? money(v) : v,
                sales ? "Demo revenue" : "Count",
              ]}
            />
            <Bar
              isAnimationActive={false}
              dataKey="value"
              fill={color}
              radius={[5, 5, 0, 0]}
              maxBarSize={42}
            />
          </BarChart>
        </ResponsiveContainer>
      ) : (
        <Empty>No orders yet</Empty>
      )}
    </section>
  );
}
export default function Dashboard() {
  const q = useData("/admin/overview"),
    recent = useData("/orders/admin/all?page_size=5");
  return (
    <>
      <div className="row between">
        <h1>Overview</h1>
        <button
          className="quiet"
          onClick={() => {
            q.reload();
            recent.reload();
          }}
        >
          Refresh
        </button>
      </div>
      <Load query={q}>
        {(d) => (
          <>
            <section className="grid4">
              {[
                ["Active products", d.products],
                ["Customers", d.customers],
                ["Orders", d.orders],
                ["Demo revenue", money(d.revenue)],
              ].map(([k, v]) => (
                <div key={k} className="panel">
                  <p>{k}</p>
                  <h2 className="mt-3 wrap-anywhere">{v}</h2>
                </div>
              ))}
            </section>
            <p>
              Revenue includes delivered orders only, grouped by order date
              (UTC). No payments collected.
            </p>
            <div className="grid3">
              <Chart
                title="Sales · 7 days"
                sales
                data={d.sales.map((x) => ({ ...x, value: Number(x.value) }))}
                color="#087866"
              />
              <Chart
                title="Orders by status"
                data={d.statuses}
                color="#4772b8"
              />
              <Chart
                title={"Inventory · " + d.units + " units"}
                data={d.inventory}
                color="#ad6b22"
              />
            </div>
            <div className="pair">
              <section className="panel stack">
                <h2>
                  Stock alerts · {d.inventory[0].value + d.inventory[1].value}
                </h2>
                <p>Up to 10 products with 5 or fewer units</p>
                {!d.alerts.length && <p>All stocked</p>}
                {d.alerts.map((p) => (
                  <Link
                    className="row between"
                    key={p.id}
                    to={"/admin/products?search=" + encodeURIComponent(p.name)}
                  >
                    {p.name}
                    <span className="badge pending">
                      {p.stock_quantity} left
                    </span>
                  </Link>
                ))}
              </section>
              <section className="panel stack">
                <h2>Recent orders</h2>
                <Load query={recent}>
                  {(r) =>
                    r.items.length ? (
                      r.items.map((o) => (
                        <Link
                          className="row between"
                          key={o.id}
                          to={"/admin/orders/" + o.id}
                        >
                          #{o.id}
                          <Badge value={o.status} />
                          {money(o.total_amount)}
                        </Link>
                      ))
                    ) : (
                      <p>No orders yet</p>
                    )
                  }
                </Load>
              </section>
            </div>
          </>
        )}
      </Load>
    </>
  );
}
