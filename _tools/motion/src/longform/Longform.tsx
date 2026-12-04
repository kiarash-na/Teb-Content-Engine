import React from "react";
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { C, inter, mono } from "../lib/brand";
import { Background } from "../lib/Background";

// Long-form graphics, 1920x1080. TitleCard and EndScreen are opaque full frames; LowerThird,
// ChapterTag and InfoCard render with alpha (ProRes 4444) and are overlaid by ffmpeg.

type Person = { name: string; role: string };
const LOGO = "logo/teb-logo-white.png";

// in/out envelope: spring in, ease out over the last `outF` frames
const useInOut = (outF = 14) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const inn = spring({ frame: f, fps, config: { damping: 18, stiffness: 170 } });
  const out = interpolate(f, [durationInFrames - outF, durationInFrames - 1], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return Math.min(inn, out);
};

const Title: React.FC<{ parts: string[]; size: number; delay?: number }> = ({ parts, size, delay = 0 }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div style={{ fontFamily: inter, fontWeight: 900, fontSize: size, lineHeight: 1.02, letterSpacing: "-0.045em", textWrap: "balance" }}>
      {parts.map((p, i) => {
        const s = spring({ frame: f - delay - i * 3, fps, config: { damping: 16, stiffness: 150 } });
        const acc = p.startsWith("*");
        return (
          <span key={i} style={{ display: "inline-block", marginRight: "0.22em", opacity: s, transform: `translateY(${(1 - s) * 30}px)`,
            color: acc ? C.accent : C.text, fontStyle: acc ? "italic" : "normal" }}>{p.replace(/\*/g, "")}</span>
        );
      })}
    </div>
  );
};

export const TitleCard: React.FC<{ title: string[]; guest: Person; host: Person; tag: string }> = (p) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const sp = (d: number) => spring({ frame: f - d, fps, config: { damping: 16, stiffness: 150 } });
  const out = interpolate(f, [durationInFrames - 10, durationInFrames - 1], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ backgroundColor: C.background }}>
      <Background pulse={0.3 * Math.exp(-f / 30)} />
      <AbsoluteFill style={{ padding: "0 160px", display: "flex", flexDirection: "column", justifyContent: "center", opacity: out }}>
        <div style={{ display: "flex", alignItems: "center", gap: 22, opacity: sp(0) }}>
          <Img src={staticFile(LOGO)} style={{ height: 92 }} />
          <span style={{ fontFamily: mono, fontWeight: 700, fontSize: 26, letterSpacing: "0.14em", color: C["text-soft"] }}>
            THE ENERGY BRIDGE PODCAST{p.tag ? ` · ${p.tag}` : ""}</span>
        </div>
        <div style={{ marginTop: 48 }}><Title parts={p.title} size={150} delay={6} /></div>
        <div style={{ marginTop: 46, display: "flex", alignItems: "baseline", gap: 18, opacity: sp(20),
          transform: `translateY(${(1 - sp(20)) * 20}px)` }}>
          <span style={{ fontFamily: inter, fontWeight: 600, fontSize: 34, color: C["text-soft"] }}>with</span>
          <span style={{ fontFamily: inter, fontWeight: 800, fontSize: 46, color: C.text, letterSpacing: "-0.02em" }}>{p.guest.name}</span>
          <span style={{ fontFamily: inter, fontWeight: 600, fontSize: 32, color: C["text-soft"] }}>{p.guest.role}</span>
        </div>
        <div style={{ marginTop: 16, fontFamily: inter, fontWeight: 600, fontSize: 30, color: C["text-soft"], opacity: sp(28) }}>
          Hosted by <span style={{ color: C.text, fontWeight: 700 }}>{p.host.name}</span></div>
        <div style={{ marginTop: 40, height: 4, width: interpolate(sp(10), [0, 1], [0, 420]),
          background: `linear-gradient(90deg, ${C.primary}, ${C.accent})`, borderRadius: 4 }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const EndScreen: React.FC<{ title: string[]; tag: string; lines: string[] }> = (p) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sp = (d: number) => spring({ frame: f - d, fps, config: { damping: 16, stiffness: 150 } });
  // the right half stays clear for YouTube's end-screen elements (video + subscribe)
  return (
    <AbsoluteFill style={{ backgroundColor: C.background }}>
      <Background />
      <div style={{ position: "absolute", left: 140, top: 0, bottom: 0, width: 860, display: "flex", flexDirection: "column",
        justifyContent: "center" }}>
        <Img src={staticFile(LOGO)} style={{ width: 230, opacity: sp(0), transform: `scale(${0.9 + 0.1 * sp(0)})`, transformOrigin: "left" }} />
        <div style={{ marginTop: 44, fontFamily: inter, fontWeight: 700, fontSize: 34, color: C["text-soft"], opacity: sp(6) }}>Thanks for watching</div>
        <div style={{ marginTop: 14 }}><Title parts={p.title} size={96} delay={10} /></div>
        <div style={{ marginTop: 44, display: "flex", flexDirection: "column", gap: 16 }}>
          {p.lines.map((l, i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 16, opacity: sp(22 + i * 5),
              transform: `translateX(${(1 - sp(22 + i * 5)) * -20}px)` }}>
              <div style={{ width: 10, height: 10, borderRadius: 9, background: C.accent, boxShadow: `0 0 10px ${C.accent}` }} />
              <span style={{ fontFamily: inter, fontWeight: 700, fontSize: 34, color: C.text }}>{l}</span>
            </div>
          ))}
        </div>
        {p.tag && <div style={{ marginTop: 40, fontFamily: mono, fontWeight: 700, fontSize: 24, color: C["brand-lime"], opacity: sp(34) }}>{p.tag}</div>}
      </div>
    </AbsoluteFill>
  );
};

export const LowerThird: React.FC<Person & { side: "left" | "right" }> = (p) => {
  const k = useInOut();
  const right = p.side === "right";
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", bottom: 110, [right ? "right" : "left"]: 90, display: "flex",
        flexDirection: right ? "row-reverse" : "row", alignItems: "stretch", opacity: k,
        transform: `translateX(${(1 - k) * (right ? 40 : -40)}px)` }}>
        <div style={{ width: 6, borderRadius: 6, background: `linear-gradient(180deg, ${C.accent}, ${C.primary})`,
          boxShadow: `0 0 18px ${C.accent}88` }} />
        <div style={{ margin: right ? "0 18px 0 0" : "0 0 0 18px", padding: "16px 26px 18px", borderRadius: 14,
          background: `${C.background}E0`, border: `1px solid ${C.primary}44`, textAlign: right ? "right" : "left",
          clipPath: `inset(0 ${right ? 0 : (1 - k) * 100}% 0 ${right ? (1 - k) * 100 : 0}%)` }}>
          <div style={{ fontFamily: inter, fontWeight: 800, fontSize: 46, letterSpacing: "-0.02em", color: C.text, lineHeight: 1.05 }}>{p.name}</div>
          <div style={{ marginTop: 6, fontFamily: inter, fontWeight: 600, fontSize: 26, color: C["text-soft"] }}>{p.role}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const ChapterTag: React.FC<{ index: number; count: number; title: string }> = (p) => {
  const k = useInOut(12);
  const pad = (n: number) => String(n).padStart(2, "0");
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", top: 54, left: 64, display: "flex", alignItems: "center", gap: 18,
        padding: "12px 24px 12px 18px", borderRadius: 999, background: `${C.background}D9`, border: `1px solid ${C.primary}55`,
        opacity: k, transform: `translateY(${(1 - k) * -16}px)` }}>
        <span style={{ fontFamily: mono, fontWeight: 800, fontSize: 24, color: C.accent }}>{pad(p.index)}/{pad(p.count)}</span>
        <span style={{ width: 1, height: 26, background: `${C["text-soft"]}66` }} />
        <span style={{ fontFamily: inter, fontWeight: 700, fontSize: 30, color: C.text, letterSpacing: "-0.01em" }}>{p.title}</span>
      </div>
    </AbsoluteFill>
  );
};

// **x** in the text is the key figure (gold, mono)
export const InfoCard: React.FC<{ label: string; text: string; source: string }> = (p) => {
  const k = useInOut(16);
  const parts = p.text.split(/(\*\*[^*]+\*\*)/);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", top: 60, right: 64, width: 640, padding: "26px 32px 24px", borderRadius: 20,
        background: `${C.background}EB`, border: `1px solid ${C.accent}55`, boxShadow: "0 20px 60px #00000080",
        opacity: k, transform: `translateY(${(1 - k) * -20}px) scale(${0.97 + 0.03 * k})`, transformOrigin: "top right" }}>
        <div style={{ fontFamily: mono, fontWeight: 800, fontSize: 20, letterSpacing: "0.16em", color: C.accent }}>{p.label.toUpperCase()}</div>
        <div style={{ marginTop: 12, fontFamily: inter, fontWeight: 600, fontSize: 31, lineHeight: 1.3, color: C.text }}>
          {parts.map((s, i) => s.startsWith("**")
            ? <span key={i} style={{ fontFamily: mono, fontWeight: 800, color: C.highlight }}>{s.slice(2, -2)}</span>
            : <span key={i}>{s}</span>)}
        </div>
        <div style={{ marginTop: 14, fontFamily: mono, fontWeight: 700, fontSize: 18, color: C["text-soft"] }}>Source: {p.source}</div>
      </div>
    </AbsoluteFill>
  );
};
