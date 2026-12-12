// Builds the whole public site into dist-site/: the landing page at the root and the
// app under /app. Used by the frontend Docker image and the AWS deploy scripts.
import { execSync } from "node:child_process";
import { cpSync, rmSync } from "node:fs";
import { fileURLToPath } from "node:url";

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const run = (cmd, env = {}) => execSync(cmd, { cwd: here(".."), stdio: "inherit", env: { ...process.env, ...env } });

run("npm run build");
// Same origin, so the landing page's sign-in and sign-up links are plain paths.
run("npm run build:landing", { VITE_APP_URL: process.env.VITE_APP_URL || "/app" });

const out = here("../dist-site");
rmSync(out, { recursive: true, force: true });
cpSync(here("../dist-landing"), out, { recursive: true });
cpSync(here("../dist"), `${out}/app`, { recursive: true });
console.log("site ready in dist-site/ (landing at /, app at /app/)");
