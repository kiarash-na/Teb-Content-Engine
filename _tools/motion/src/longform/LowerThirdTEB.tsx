import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont as loadOpenSans } from "@remotion/google-fonts/OpenSans";

// Name tag in the style TEB uses on its own uploads (S2E19, youtu.be/5W9sb2mz0VI): a slanted panel with a
// blue-to-white gradient, a cyan bar at its end, dark name + role. Geometry, colours, type and timing were
// measured on that video's frames (1920x1080). Used for ep086 final 2; TEB is rebranding, so this is not
// the default lower third. side="right": bar on the right, as in the reference; side="left": mirrored for
// the person on the left, same forward slant. The panel grows away from the bar to fit a longer role.
// Choreography: the bar slides in, the panel wipes out of the bar, the text slides out from behind the
// bar; the exit runs the same steps backwards and ends on the last frame.

const sans = loadOpenSans("normal", { weights: ["600", "700"], subsets: ["latin"] }).fontFamily;

const DEG = 14.8;                                  // the slant: 57 px over the bar's 216 px
const SLOPE = Math.tan((DEG * Math.PI) / 180);
const EDGE = 120;                                  // panel's outer top corner to the frame edge
const PANEL = { top: 820, h: 161, minW: 708, lead: 209 };   // lead: gradient between the far edge and the text
const BAR = { top: 796, h: 216, w: 28, inset: 24.5, color: "#00DBFD" };  // inset: bar box to EDGE
// far end -> end at the bar; red stays at 0 for the first quarter, as sampled on the reference
const GRAD = "rgb(0,158,217) 0%, rgb(0,177,223) 24%, rgb(73,186,226) 37%, rgb(113,197,230) 51%, rgb(143,205,235) 65%, rgb(172,216,239) 80%, rgb(196,228,245) 100%";
const INK = "#000915";
const NAME = { size: 51, top: 3, gap: 66 };        // gap: text to the panel's outer edge
const ROLE = { size: 41, gap: 30, shift: 11 };     // shift: follows the slant a little

type Props = { name: string; role: string; side: "left" | "right" };

export const LowerThirdTEB: React.FC<Props> = ({ name, role, side }) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames: D } = useVideoConfig();
  const k = (a: number, b: number) => interpolate(f, [a * fps, b * fps], [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const out = (a: number, b: number) => interpolate(f, [D - a * fps, D - b * fps], [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.in(Easing.cubic) });
  const bar = Math.min(k(0, 0.16), out(0.2, 0));
  const panel = Math.min(k(0.12, 0.46), out(0.5, 0.2));
  const text = Math.min(k(0.4, 0.82), out(0.9, 0.5));

  const right = side === "right";
  const sh = PANEL.h * SLOPE;                      // the slant's horizontal run over the panel height
  const far = 1 - panel;                           // the far edge moves, parallel to the slant
  const clip = right
    ? `polygon(calc(${sh}px + ${far * 100}% - ${far * sh}px) 0, 100% 0, calc(100% - ${sh}px) 100%, calc(${far * 100}% - ${far * sh}px) 100%)`
    : `polygon(${sh}px 0, calc(${sh}px + ${panel * 100}% - ${panel * sh}px) 0, calc(${panel * 100}% - ${panel * sh}px) 100%, 0 100%)`;
  const near = right ? "right" : "left";
  const barNear = right ? EDGE + BAR.inset : EDGE + sh / 2 + 2.5; // flush with the panel's end at mid-height
  const drop = (1 - bar) * 70;                     // slides along its own axis, down-left when away

  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", top: PANEL.top, height: PANEL.h, [near]: EDGE, minWidth: PANEL.minW,
        boxSizing: "border-box", display: "flex", flexDirection: "column", alignItems: right ? "flex-end" : "flex-start",
        paddingTop: NAME.top, [right ? "paddingRight" : "paddingLeft"]: right ? NAME.gap : NAME.gap + 28,
        [right ? "paddingLeft" : "paddingRight"]: PANEL.lead,
        background: `linear-gradient(${right ? "to right" : "to left"}, ${GRAD})`, clipPath: clip }}>
        <div style={{ display: "flex", flexDirection: "column", alignItems: right ? "flex-end" : "flex-start", color: INK,
          whiteSpace: "nowrap", transform: `translateX(${(1 - text) * 260 * (right ? 1 : -1)}px)` }}>
          <div style={{ fontFamily: sans, fontWeight: 700, fontSize: NAME.size, lineHeight: 1, letterSpacing: "-0.04em" }}>{name}</div>
          <div style={{ marginTop: ROLE.gap, fontFamily: sans, fontWeight: 600, fontSize: ROLE.size, lineHeight: 1,
            letterSpacing: "-0.08em", [right ? "marginRight" : "marginLeft"]: right ? ROLE.shift : -ROLE.shift - 8 }}>{role}</div>
        </div>
      </div>
      <div style={{ position: "absolute", top: BAR.top, height: BAR.h, width: BAR.w, [near]: barNear, background: BAR.color,
        opacity: bar, transform: `translate(${-drop * SLOPE}px, ${drop}px) skewX(${-DEG}deg)` }} />
    </AbsoluteFill>
  );
};
