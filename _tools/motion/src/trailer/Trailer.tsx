import React from "react";
import {
  AbsoluteFill, Easing, Html5Audio, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile,
  useCurrentFrame, useVideoConfig,
} from "remotion";
import { C, inter, mono } from "../lib/brand";
import { Background as Backdrop } from "../lib/Background";
import { fAt, Grid, pulse, tAt } from "../lib/beat";

export type Word = { text: string; start: number; end: number };
type KWord = { b: number; text: string; style?: "gold" | "accent" | "huge" | "dim"; br?: boolean };
export type Scene =
  | { type: "kinetic"; b0: number; b1: number; words: KWord[] }
  | { type: "bite"; b0: number; b1: number; clip: string; duration: number; words: Word[];
      headline?: { b: number; text: string; sub?: string; style?: "gold" | "accent" };
      speaker?: { name: string; role: string } }
  | { type: "numbers"; b0: number; b1: number; title?: string;
      items: { b: number; value: number; prefix?: string; suffix?: string; decimals?: number; label: string; source?: string }[] }
  | { type: "end"; b0: number; b1: number; title: string[]; subtitle: string; cta: string; tag?: string };

export type TrailerProps = {
  format: "9x16" | "4x5" | "16x9";
  fps: number;
  duration: number;
  music: { src: string; from: number; solo: number; under: number; fadeOut: number };
  beats: number[];
  downbeats: number[];
  flashBeats: number[];
  scenes: Scene[];
  logo: string;
};

const LAYOUT = {
  "9x16": { W: 1080, H: 1920, textSize: 128, textBox: [90, 300, 900, 1150],
    card: [140, 540, 800, 1066], head: [90, 290, 900, 230], headSize: 200, capSize: 60,
    numSize: 220, endLogo: 420, endTitle: 128 },
  "4x5": { W: 1080, H: 1350, textSize: 112, textBox: [80, 120, 920, 1100],
    card: [270, 300, 540, 720], head: [60, 70, 960, 210], headSize: 170, capSize: 50,
    numSize: 190, endLogo: 330, endTitle: 108 },
  "16x9": { W: 1920, H: 1080, textSize: 120, textBox: [160, 140, 1600, 800],
    card: [150, 90, 660, 880], head: [900, 250, 900, 300], headSize: 230, capSize: 52,
    numSize: 210, endLogo: 360, endTitle: 120 },
} as const;

const wordColor = (s?: KWord["style"]) =>
  s === "gold" ? C.highlight : s === "accent" ? C.accent : s === "dim" ? C["text-soft"] : C.text;

const Background: React.FC<{ g: Grid }> = ({ g }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return <Backdrop pulse={pulse(g, f / fps, 4)} />;
};

const Flash: React.FC<{ frames: number[] }> = ({ frames }) => {
  const f = useCurrentFrame();
  let o = 0;
  for (const s of frames) if (f >= s && f < s + 8) o = Math.max(o, 0.45 * (1 - (f - s) / 8));
  return <AbsoluteFill style={{ background: C.accent, opacity: o, mixBlendMode: "screen" }} />;
};

const Kinetic: React.FC<{ s: Extract<Scene, { type: "kinetic" }>; g: Grid; lay: (typeof LAYOUT)[keyof typeof LAYOUT] }> = ({ s, g, lay }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const start = fAt(g, s.b0, fps);
  const end = fAt(g, s.b1, fps);
  const [x, y, w, h] = lay.textBox;
  const out = interpolate(f, [end - 5, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const rows: KWord[][] = [[]];
  s.words.forEach((wd) => { if (wd.br && rows[rows.length - 1].length) rows.push([]); rows[rows.length - 1].push(wd); });
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, display: "flex", flexDirection: "column",
      justifyContent: "center", alignItems: "center", gap: lay.textSize * 0.12, opacity: out }}>
      {rows.map((row, ri) => (
        <div key={ri} style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: `0 ${lay.textSize * 0.28}px` }}>
          {row.map((wd, i) => {
            const wf = fAt(g, wd.b, fps) - start;
            const sp = spring({ frame: f - start - wf, fps, config: { damping: 13, stiffness: 180, mass: 0.6 } });
            const huge = wd.style === "huge" || wd.style === "gold";
            return (
              <span key={i} style={{
                fontFamily: wd.style === "gold" ? mono : inter,
                fontWeight: wd.style === "accent" ? 800 : 900,
                fontStyle: wd.style === "accent" ? "italic" : "normal",
                fontSize: lay.textSize * (huge ? 1.7 : 1),
                letterSpacing: "-0.04em", lineHeight: 1.02, color: wordColor(wd.style),
                opacity: f - start < wf ? 0 : Math.min(1, sp * 1.4),
                transform: `translateY(${(1 - sp) * 40}px) scale(${0.7 + 0.3 * sp})`,
                display: "inline-block",
                textShadow: wd.style === "gold" ? `0 0 40px ${C.highlight}55` : "none",
              }}>{wd.text}</span>
            );
          })}
        </div>
      ))}
    </div>
  );
};

const pages = (words: Word[]) => {
  const out: Word[][] = [];
  let cur: Word[] = [];
  words.forEach((w, i) => {
    const gap = i > 0 ? w.start - words[i - 1].end : 0;
    if (cur.length && (cur.length >= 3 || gap > 0.35 || /[.?!,]$/.test(cur[cur.length - 1].text))) { out.push(cur); cur = []; }
    cur.push(w);
  });
  if (cur.length) out.push(cur);
  return out;
};

const Bite: React.FC<{ s: Extract<Scene, { type: "bite" }>; g: Grid; lay: (typeof LAYOUT)[keyof typeof LAYOUT] }> = ({ s, g, lay }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const start = fAt(g, s.b0, fps);
  const end = fAt(g, s.b1, fps);
  const t = (f - start) / fps;
  const [cx, cy, cw, ch] = lay.card;
  const enter = spring({ frame: f - start, fps, config: { damping: 15, stiffness: 160 } });
  const exit = interpolate(f, [end - 6, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const pg = pages(s.words.map((w) => ({ ...w, text: w.text.replace(/^\$(\d+),?$/, "$$$1") })));
  const page = pg.find((p) => t >= p[0].start - 0.05 && t <= p[p.length - 1].end + 0.25);
  const hb = s.headline ? fAt(g, s.headline.b, fps) : 0;
  const hs = spring({ frame: f - hb, fps, config: { damping: 10, stiffness: 220, mass: 0.7 } });
  const [hx, hy, hw, hh] = lay.head;
  return (
    <AbsoluteFill style={{ opacity: exit }}>
      <div style={{ position: "absolute", left: cx, top: cy, width: cw, height: ch, borderRadius: 40, overflow: "hidden",
        transform: `scale(${0.9 + 0.1 * enter}) translateY(${(1 - enter) * 60}px)`, opacity: enter,
        boxShadow: `0 30px 80px #00000099, 0 0 0 2px ${C.primary}55, 0 0 60px ${C.accent}22` }}>
        {/* the clip's own clock starts with the card (outside a Sequence it would start at frame 0 and sit on its last frame) */}
        <Sequence from={start} layout="none">
          <OffthreadVideo src={staticFile(`clips/${s.clip}.mp4`)} muted
            style={{ width: "100%", height: "100%", objectFit: "cover" }} />
        </Sequence>
        <div style={{ position: "absolute", inset: 0, background: "linear-gradient(180deg, transparent 55%, #07111ECC 100%)" }} />
        {page && (
          <div style={{ position: "absolute", left: 30, right: 30, bottom: ch * 0.07, display: "flex", flexWrap: "wrap",
            justifyContent: "center", gap: `0 ${lay.capSize * 0.3}px` }}>
            {page.map((w, i) => {
              const active = t >= w.start - 0.03 && t <= w.end + 0.08;
              return (
                <span key={i} style={{ fontFamily: inter, fontWeight: 900, fontSize: lay.capSize, letterSpacing: "-0.02em",
                  color: active ? C.highlight : C.text, transform: `scale(${active ? 1.08 : 1})`, display: "inline-block",
                  textShadow: "0 4px 18px #000000CC" }}>{w.text}</span>
              );
            })}
          </div>
        )}
      </div>
      {/* 16:9 only: who is speaking fills the space right of the card (vertical formats centre the card) */}
      {lay.W > lay.H && s.speaker && (
        <div style={{ position: "absolute", left: hx, top: cy + ch - 170, width: hw, display: "flex", alignItems: "stretch", gap: 22,
          opacity: enter, transform: `translateX(${(1 - enter) * 40}px)` }}>
          <div style={{ width: 6, borderRadius: 6, background: `linear-gradient(180deg, ${C.accent}, ${C.primary})`,
            boxShadow: `0 0 18px ${C.accent}88` }} />
          <div>
            <div style={{ fontFamily: inter, fontWeight: 800, fontSize: 64, letterSpacing: "-0.025em", color: C.text, lineHeight: 1.05 }}>{s.speaker.name}</div>
            <div style={{ marginTop: 8, fontFamily: inter, fontWeight: 600, fontSize: 32, color: C["text-soft"] }}>{s.speaker.role}</div>
          </div>
        </div>
      )}
      {s.headline && f >= hb && (
        <div style={{ position: "absolute", left: hx, top: hy, width: hw, height: hh, display: "flex", flexDirection: "column",
          alignItems: lay.W > lay.H ? "flex-start" : "center", justifyContent: "center" }}>
          <div style={{ fontFamily: /\d/.test(s.headline.text) ? mono : inter, whiteSpace: "nowrap",
            fontWeight: /\d/.test(s.headline.text) ? 800 : 900, fontStyle: /\d/.test(s.headline.text) ? "normal" : "italic",
            lineHeight: 1, letterSpacing: /\d/.test(s.headline.text) ? "-0.05em" : "-0.045em",
            fontSize: Math.min(lay.headSize, (hw * 0.95) / (s.headline.text.length * (/\d/.test(s.headline.text) ? 0.6 : 0.56))),
            color: s.headline.style === "accent" ? C.accent : C.highlight,
            transform: `scale(${1.6 - 0.6 * hs})`, opacity: Math.min(1, hs * 2),
            textShadow: `0 0 60px ${C.highlight}44` }}>{s.headline.text}</div>
          {s.headline.sub && <div style={{ fontFamily: inter, fontWeight: 600, fontSize: lay.headSize * 0.22, color: C["text-soft"], whiteSpace: "nowrap",
            marginTop: 10, opacity: hs }}>{s.headline.sub}</div>}
        </div>
      )}
      <Sequence from={start} durationInFrames={Math.round(s.duration * fps) + 2} layout="none">
        <Html5Audio src={staticFile(`clips/${s.clip}.wav`)} />
      </Sequence>
    </AbsoluteFill>
  );
};

const Numbers: React.FC<{ s: Extract<Scene, { type: "numbers" }>; g: Grid; lay: (typeof LAYOUT)[keyof typeof LAYOUT] }> = ({ s, g, lay }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const end = fAt(g, s.b1, fps);
  const idx = s.items.reduce((acc, it, i) => (f >= fAt(g, it.b, fps) ? i : acc), 0);
  const it = s.items[idx];
  const st = fAt(g, it.b, fps);
  const k = interpolate(f - st, [0, Math.round(0.5 * fps)], [0, 1], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const enter = spring({ frame: f - st, fps, config: { damping: 14, stiffness: 200 } });
  const v = (it.value * k).toFixed(it.decimals ?? 0);
  const out = interpolate(f, [end - 5, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const [x, y, w, h] = lay.textBox;
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, display: "flex", flexDirection: "column",
      alignItems: "center", justifyContent: "center", opacity: out, textAlign: "center" }}>
      {s.title && <div style={{ fontFamily: inter, fontWeight: 800, fontStyle: "italic", fontSize: lay.textSize * 0.42,
        color: C.accent, marginBottom: 30 }}>{s.title}</div>}
      <div style={{ fontFamily: mono, fontWeight: 800, fontSize: lay.numSize, color: C.highlight, letterSpacing: "-0.05em",
        transform: `translateY(${(1 - enter) * 50}px)`, opacity: enter, lineHeight: 1 }}>
        {it.prefix ?? ""}{Number(v).toLocaleString("en-US", { minimumFractionDigits: it.decimals ?? 0 })}
        {it.suffix && <span style={{ fontSize: it.suffix.trim().length > 1 ? "0.42em" : "1em", fontFamily: it.suffix.trim().length > 1 ? inter : mono,
          fontWeight: 900, letterSpacing: "-0.02em", marginLeft: it.suffix.trim().length > 1 ? "0.18em" : 0 }}>{it.suffix.trim()}</span>}
      </div>
      <div style={{ fontFamily: inter, fontWeight: 700, fontSize: lay.textSize * 0.4, color: C.text, marginTop: 24,
        maxWidth: w * 0.9, opacity: enter, letterSpacing: "-0.02em" }}>{it.label}</div>
      {it.source && <div style={{ fontFamily: mono, fontWeight: 700, fontSize: lay.textSize * 0.27, color: C["text-soft"], letterSpacing: "0.08em",
        marginTop: 18, opacity: enter * 0.9 }}>{it.source}</div>}
    </div>
  );
};

const End: React.FC<{ s: Extract<Scene, { type: "end" }>; g: Grid; lay: (typeof LAYOUT)[keyof typeof LAYOUT]; logo: string }> = ({ s, g, lay, logo }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const st = fAt(g, s.b0, fps);
  const sp = (d: number) => spring({ frame: f - st - d, fps, config: { damping: 16, stiffness: 150 } });
  const [x, y, w, h] = lay.textBox;
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, display: "flex", flexDirection: "column",
      alignItems: "center", justifyContent: "center", textAlign: "center" }}>
      <Img src={staticFile(logo)} style={{ width: lay.endLogo, opacity: sp(0), transform: `scale(${0.85 + 0.15 * sp(0)})` }} />
      <div style={{ marginTop: 40, fontFamily: inter, fontWeight: 900, fontSize: lay.endTitle, lineHeight: 1,
        letterSpacing: "-0.045em", color: C.text }}>
        {s.title.map((part, i) => (
          <span key={i} style={{ color: part.startsWith("*") ? C.accent : C.text, fontStyle: part.startsWith("*") ? "italic" : "normal",
            opacity: sp(4 + i * 4), display: "inline-block", transform: `translateY(${(1 - sp(4 + i * 4)) * 30}px)`,
            marginRight: "0.22em" }}>{part.replace(/\*/g, "")}</span>
        ))}
      </div>
      <div style={{ marginTop: 34, fontFamily: inter, fontWeight: 600, fontSize: lay.endTitle * 0.34, color: C["text-soft"],
        opacity: sp(14), textAlign: "center" }}>
        {/* 9:16 is too narrow for one line: stack the " · " parts instead of letting a word wrap alone */}
        {lay.W < lay.H * 0.7
          ? s.subtitle.split(" · ").map((part, i) => <div key={i} style={{ whiteSpace: "nowrap" }}>{part}</div>)
          : s.subtitle}
      </div>
      <div style={{ marginTop: 40, padding: "18px 34px", borderRadius: 999, border: `2px solid ${C.accent}88`,
        fontFamily: inter, fontWeight: 800, fontSize: lay.endTitle * 0.3, color: C.text, opacity: sp(20),
        background: `${C.surface}CC` }}>{s.cta}</div>
      {s.tag && <div style={{ marginTop: 26, fontFamily: mono, fontWeight: 700, fontSize: lay.endTitle * 0.22,
        color: C["brand-lime"], opacity: sp(24) }}>{s.tag}</div>}
    </div>
  );
};

export const Trailer: React.FC<TrailerProps> = (p) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const g: Grid = { beats: p.beats, downbeats: p.downbeats };
  const lay = LAYOUT[p.format];
  const bites = p.scenes.filter((s) => s.type === "bite") as Extract<Scene, { type: "bite" }>[];
  const musicVol = (fr: number) => {
    const t = fr / fps;
    let duck = 0;
    for (const b of bites) {
      const a = tAt(g, b.b0) - 0.12, z = tAt(g, b.b0) + b.duration + 0.1;
      duck = Math.max(duck, interpolate(t, [a, a + 0.12, z, z + 0.25], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
    }
    const fadeOut = interpolate(fr, [durationInFrames - p.music.fadeOut * fps, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    return (p.music.solo * (1 - duck) + p.music.under * duck) * fadeOut;
  };
  return (
    <AbsoluteFill style={{ backgroundColor: C.background, fontFamily: inter }}>
      <Background g={g} />
      {p.scenes.map((s, i) => {
        const from = fAt(g, s.b0, fps);
        const dur = Math.max(1, fAt(g, s.b1, fps) - from);
        return (
          <Sequence key={i} from={0} durationInFrames={from + dur} layout="none">
            {f >= from && (s.type === "kinetic" ? <Kinetic s={s} g={g} lay={lay} />
              : s.type === "bite" ? <Bite s={s} g={g} lay={lay} />
              : s.type === "numbers" ? <Numbers s={s} g={g} lay={lay} />
              : <End s={s} g={g} lay={lay} logo={p.logo} />)}
          </Sequence>
        );
      })}
      <Flash frames={p.flashBeats.map((b) => fAt(g, b, fps))} />
      <Html5Audio src={staticFile(p.music.src)} trimBefore={Math.round(p.music.from * fps)} volume={musicVol} />
    </AbsoluteFill>
  );
};
