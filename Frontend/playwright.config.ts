import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: 1,
  reporter: "html",
  timeout: 30_000,
  expect: { timeout: 10_000 },

  use: {
    baseURL: "http://localhost:3000",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    locale: "vi-VN",
  },

  projects: [
    {
      name: "desktop",
      use: { ...devices["Desktop Chrome"] },
    },
    {
      name: "tablet",
      use: { ...devices["iPad (gen 7)"] },
      grep: /@responsive/,
    },
    {
      name: "mobile-ios",
      use: { ...devices["iPhone 13"] },
      grep: /@responsive/,
    },
    {
      name: "mobile-android",
      use: { ...devices["Pixel 5"] },
      grep: /@responsive/,
    },
  ],
});
