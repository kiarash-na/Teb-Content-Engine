import React from "react";
import { Composition } from "remotion";
import { Trailer, TrailerProps } from "./trailer/Trailer";
import { Reel, ReelProps } from "./reel/Reel";
import { ChapterTag, EndScreen, InfoCard, LowerThird, TitleCard } from "./longform/Longform";
import { Thumbnail } from "./longform/Thumbnail";
import { LowerThirdTEB } from "./longform/LowerThirdTEB";
import { CoverFill } from "./longform/CoverFill";

// Every composition takes its content from a props JSON built by a _tools/*_props.py script.
const SIZE = { "9x16": [1080, 1920], "4x5": [1080, 1350], "16x9": [1920, 1080] } as const;

const demoTrailer: TrailerProps = {
  format: "9x16", fps: 50, duration: 4, logo: "logo/teb-logo-white.png",
  music: { src: "music/trailer.wav", from: 0, solo: 0.4, under: 0.1, fadeOut: 1 },
  beats: Array.from({ length: 12 }, (_, i) => i * 0.66), downbeats: [0, 2.64], flashBeats: [],
  scenes: [{ type: "kinetic", b0: 0, b1: 6, words: [{ b: 0, text: "Props" }, { b: 1, text: "needed", style: "gold" }] }],
};

const demoReel: ReelProps = {
  format: "9x16", fps: 50, clip: "R1", clipDuration: 3, endCard: 2, hook: [{ text: "Props" }, { text: "needed", style: "gold" }],
  kicker: "THE ENERGY BRIDGE", words: [], shots: [{ speaker: "a", start: 0, end: 3 }],
  speakers: { a: { name: "Name", role: "Role" } }, emphasis: [],
  end: { title: ["Title"], subtitle: "", cta: "", tag: "" }, logo: "logo/teb-logo-white.png",
};

type Any = React.FC<Record<string, unknown>>;

export const Root: React.FC = () => (
  <>
    <Composition
      id="Trailer"
      component={Trailer as unknown as Any}
      defaultProps={demoTrailer as unknown as Record<string, unknown>}
      width={1080} height={1920} fps={50} durationInFrames={200}
      calculateMetadata={({ props }) => {
        const p = props as unknown as TrailerProps;
        const [width, height] = SIZE[p.format];
        return { width, height, fps: p.fps, durationInFrames: Math.round(p.duration * p.fps) };
      }}
    />
    <Composition
      id="Reel"
      component={Reel as unknown as Any}
      defaultProps={demoReel as unknown as Record<string, unknown>}
      width={1080} height={1920} fps={50} durationInFrames={250}
      calculateMetadata={({ props }) => {
        const p = props as unknown as ReelProps;
        const [width, height] = SIZE[p.format];
        return { width, height, fps: p.fps, durationInFrames: Math.round((p.clipDuration + p.endCard) * p.fps) };
      }}
    />
    {/* long-form graphics, 1920x1080; length comes from props.durationInFrames (render_many.mjs sets it) */}
    {([["TitleCard", TitleCard], ["EndScreen", EndScreen], ["LowerThird", LowerThird], ["ChapterTag", ChapterTag],
       ["InfoCard", InfoCard], ["Thumbnail", Thumbnail], ["LowerThirdTEB", LowerThirdTEB], ["CoverFill", CoverFill]] as const).map(([id, comp]) => (
      <Composition key={id} id={id} component={comp as unknown as Any} width={1920} height={1080} fps={50}
        durationInFrames={250} defaultProps={{} as Record<string, unknown>}
        calculateMetadata={({ props }) => ({ durationInFrames: Number(props.durationInFrames ?? 250) })} />
    ))}
  </>
);
