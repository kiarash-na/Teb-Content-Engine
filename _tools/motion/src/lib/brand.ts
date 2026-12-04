// Brand values come from the single home: _shared/brand/tokens.json
import tokens from "../../../../_shared/brand/tokens.json";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";

export const C = tokens.video;
export const LOGO = tokens.logo;
export const GRID = tokens.texture.grid;
export const inter = loadInter("normal", { weights: ["400", "600", "800", "900"], subsets: ["latin"] }).fontFamily;
loadInter("italic", { weights: ["600", "800"], subsets: ["latin"] });
export const mono = loadMono("normal", { weights: ["700", "800"], subsets: ["latin"] }).fontFamily;
