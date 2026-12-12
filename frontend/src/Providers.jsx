import { useEffect, useState, useRef, useCallback } from "react";
import { api } from "./api";
import { Session, Basket, Notices, useSession } from "./context";

function CartProvider({ children }) {
  const { user } = useSession();
  const key = "sc.cart." + (user?.id || "guest");
  const [items, set] = useState(() =>
    JSON.parse(localStorage.getItem(key) || "[]"),
  );
  function save(next) {
    localStorage.setItem(key, JSON.stringify(next));
    set(next);
  }
  function change(p, n) {
    const rest = items.filter((i) => i.id !== p.id);
    save(
      n > 0
        ? [
            ...rest,
            {
              id: p.id,
              name: p.name,
              price: p.price,
              image_url: p.image_url,
              stock_quantity: p.stock_quantity,
              quantity: n,
            },
          ]
        : rest,
    );
  }
  return (
    <Basket.Provider
      value={{
        items,
        change,
        clear: () => save([]),
        count: items.reduce((a, i) => a + i.quantity, 0),
      }}
    >
      {children}
    </Basket.Provider>
  );
}
export default function Providers({ children }) {
  const [user, set] = useState(null),
    [note, notify] = useState(""),
    timer = useRef();
  useEffect(() => {
    if (note) {
      const t = setTimeout(() => notify(""), 4500);
      return () => clearTimeout(t);
    }
  }, [note]);
  const logout = useCallback(() => {
    clearTimeout(timer.current);
    delete api.defaults.headers.common.Authorization;
    set(null);
  }, []);
  useEffect(() => {
    const id = api.interceptors.response.use(
      (r) => r,
      (e) => {
        if (
          e.response?.status === 401 &&
          e.config.headers.Authorization &&
          e.config.headers.Authorization ===
            api.defaults.headers.common.Authorization
        ) {
          logout();
          notify("Session expired. Please sign in again.");
        }
        return Promise.reject(e);
      },
    );
    return () => api.interceptors.response.eject(id);
  }, [logout]);
  async function login(email, password, admin) {
    const { data } = await api.post(
      "/auth/login",
      new URLSearchParams({ username: email, password }),
    );
    const Authorization = "Bearer " + data.access_token;
    const { data: profile } = await api.get("/auth/me", {
      headers: { Authorization },
    });
    if ((profile.role === "admin") !== admin)
      throw Error("Use the " + profile.role + " sign-in page.");
    if (!admin) {
      const guest = JSON.parse(localStorage.getItem("sc.cart.guest") || "[]"),
        key = "sc.cart." + profile.id;
      const own = JSON.parse(localStorage.getItem(key) || "[]");
      for (const p of guest) {
        const existing = own.find((i) => i.id === p.id);
        if (existing) existing.quantity += p.quantity;
        else own.push(p);
      }
      localStorage.setItem(key, JSON.stringify(own));
      localStorage.removeItem("sc.cart.guest");
    }
    api.defaults.headers.common.Authorization = Authorization;
    set(profile);
    const { exp } = JSON.parse(
      atob(
        data.access_token
          .split(".")[1]
          .replaceAll("-", "+")
          .replaceAll("_", "/"),
      ),
    );
    timer.current = setTimeout(
      () => {
        logout();
        notify("Session expired. Please sign in again.");
      },
      exp * 1000 - Date.now(),
    );
  }
  return (
    <Notices.Provider value={notify}>
      <Session.Provider value={{ user, login, logout }}>
        <CartProvider key={user?.id || 0}>{children}</CartProvider>
      </Session.Provider>
      <div role="status" className={note ? "toast" : ""}>
        {note}
      </div>
    </Notices.Provider>
  );
}
