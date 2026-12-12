import { existsSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "../..");

// The team keeps one .env at the repo root. Take only the public web settings from it, never the API keys.
const envFile = resolve(root, ".env");
if (existsSync(envFile)) {
  for (const [, name, value] of readFileSync(envFile, "utf8").matchAll(/^(NEXT_PUBLIC_\w+)=(.*)$/gm)) {
    process.env[name] ??= value.trim();
  }
}

export default {
  // A separate folder lets a test build run next to the dev server.
  distDir: process.env.HYPEUP_NEXT_DIST ?? ".next",
  // The dev badge would cover "Switch account" on stage.
  devIndicators: false,
  outputFileTracingRoot: root,
  // contracts/ sits outside this app and exports runtime values (TAGS, RULE_KEYS).
  experimental: { externalDir: true, optimizePackageImports: ["@phosphor-icons/react"] },
};
