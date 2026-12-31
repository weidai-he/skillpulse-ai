import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  testMatch: "**/*.spec.ts",
  timeout: 120000,
  expect: { timeout: 20000 },
  workers: 1,
  use: {
    baseURL: process.env.SKILLPULSE_WEB_URL || "http://127.0.0.1:3100",
    channel: process.env.PW_CHANNEL || undefined,
  },
  webServer: process.env.SKILLPULSE_WEB_URL
    ? undefined
    : [
        {
          command:
            "uv run --locked alembic upgrade head && uv run --locked python -m skillpulse.db.seed && uv run --locked uvicorn skillpulse.api.main:app --host 127.0.0.1 --port 8100",
          cwd: "..",
          env: { SKILLPULSE_DATABASE_URL: "sqlite:///smoke.sqlite" },
          url: "http://127.0.0.1:8100/api/v1/ready",
          timeout: 120000,
        },
        {
          command: process.env.PW_STANDALONE
            ? "node .next/standalone/server.js"
            : "npm run dev -- --hostname 127.0.0.1 --port 3100",
          env: {
            HOSTNAME: "127.0.0.1",
            PORT: "3100",
            API_ORIGIN: "http://127.0.0.1:8100",
            NEXT_TELEMETRY_DISABLED: "1",
          },
          url: "http://127.0.0.1:3100",
          timeout: 180000,
        },
      ],
});
