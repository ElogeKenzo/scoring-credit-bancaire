import next from "eslint-config-next/core-web-vitals";
import typescript from "eslint-config-next/typescript";
import prettier from "eslint-config-prettier/flat";

const config = [
  { ignores: [".next/**", "coverage/**", "playwright-report/**", "next-env.d.ts"] },
  ...next,
  ...typescript,
  prettier,
];
export default config;
