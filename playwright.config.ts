import { defineConfig } from "@playwright/test";

// The tests run their own backend and dashboard on their own database,
// so they can run beside `npm run dev` without touching its claims.
const API = "http://127.0.0.1:8001";
const DASHBOARD = "http://localhost:5174";

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  use: { baseURL: DASHBOARD },
  webServer: [
    {
      command:
        "uv run -m backend.reset && uv run -m uvicorn backend.main:app --port 8001",
      url: `${API}/api/health`,
      env: { UNDERCOVER_DB: "e2e/e2e.db" },
    },
    {
      command: "npx vite dashboard --port 5174 --strictPort",
      url: DASHBOARD,
      env: { API_URL: API },
    },
  ],
});
