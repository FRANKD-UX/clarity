import { defineConfig } from '@playwright/test'

const port = Number(process.env.CLARITY_E2E_PORT ?? 8765)
const baseURL = `http://127.0.0.1:${port}`
const python = process.env.CLARITY_TEST_PYTHON ?? '../.venv/bin/python'

export default defineConfig({
  testDir: './e2e', workers: 1, fullyParallel: false,
  timeout: 90_000, expect: { timeout: 10_000 },
  use: {
    baseURL, browserName: 'chromium', colorScheme: 'light', viewport: { width: 1440, height: 900 },
    actionTimeout: 8000, navigationTimeout: 15000,
    launchOptions: process.env.CLARITY_BROWSER ? { executablePath: process.env.CLARITY_BROWSER } : {},
    screenshot: 'only-on-failure', trace: 'retain-on-failure',
  },
  webServer: {
    command: `cd ../backend && ${python} -m tests.browser_server`,
    url: `${baseURL}/api/health`, timeout: 30_000, reuseExistingServer: false,
  },
})
