import axios from "axios";
import { useState, useEffect } from "react";
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1",
  timeout: import.meta.env.MODE === "vercel" ? 90000 : 30000,
});
export function message(e) {
  const d = e.response?.data?.detail;
  return Array.isArray(d)
    ? d.map((x) => x.msg).join(", ")
    : d || "Connection interrupted. Please retry.";
}
export function useData(path) {
  const [state, set] = useState({}),
    [version, bump] = useState(0);
  useEffect(() => {
    if (!path) return;
    const c = new AbortController();
    api
      .get(path, { signal: c.signal })
      .then((r) => set({ path, version, data: r.data }))
      .catch((e) => {
        if (!c.signal.aborted) set({ path, version, error: message(e) });
      });
    return () => c.abort();
  }, [path, version]);
  return {
    ...(state.path === path && state.version === version ? state : {}),
    reload: () => bump((x) => x + 1),
  };
}
export const money = (n) =>
  Number(n).toLocaleString("en-IN", { style: "currency", currency: "INR" });
export const steps = ["pending", "confirmed", "shipped", "delivered"];
export const statuses = [...steps, "cancelled"];
