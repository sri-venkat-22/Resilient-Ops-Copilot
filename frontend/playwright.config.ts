import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests",
  testMatch: "**/*.spec.ts",
  workers: 1,
  timeout: 120000,
  expect: { timeout: 15000 },
  use: {
    baseURL: "http://127.0.0.1:8176/console/",
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "cd .. && .venv/bin/python frontend/tests/server.py",
    url: "http://127.0.0.1:8176/console/",
    timeout: 40000,
  },
});
