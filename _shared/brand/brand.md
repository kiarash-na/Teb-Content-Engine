---
type: reference
status: draft  # from the site, logo pack and legacy covers (2026-11-17); TEB's own brand kit may still refine it
---

# TEB brand - who we edit for and how it should look

> **Rebrand coming** (TEB, 2026-12-07): a new brand pack replaces this soon. Until then nothing here changes. The cover template and "Hosted by" card TEB supplied for ep086 final 2 are one-off, kept in `episodes/ep086/sources/`, and are not part of this guide. Neither is `LowerThirdTEB`, the name tag measured on TEB's own uploads.

Every stage that writes copy or makes visuals reads this file. Colour and font values live in [tokens.json](tokens.json); this file says how to use them.

## Who they are
- **The Energy Bridge (TEB)** is a "collaboration Klub", on-site plus digital, founded in 2025 in Vienna. It connects academia, industry, policymakers, finance and innovation.
- Mission: *Move the energy transition from individual effort to collective action.* Tagline: *Connecting Expertise, Accelerating Energy Transition.*
- Co-founders: Rahul Mishra and [Daniel Schaub](../people/daniel-schaub.md). Daniel hosts the podcast.
- Audience: energy professionals across sectors and generations, mostly in Austria and Central and Eastern Europe. They are informed people, so don't talk down to them, and every clip has to earn a busy person's 30 seconds.

## The podcast
- Interview-led conversations, 50-65 min, numbered `S2E16` style. Published on YouTube, Spotify and LinkedIn (links in [platforms](../platforms.md)).
- Title pattern: `Topic Hook: Keyword, Keyword & Keyword | Guest Name, Organisation | S2E##`.
- Each episode gets a rich page on the site. Its structure is in [episode-page](../episode-page.md).

## Voice
Informal-professional, with short declarative sentences. The writing is confident and not hype. Headlines carry one *italic accent word* ("Conversations with the people *building* the transition."). Numbers do the persuading: a sharp figure beats an adjective.

## Look: modern, within the brand
The site was rebuilt in a modern style. The legacy covers are older (see [legacy covers](legacy-covers.md)), so we follow the site:
- **Dark-first video.** Navy-black background (`video.background`), soft white text, blue primary, turquoise accent, and **gold (`highlight`) only for the key number or word** in a frame.
- **Type:** Inter for everything, set tight (`tracking.display`) for headlines, with one italic accent word. JetBrains Mono for figures and data labels. Large, few words, high contrast.
- **Texture:** the site's faint 28 px grid with a radial fade (`texture.grid`). It reads as "data / engineering" and links the video to the site.
- **Logo:** the white version on dark, the colour version on light. Leave clear space of at least the crescent's thickness. Never recolour, stretch or put it on a busy photo.
- **Logo colours** (blue, teal, lime) are for small brand moments, such as the end card or a progress bar. They are not body colours.
- **Shapes:** rounded cards (`radius.2xl`/`3xl`), thin 1 px lines, and a crescent/arc motif taken from the logo for transitions.

## Generated media (Artlist, Higgsfield)
Default to motion graphics drawn in code. Use generated media only when code can't do the job, and then only abstract or environmental shots (light, grids, energy infrastructure with no people). Never generate faces or fake footage of real people, never add text inside generated images, and never use a "cinematic AI" look. Every generated asset gets reviewed by a person before it's used.

## Still needed from TEB
Vector logo (SVG), any official font or colour spec that differs from the site, and their intro/outro sting if they have one.
