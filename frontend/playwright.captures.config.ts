import base from "./playwright.config";

/** Captures du guide utilisateur : `npm run captures`. */
const config = {
  ...base,
  testMatch: "captures.ts",
  reporter: "list",
  projects: base.projects!.filter((project) => project.name === "chrome"),
};
export default config;
