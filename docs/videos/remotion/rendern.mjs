// Rendert ein vorbereitetes Video nach ../fertig/<name>.mp4
//   node rendern.mjs 03-strecke-anlegen
import { execFileSync } from "node:child_process";
const name = process.argv[2];
if (!name) throw new Error("Aufruf: node rendern.mjs <name>");
execFileSync("npx", ["remotion", "render", "src/index.ts", `video-${name}`, `../fertig/${name}.mp4`], { stdio: "inherit" });
