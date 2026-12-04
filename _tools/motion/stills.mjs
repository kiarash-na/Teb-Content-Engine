// Render QA stills: node stills.mjs <props.json> <publicDir> <outPrefix> <frame> [frame ...]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";
const [, , propsPath, publicDir, outPrefix, ...frames] = process.argv;
const inputProps = JSON.parse(fs.readFileSync(propsPath, "utf8"));
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve(publicDir) });
const composition = await selectComposition({ serveUrl, id: process.env.COMP ?? "Trailer", inputProps });
for (const f of frames) {
  await renderStill({ composition, serveUrl, output: `${outPrefix}-${f}.png`, frame: Number(f), inputProps });
  console.log("still", f);
}
