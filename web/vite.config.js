import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Proxy backend routes so the browser stays same-origin with FastAPI and the
// Vocal Bridge key never reaches the client.
const backend = "http://localhost:8000";
const proxy = Object.fromEntries(
  ["/api", "/claims", "/users", "/documents", "/webhooks", "/health"].map((p) => [
    p,
    { target: backend, changeOrigin: true },
  ])
);

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy },
});
