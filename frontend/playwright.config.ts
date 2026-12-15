import { defineConfig, devices } from "@playwright/test";

const API_PORT = 8010;
const WEB_PORT = 3010;
const python = process.env.PYTHON ?? "python";

/** Application construite (`npm run build` avec BACKEND_URL=http://127.0.0.1:8010), base neuve. */
export default defineConfig({
  testDir: "e2e",
  // Une seule base partagée : les scénarios se suivent.
  workers: 1,
  forbidOnly: !!process.env.CI,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: `http://localhost:${WEB_PORT}`,
    locale: "fr-FR",
    timezoneId: "Africa/Douala",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "chrome", use: { ...devices["Desktop Chrome"], channel: "chrome" } },
    { name: "edge", use: { ...devices["Desktop Edge"], channel: "msedge" } },
    {
      name: "firefox",
      use: {
        ...devices["Desktop Firefox"],
        // Le serveur n'écoute qu'en IPv4 : Firefox essayait parfois ::1 (connexion refusée).
        launchOptions: { firefoxUserPrefs: { "network.dns.disableIPv6": true } },
      },
    },
    { name: "mobile", use: { ...devices["Pixel 7"], channel: "chrome" } },
  ],
  webServer: [
    {
      command: `${python} e2e/serveur.py ${API_PORT}`,
      url: `http://127.0.0.1:${API_PORT}/api/v1/sante`,
      timeout: 120_000,
    },
    {
      command: "npm start",
      url: `http://127.0.0.1:${WEB_PORT}/connexion`,
      env: { PORT: String(WEB_PORT), HOSTNAME: "127.0.0.1" },
    },
  ],
});
