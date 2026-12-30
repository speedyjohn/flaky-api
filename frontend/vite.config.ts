import { defineConfig } from "vite";

export default defineConfig({
  build: { target: "es2022" },
  server: {
    proxy: { "/api": "http://127.0.0.1:8000" },
    // A test reads the Python client from the backend.
    fs: { allow: [".."] },
  },
});
