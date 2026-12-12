import { NavLink, Link, Outlet, Navigate, useLocation } from "react-router-dom";
import { useState } from "react";
import {
  Boxes,
  ShoppingBag,
  Menu,
  LayoutDashboard,
  Package,
  Truck,
  History,
  LogOut,
} from "lucide-react";
import { useSession, useCart } from "./context";
function Brand({ to = "/" }) {
  return (
    <Link className="brand" to={to}>
      <Boxes />
      SmartCommerce
    </Link>
  );
}
export function Guard({ admin = false }) {
  const { user } = useSession(),
    location = useLocation();
  if (!user)
    return (
      <Navigate
        replace
        to={admin ? "/admin/login" : "/login"}
        state={{ from: location.pathname + location.search }}
      />
    );
  return (user.role === "admin") === admin ? (
    <Outlet />
  ) : (
    <Navigate replace to={admin ? "/" : "/admin"} />
  );
}
export function Store() {
  const { user, logout } = useSession(),
    { count } = useCart();
  return (
    <>
      <header>
        <nav className="wrap row">
          <Brand />
          <NavLink to="/shop">Shop</NavLink>
          {user?.role === "admin" ? (
            <Link to="/admin">Dashboard</Link>
          ) : (
            <>
              {user ? (
                <>
                  <NavLink to="/orders">Orders</NavLink>
                  <NavLink to="/profile">Profile</NavLink>
                </>
              ) : (
                <NavLink to="/login">Sign in</NavLink>
              )}
              <Link className="btn" to="/cart">
                <ShoppingBag size={17} />
                Cart ({count})
              </Link>
            </>
          )}
          {user && (
            <button aria-label="Sign out" className="quiet" onClick={logout}>
              <LogOut size={18} />
            </button>
          )}
        </nav>
      </header>
      <main className="wrap">
        <Outlet />
      </main>
      <footer className="wrap row">
        <Brand />
        <span>Demo store · No payments</span>
        <Link to="/admin/login">Admin sign in</Link>
      </footer>
    </>
  );
}
export function Admin() {
  const [mini, toggle] = useState(false),
    { logout } = useSession();
  return (
    <div className={"console " + (mini ? "mini" : "")}>
      <aside>
        <button
          aria-label="Toggle sidebar"
          aria-expanded={!mini}
          onClick={() => toggle(!mini)}
        >
          <Menu />
        </button>
        {!mini && <Brand to="/admin" />}
        {[
          ["", "Overview", LayoutDashboard],
          ["products", "Products", Package],
          ["orders", "Orders", Truck],
          ["logs", "Inventory logs", History],
        ].map(([path, name, Icon]) => (
          <NavLink
            end
            key={name}
            aria-label={name}
            to={"/admin" + (path ? "/" + path : "")}
          >
            <Icon size={20} />
            {!mini && name}
          </NavLink>
        ))}
        <button aria-label="Sign out" onClick={logout}>
          <LogOut size={20} />
          {!mini && "Sign out"}
        </button>
      </aside>
      <main>
        <small>ADMIN WORKSPACE</small>
        <Outlet />
      </main>
    </div>
  );
}
