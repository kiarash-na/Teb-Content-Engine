// Render many short compositions with one bundle: node render_many.mjs <jobs.json> <publicDir>
// jobs.json: [{ "comp": "LowerThird", "props": {...}, "frames": 300, "out": "/abs/path.mov", "alpha": true }]
// alpha jobs render ProRes 4444 with transparency (for ffmpeg overlay); others H.264 CRF 14.
import { bundle } from "@remotion/bundler";
import { renderMedia, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";

const [, , jobsPath, publicDir] = process.argv;
const jobs = JSON.parse(fs.readFileSync(jobsPath, "utf8"));
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve(publicDir) });
for (const j of jobs) {
  if (fs.existsSync(j.out) && !process.env.FORCE) { console.log("skip", path.basename(j.out)); continue; }
  const inputProps = { ...j.props, durationInFrames: j.frames };
  const composition = await selectComposition({ serveUrl, id: j.comp, inputProps });
  const opts = j.alpha
    ? { codec: "prores", proResProfile: "4444", pixelFormat: "yuva444p10le", imageFormat: "png" }
    : { codec: "h264", crf: 14, imageFormat: "jpeg", jpegQuality: 95 };
  await renderMedia({ composition, serveUrl, outputLocation: j.out, inputProps, concurrency: 3, muted: true, ...opts });
  console.log("rendered", path.basename(j.out));
}
