import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
import Providers from "./Providers";
import { Store, Admin, Guard } from "./Layouts";
import Auth from "./Auth";
import { Home, Shop, Detail } from "./Storefront";
import { Cart, OrderList, OrderDetail, Profile } from "./Orders";
import { lazy, Suspense } from "react";
const Dashboard = lazy(() => import("./admin/Dashboard"));
import { Products, Logs } from "./admin/Management";
export default function App() {
  return (
    <Providers>
      <BrowserRouter>
        <Routes>
          <Route element={<Store />}>
            <Route index element={<Home />} />
            <Route path="shop" element={<Shop />} />
            <Route path="products/:id" element={<Detail />} />
            <Route path="login" element={<Auth />} />
            <Route path="register" element={<Auth register />} />
            <Route path="admin/login" element={<Auth admin />} />
            <Route path="cart" element={<Cart />} />
            <Route element={<Guard />}>
              <Route path="checkout" element={<Cart checkout />} />
              <Route path="orders" element={<OrderList />} />
              <Route path="orders/:id" element={<OrderDetail />} />
              <Route path="profile" element={<Profile />} />
            </Route>
            <Route
              path="*"
              element={<Link to="/">Page unavailable · Return home</Link>}
            />
          </Route>
          <Route element={<Guard admin />}>
            <Route path="admin" element={<Admin />}>
              <Route
                index
                element={
                  <Suspense fallback={<p>Loading overview…</p>}>
                    <Dashboard />
                  </Suspense>
                }
              />
              <Route path="products" element={<Products />} />
              <Route path="logs" element={<Logs />} />
              <Route path="orders" element={<OrderList admin />} />
              <Route path="orders/:id" element={<OrderDetail admin />} />
            </Route>
          </Route>
        </Routes>
      </BrowserRouter>
    </Providers>
  );
}
