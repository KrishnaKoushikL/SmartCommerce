import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

const headers = {
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
  "Content-Security-Policy":
    "frame-ancestors 'none'; object-src 'none'; base-uri 'self'",
};

export default defineConfig(({ mode }) => {
  if (
    mode === "vercel" &&
    !/^https:\/\/[a-z0-9][a-z0-9-]*\.onrender\.com\/api\/v1$/.test(
      process.env.VITE_API_URL || "",
    )
  ) {
    throw new Error(
      "VITE_API_URL must specify the HTTPS Render API ending in /api/v1",
    );
  }
  return {
    server: { headers },
    preview: { headers },
    plugins: [react(), tailwindcss()],
  };
});
