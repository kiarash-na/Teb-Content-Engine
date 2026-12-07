import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { loadFont as loadOpenSans } from "@remotion/google-fonts/OpenSans";

// Fills a designed cover template (TEB's "Podcast and YT covers" for ep086 final 2): the guest's photo in
// the template's circle, name and role in its speech bubble, everything else untouched. Follows TEB's own
// S2E19 thumbnail: bold name, role in capitals below it. Coordinates are measured on the template PNG.

const sans = loadOpenSans("normal", { weights: ["600", "700"], subsets: ["latin"] }).fontFamily;

export type CoverFillProps = {
  template: string;                                  // public path of the template PNG (1920x1080)
  photo: string;                                     // public path of a square photo
  circle: { cx: number; cy: number; r: number };     // the template's photo circle
  wipe: { x: number; y: number; w: number; h: number; color: string };  // clears placeholder text in the bubble
  text: { x0: number; x1: number; cy: number };      // the bubble's visible span and the text block's centre
  name: string;
  role: string[];                                    // one or two lines, shown in capitals
  nameSize: number;
  roleSize: number;
};

export const CoverFill: React.FC<CoverFillProps> = (p) => {
  const r = p.circle.r + 1.5;                        // covers the placeholder's anti-aliased rim
  return (
    <AbsoluteFill>
      <Img src={staticFile(p.template)} style={{ width: 1920, height: 1080 }} />
      <div style={{ position: "absolute", left: p.wipe.x, top: p.wipe.y, width: p.wipe.w, height: p.wipe.h, background: p.wipe.color }} />
      <div style={{ position: "absolute", left: p.circle.cx - r, top: p.circle.cy - r, width: 2 * r, height: 2 * r,
        borderRadius: "50%", overflow: "hidden" }}>
        <Img src={staticFile(p.photo)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </div>
      <div style={{ position: "absolute", left: p.text.x0, width: p.text.x1 - p.text.x0, top: p.text.cy, transform: "translateY(-50%)",
        display: "flex", flexDirection: "column", alignItems: "center", textAlign: "center", color: "#000000", whiteSpace: "nowrap" }}>
        <div style={{ fontFamily: sans, fontWeight: 700, fontSize: p.nameSize, lineHeight: 1.15, letterSpacing: "-0.005em" }}>{p.name}</div>
        <div style={{ marginTop: Math.round(p.nameSize * 0.16), fontFamily: sans, fontWeight: 600, fontSize: p.roleSize, lineHeight: 1.28,
          letterSpacing: "0.01em", textTransform: "uppercase" }}>
          {p.role.map((l, i) => <div key={i}>{l}</div>)}
        </div>
      </div>
    </AbsoluteFill>
  );
};
