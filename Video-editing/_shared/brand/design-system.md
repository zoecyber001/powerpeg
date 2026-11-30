# Brand Design System

> Status: v0.3, updated 2026-11-28 (`unslop` + `antislop` alignment for Aina Olaoluwa).

## `unslop` Brand Direction

- **Creator:** Aina Olaoluwa, talking late-night psychology and philosophy to overstimulated 18 to 30-year-olds tired of hustle-bro self-help (strictly separate from ZoeCyber; distinct from footballer Ola Aina).
- **Character:** Grounded, blunt, observant, slightly dry.
- **World:** Low-light rooms with one dim lamp and dark shadows, or quiet evening walks under streetlights. Zero staged studio or fake luxury apartment aesthetic.
- **Moments:** Tight head-and-shoulders framing with warm-against-dark light, or handheld dusk walking shots, paired with snappy 2-voice dialogue.
- **Signature:** Stripping away self-help theater with dry systems-minded honesty and unresolved, real endings.

## Decisions Log

| # | Decision | Choice | Rationale |
|---|----------|--------|-----------|
| 1 | Channel goal | Audience first (target 10K followers, consistent views), monetize later | Confirmed 2026-11-26 |
| 2 | Personality | Calm, grounded, observant, slightly dry | Builds trust without guru hype |
| 3 | Color mood | Deep night: near-black navy/charcoal + warm gold | High contrast on mobile, works in any dim room |
| 4 | Typography | Cormorant Garamond (display/italic captions) + Inter (body) | Classical weight with clean mobile legibility |
| 5 | Presentation & footage | On-camera A-roll / 2-angle dialogue (dark tight room or evening walk); zero stock B-roll required | Authentic presence without needing a staged home |
| 6 | Captions | Small white italic serif centered (Cormorant Garamond Italic), or minimal bottom Inter subtitles | Matches raw conversational pacing without hype pop-ups |
| 7 | Audio | Subtle room/street tone + optional quiet ambient piano pad (`-26 LUFS`) | Reinforces late-night intimacy |
| 8 | Intro/outro | None. Straight into the dialogue/hook, quiet unresolved close | Holds attention without engagement-bait CTAs |
| 9 | Name | Aina Olaoluwa (fresh TikTok account, handle TBD to avoid Ola Aina overlap) | Personal brand separated cleanly from ZoeCyber X and `@zoecyber001` |
| 10 | Platform & cadence | TikTok first (expand to Reels/Shorts later), 3 videos/week | Focuses feedback loop; sustainable on-camera pace |
| 11 | Editor | DaVinci Resolve paired with AI / motion-assist tools | Native on Linux, top-tier dark color grading, simple repeatable templates |

## Color Tokens

| Token | Hex | Use |
|-------|-----|-----|
| `--bg-deep` | `#0B0E14` | Primary background / grade shadows |
| `--bg-surface` | `#141925` | Cards, title plates |
| `--text-primary` | `#EDE9E0` | Body text, subtitles (warm off-white) |
| `--text-muted` | `#9AA0AE` | Secondary text, credits |
| `--accent-gold` | `#C9A45C` | Highlights, key words (max ~10% of frame) |
| `--accent-gold-soft` | `#8F7640` | Dividers, subtle lines |

Contrast: `--text-primary` on `--bg-deep` is roughly 15:1 (AAA). Gold on `--bg-deep` is roughly 7.8:1 (AAA for large and normal text).

## Typography

| Role | Font | Weight | Notes |
|------|------|--------|-------|
| Display / italic captions | Cormorant Garamond | 500 to 600 (Italic for dialogue captions) | Tight tracking on large titles; readable centered captions |
| Clean subtitles / body | Inter | 500 | Highest legibility at small size |
| Credits / labels | Inter | 600 | Sentence case or restrained tracking |

Free on Google Fonts. Put the files in `_shared/fonts/`.

## Subtitles & Captions

- **Primary dialogue style:** Small white (`#EDE9E0`) italic serif (`Cormorant Garamond Italic`) centered quietly in frame with a soft drop shadow.
- **Alternative bottom style:** Full sentence, bottom third, max 2 lines (~7 words per line), Inter 500, `#EDE9E0`, inside safe zone (150px from bottom, 60px from sides on 1080x1920).
- Keep pacing natural; do not sanitize honest pauses.

## Footage and Grade

- **A-roll (zero-pretense setup):** Tight head-and-shoulders framing in a dim room with 1 warm lamp (45 degrees) so the background drops into `#0B0E14` shadow, OR handheld quiet evening walk under streetlights.
- **2-angle dialogue:** Angle A slightly left (restless voice) and Angle B slightly right (calm voice), cut tightly with 0.1 to 0.2s J/L-cut audio overlap.
- **Stock B-roll:** Optional only; never rely on generic rain/ocean stock clips to carry emotion.
- **Grade:** Lifted-but-dark blacks, cool teal-navy shadows, warm gold highlights, light film grain.

## Audio

- Voice normalized around `-14 LUFS`.
- Natural room/street tone kept subtle; optional ambient piano pad at `-24` to `-26 LUFS`.
- Keep any external audio licenses in `_shared/music/LICENSES.md`.

## Format

- **Primary:** 9:16, 1080x1920, 30fps. TikTok first (3 videos/week), expand to Instagram Reels & YouTube Shorts later.
- **Secondary:** 16:9 for YouTube long-form later.
- **Editor:** DaVinci Resolve paired with AI / motion-assist tools.

## Open Items

- [ ] Register fresh TikTok account for Aina Olaoluwa (distinct handle avoiding Ola Aina overlap; keep `@zoecyber001` separate)
- [ ] Logo/wordmark (optional, simple serif wordmark later)
- [x] Name recorded: Aina Olaoluwa
- [x] Presentation: on-camera / 2-angle Socratic dialogue
- [x] Editor: DaVinci Resolve + AI/motion assist
- [x] Goal confirmed
