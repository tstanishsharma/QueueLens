import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const target = env.VITE_API_PROXY || "http://127.0.0.1:8000";
  return {
    plugins: [react()],
    base: "/dashboard/",
    resolve: { alias: { "@": path.resolve(__dirname, "src") } },
    build: {
      outDir: "../src/queuelens/web/dashboard",
      emptyOutDir: true,
      rollupOptions: {
        output: {
          manualChunks: {
            charts: ["recharts"],
            primitives: [
              "@radix-ui/react-dialog",
              "@radix-ui/react-dropdown-menu",
              "@radix-ui/react-popover",
              "@radix-ui/react-select",
              "@radix-ui/react-tooltip",
            ],
          },
        },
      },
    },
    server: {
      proxy: Object.fromEntries(
        ["/v1", "/tools", "/docs", "/openapi.json", "/health"].map((route) => [
          route,
          { target, changeOrigin: true },
        ]),
      ),
    },
  };
});
