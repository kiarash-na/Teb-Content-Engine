// Beat-grid helpers: scenes are written in beat indices; this turns them into frames.
export type Grid = { beats: number[]; downbeats: number[] };
export const tAt = (g: Grid, b: number) => {
  const i = Math.floor(b);
  const f = b - i;
  const t0 = g.beats[Math.min(i, g.beats.length - 1)];
  const t1 = g.beats[Math.min(i + 1, g.beats.length - 1)] ?? t0 + 0.66;
  return t0 + (t1 - t0) * f;
};
export const fAt = (g: Grid, b: number, fps: number) => Math.round(tAt(g, b) * fps);
// 1 right after each downbeat, decaying: drives grid/glow pulses
export const pulse = (g: Grid, t: number, decay = 5) => {
  let last = -999;
  for (const d of g.downbeats) if (d <= t) last = d;
  return Math.exp(-(t - last) * decay);
};
