import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { C, GRID } from "./brand";

// Brand backdrop: dark radial gradient, the 28px site grid (scaled), two soft glows.
// `pulse` (0..1) lifts the grid and glows, e.g. on downbeats; 0 for a calm background.
export const Background: React.FC<{ pulse?: number }> = ({ pulse = 0 }) => {
  const f = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const t = f / fps;
  const drift = Math.sin(t * 0.6) * 60;
  const line = `rgba(234,242,255,${0.07 + 0.09 * pulse})`;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(120% 90% at 50% 35%, ${C.surface} 0%, ${C.background} 62%)` }}>
      <AbsoluteFill style={{
        backgroundImage: `linear-gradient(${line} 1px, transparent 1px), linear-gradient(90deg, ${line} 1px, transparent 1px)`,
        backgroundSize: `${GRID.cell_px * 1.6}px ${GRID.cell_px * 1.6}px`,
        maskImage: "radial-gradient(at 50% 40%, #000 25%, transparent 75%)",
        WebkitMaskImage: "radial-gradient(at 50% 40%, #000 25%, transparent 75%)",
      }} />
      <div style={{ position: "absolute", width: width * 0.9, height: width * 0.9, borderRadius: "50%",
        left: width * 0.05 + drift, top: height * 0.18, filter: "blur(120px)",
        background: C.primary, opacity: 0.16 + 0.14 * pulse }} />
      <div style={{ position: "absolute", width: width * 0.6, height: width * 0.6, borderRadius: "50%",
        right: -width * 0.1 - drift, bottom: height * 0.12, filter: "blur(110px)",
        background: C.accent, opacity: 0.08 + 0.1 * pulse }} />
    </AbsoluteFill>
  );
};
