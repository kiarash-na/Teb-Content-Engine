// QA stills for render_many jobs: node stills_many.mjs <jobs.json> <publicDir> <outDir> [fraction=0.5]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";
const [, , jobsPath, publicDir, outDir, frac = "0.5"] = process.argv;
const jobs = JSON.parse(fs.readFileSync(jobsPath, "utf8"));
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve(publicDir) });
for (const [i, j] of jobs.entries()) {
  const inputProps = { ...j.props, durationInFrames: j.frames };
  const composition = await selectComposition({ serveUrl, id: j.comp, inputProps });
  const frame = Math.min(j.frames - 1, Math.round(j.frames * Number(frac)));
  await renderStill({ composition, serveUrl, frame, inputProps, imageFormat: "png", output: path.join(outDir, `${String(i).padStart(2, "0")}_${j.comp}.png`) });
}
console.log("stills", jobs.length);
