import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { C, inter, mono } from "../lib/brand";  // mono: the tag
import { Background } from "../lib/Background";

// YouTube thumbnail, 1920x1080 still. Carries the Season 2 marks forward (stacked wordmark,
// circle headshot, white name pill) in the token style; one short hook, gold only on the figure.
export type ThumbProps = {
  figure: string;            // the gold figure, e.g. "$20?"
  line: string[];            // hook line; "*word*" = accent italic
  photo: string;             // public path of a square headshot
  name: string;
  org: string;
  tag: string;
};

export const Thumbnail: React.FC<ThumbProps> = (p) => (
  <AbsoluteFill style={{ backgroundColor: C.background }}>
    <Background pulse={0.6} />
    {/* wordmark */}
    <div style={{ position: "absolute", left: 110, top: 86, display: "flex", alignItems: "center", gap: 26 }}>
      <Img src={staticFile("logo/teb-logo-white.png")} style={{ height: 150 }} />
      <div style={{ fontFamily: inter, fontWeight: 900, fontSize: 52, lineHeight: 0.92, letterSpacing: "-0.01em", color: C.text }}>
        THE<br />ENERGY<br />BRIDGE</div>
    </div>
    {/* hook */}
    <div style={{ position: "absolute", left: 104, top: 330, width: 1000 }}>
      <div style={{ fontFamily: inter, fontWeight: 900, fontSize: 340, lineHeight: 0.9, letterSpacing: "-0.05em", color: C.highlight,
        textShadow: `0 0 80px ${C.highlight}55` }}>{p.figure}</div>
      <div style={{ marginTop: 26, fontFamily: inter, fontWeight: 900, fontSize: 112, lineHeight: 0.98, letterSpacing: "-0.045em",
        color: C.text, textWrap: "balance" }}>
        {p.line.map((w, i) => (
          <span key={i} style={{ color: w.startsWith("*") ? C.accent : C.text, fontStyle: w.startsWith("*") ? "italic" : "normal",
            marginRight: "0.22em", display: "inline-block" }}>{w.replace(/\*/g, "")}</span>
        ))}
      </div>
    </div>
    {/* guest */}
    <div style={{ position: "absolute", left: 1170, top: 150, width: 640, height: 640, borderRadius: "50%", padding: 10,
      background: `linear-gradient(140deg, ${C.accent}, ${C.primary})`, boxShadow: `0 0 90px ${C.accent}55, 0 30px 80px #000000AA` }}>
      <Img src={staticFile(p.photo)} style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover" }} />
    </div>
    <div style={{ position: "absolute", left: 1170, width: 660, top: 820, display: "flex", justifyContent: "center" }}>
      <div style={{ padding: "18px 40px", borderRadius: 999, background: "#FFFFFF", boxShadow: "0 16px 40px #00000099",
        fontFamily: inter, fontWeight: 800, fontSize: 48, letterSpacing: "-0.02em", color: C.background, whiteSpace: "nowrap" }}>
        {p.name} <span style={{ color: C["brand-blue"], fontWeight: 700 }}>· {p.org}</span></div>
    </div>
    <div style={{ position: "absolute", right: 70, bottom: 52, fontFamily: mono, fontWeight: 800, fontSize: 34, color: C["brand-lime"] }}>{p.tag}</div>
  </AbsoluteFill>
);
