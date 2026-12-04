import React from "react";
import {
  AbsoluteFill, Html5Audio, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile,
  useCurrentFrame, useVideoConfig,
} from "remotion";
import { C, inter, mono } from "../lib/brand";
import { Background } from "../lib/Background";

type W = { text: string; start: number; end: number; speaker: string };
export type ReelProps = {
  format: "9x16" | "4x5";
  fps: number;
  clip: string;               // public/reels/<clip>.card.mp4 and .wav
  clipDuration: number;
  endCard: number;            // seconds after the clip
  hook: { text: string; style?: "gold" | "accent" }[];
  kicker: string;
  words: W[];
  shots: { speaker: string; start: number; end: number }[];
  speakers: Record<string, { name: string; role: string }>;
  emphasis: { word: string; t: number }[];   // hook word pulses when it is said
  end: { title: string[]; subtitle: string; cta: string; tag: string };
  logo: string;
};

const LAY = {
  "9x16": { kickY: 150, hookY: 225, hookH: 310, hookSize: 82, card: [90, 560, 900, 1200], cap: 68, capY: 0.66,
    pill: 33, logo: 64, endLogo: 380, endTitle: 120 },
  "4x5": { kickY: 48, hookY: 100, hookH: 210, hookSize: 60, card: [195, 330, 690, 920], cap: 54, capY: 0.7,
    pill: 24, logo: 48, endLogo: 300, endTitle: 100 },
} as const;

const pages = (words: W[]) => {
  const out: W[][] = [];
  let cur: W[] = [];
  words.forEach((w, i) => {
    const prev = words[i - 1];
    const chars = cur.reduce((n, x) => n + x.text.length + 1, 0);
    if (cur.length && (cur.length >= 3 || chars + w.text.length > 17 || w.speaker !== prev.speaker ||
        w.start - prev.end > 0.35 || /[.?!,]$/.test(prev.text))) { out.push(cur); cur = []; }
    cur.push(w);
  });
  if (cur.length) out.push(cur);
  return out;
};

export const Reel: React.FC<ReelProps> = (p) => {
  const f = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const t = f / fps;
  const L = LAY[p.format];
  const [cx, cy, cw, ch] = L.card;
  const clipF = Math.round(p.clipDuration * fps);
  const inEnd = f >= clipF;
  const out = interpolate(f, [clipF - 8, clipF + 4], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const intro = spring({ frame: f, fps, config: { damping: 18, stiffness: 140 }, from: 0.94, to: 1 });

  // captions: keep a page up until the next one starts if the gap is short (no flicker)
  const pg = pages(p.words);
  let page: W[] | undefined;
  for (let i = 0; i < pg.length; i++) {
    const a = pg[i][0].start - 0.04;
    const nextStart = i + 1 < pg.length ? pg[i + 1][0].start - 0.04 : 1e9;
    const z = Math.min(pg[i][pg[i].length - 1].end + 0.45, nextStart);
    if (t >= a && t < z) page = pg[i];
  }
  const shot = p.shots.find((s) => t >= s.start && t < s.end) ?? p.shots[p.shots.length - 1];
  const spk = p.speakers[shot.speaker];
  const shotF = Math.round(shot.start * fps);
  const pillIn = shotF === 0 ? 1 : spring({ frame: f - shotF, fps, config: { damping: 16, stiffness: 200 } });
  const emph = p.emphasis.reduce((m, e) => Math.max(m, Math.exp(-Math.max(0, t - e.t) * 3) * (t >= e.t ? 1 : 0)), 0);

  return (
    <AbsoluteFill style={{ backgroundColor: C.background, fontFamily: inter }}>
      <Background pulse={0.25 * emph} />
      {/* kicker */}
      <div style={{ position: "absolute", top: L.kickY, left: 0, width, display: "flex", justifyContent: "center",
        alignItems: "center", gap: 18, opacity: out }}>
        <Img src={staticFile(p.logo)} style={{ height: L.logo }} />
        <span style={{ fontFamily: mono, fontWeight: 700, fontSize: L.pill * 0.9, letterSpacing: "0.12em",
          color: C["text-soft"] }}>{p.kicker}</span>
      </div>
      {/* hook */}
      <div style={{ position: "absolute", top: L.hookY, left: 60, width: width - 120, height: L.hookH, display: "flex",
        alignItems: "center", justifyContent: "center", opacity: out, transform: `scale(${intro})` }}>
       <div style={{ textAlign: "center", textWrap: "balance", lineHeight: 1.08 }}>
        {p.hook.map((h, i) => {
          const isE = p.emphasis.some((e) => e.word === h.text);
          return (
            <span key={i} style={{ fontFamily: h.style === "gold" ? mono : inter, fontWeight: h.style === "accent" ? 800 : 900,
              fontStyle: h.style === "accent" ? "italic" : "normal", fontSize: L.hookSize * (h.style === "gold" ? 1.12 : 1),
              letterSpacing: h.style === "gold" ? "-0.05em" : "-0.035em", lineHeight: 1.08,
              color: h.style === "gold" ? C.highlight : h.style === "accent" ? C.accent : C.text,
              display: "inline-block", transform: `scale(${isE ? 1 + 0.12 * emph : 1})`,
              textShadow: h.style === "gold" ? `0 0 ${30 + 40 * emph}px ${C.highlight}66` : "none",
              marginRight: i < p.hook.length - 1 ? `${L.hookSize * 0.24}px` : 0 }}>{h.text}</span>
          );
        })}
       </div>
      </div>
      {/* video card */}
      {!inEnd && (
        <div style={{ position: "absolute", left: cx, top: cy, width: cw, height: ch, borderRadius: 36, overflow: "hidden",
          opacity: out, transform: `scale(${0.96 + 0.04 * out})`,
          boxShadow: `0 30px 80px #00000099, 0 0 0 2px ${C.primary}66, 0 0 70px ${C.accent}1F` }}>
          <OffthreadVideo src={staticFile(`reels/${p.clip}.card.mp4`)} muted
            style={{ width: "100%", height: "100%", objectFit: "cover" }} />
          <div style={{ position: "absolute", inset: 0,
            background: "linear-gradient(180deg, #07111E99 0%, transparent 16%, transparent 50%, #07111EE6 100%)" }} />
          {/* speaker pill */}
          <div style={{ position: "absolute", left: 28, top: 26, display: "flex", alignItems: "center", gap: 12,
            padding: `${L.pill * 0.38}px ${L.pill * 0.7}px`, borderRadius: 999, background: "#07111ECC",
            border: `1.5px solid ${C.accent}55`, transform: `translateX(${(1 - pillIn) * -30}px)`, opacity: pillIn }}>
            <div style={{ width: L.pill * 0.36, height: L.pill * 0.36, borderRadius: 99, background: C.accent,
              boxShadow: `0 0 12px ${C.accent}` }} />
            <span style={{ fontWeight: 800, fontSize: L.pill, color: C.text, letterSpacing: "-0.01em" }}>{spk.name}</span>
            <span style={{ fontWeight: 600, fontSize: L.pill * 0.82, color: C["text-soft"] }}>{spk.role}</span>
          </div>
          {/* captions */}
          {page && (
            <div style={{ position: "absolute", left: 30, right: 30, top: ch * L.capY, display: "flex", flexWrap: "wrap",
              justifyContent: "center", gap: `0 ${L.cap * 0.28}px` }}>
              {page.map((w, i) => {
                const active = t >= w.start - 0.03 && t <= w.end + 0.06;
                const said = t > w.end;
                const pop = spring({ frame: f - Math.round(w.start * fps), fps, config: { damping: 12, stiffness: 260 } });
                return (
                  <span key={i} style={{ fontWeight: 900, fontSize: L.cap, letterSpacing: "-0.025em", lineHeight: 1.1,
                    color: active ? C.highlight : C.text, opacity: active || said ? 1 : 0.55,
                    transform: `scale(${active ? 1 + 0.08 * pop : 1})`, display: "inline-block",
                    textShadow: "0 4px 22px #000000E6, 0 0 2px #000" }}>{w.text}</span>
                );
              })}
            </div>
          )}
          {/* progress */}
          <div style={{ position: "absolute", left: 0, bottom: 0, height: 6, width: `${(100 * f) / clipF}%`,
            background: `linear-gradient(90deg, ${C.primary}, ${C.accent})` }} />
        </div>
      )}
      <Sequence from={0} durationInFrames={clipF + 2} layout="none">
        <Html5Audio src={staticFile(`reels/${p.clip}.wav`)} />
      </Sequence>
      {/* end card */}
      {f >= clipF - 4 && <EndCard p={p} from={clipF - 4} />}
    </AbsoluteFill>
  );
};

const EndCard: React.FC<{ p: ReelProps; from: number }> = ({ p, from }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = LAY[p.format];
  const sp = (d: number) => spring({ frame: f - from - d, fps, config: { damping: 16, stiffness: 150 } });
  return (
    <AbsoluteFill style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
      textAlign: "center", padding: 80 }}>
      <Img src={staticFile(p.logo)} style={{ width: L.endLogo, opacity: sp(0), transform: `scale(${0.85 + 0.15 * sp(0)})` }} />
      <div style={{ marginTop: 40, fontWeight: 900, fontSize: L.endTitle, lineHeight: 1, letterSpacing: "-0.045em" }}>
        {p.end.title.map((part, i) => (
          <span key={i} style={{ color: part.startsWith("*") ? C.accent : C.text, fontStyle: part.startsWith("*") ? "italic" : "normal",
            opacity: sp(4 + i * 3), display: "inline-block", transform: `translateY(${(1 - sp(4 + i * 3)) * 30}px)`,
            marginRight: "0.22em" }}>{part.replace(/\*/g, "")}</span>
        ))}
      </div>
      <div style={{ marginTop: 30, fontWeight: 600, fontSize: L.endTitle * 0.32, color: C["text-soft"], opacity: sp(12) }}>{p.end.subtitle}</div>
      <div style={{ marginTop: 36, padding: "18px 34px", borderRadius: 999, border: `2px solid ${C.accent}88`,
        fontWeight: 800, fontSize: L.endTitle * 0.28, color: C.text, opacity: sp(16), background: `${C.surface}CC` }}>{p.end.cta}</div>
      <div style={{ marginTop: 24, fontFamily: mono, fontWeight: 700, fontSize: L.endTitle * 0.2, color: C["brand-lime"],
        opacity: sp(20) }}>{p.end.tag}</div>
    </AbsoluteFill>
  );
};
