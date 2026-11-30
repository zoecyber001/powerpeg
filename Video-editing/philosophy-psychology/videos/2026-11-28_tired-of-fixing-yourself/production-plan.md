# Production Plan (v3, Zero-Pretense Filming): You Ever Get Tired of Trying to Fix Yourself?

## 1. Hidden Research Backing (Never Lectured on Camera)
The dialogue hides two verified frameworks inside real late-night friction. Do **not** cite names or years on screen:
- **Backwards Law (Alan Watts, *The Wisdom of Insecurity*, 1951):** Fighting for calm or sleep creates the exact tension that keeps both out of reach.
- **Ironic Process Theory (Daniel Wegner):** Monitoring yourself to make sure you are calm keeps the anxious thought active in the background.

## 2. Zero-Fancy-Home Filming Setup (Pick Either Option)
You do not need an aesthetic room, studio backdrop, or stock B-roll.

- **Option A: Dark Room Tight Frame (easiest indoors)**
  - Turn off overhead room lights. Place 1 warm lamp (or a dimmed laptop/phone screen) at roughly 45 degrees to one side of your face.
  - Frame tight (head and shoulders, 9:16 vertical) so whatever is behind you drops cleanly into dark `#0B0E14` shadow.
  - Pass 1 (Angle A): Sit slightly angled, look slightly off-camera left, and record all `[A]` lines in one tired, real pass.
  - Pass 2 (Angle B): Shift the camera or chair slightly, look slightly off-camera right, and record all `[B]` lines in a dry, unhurried tone.

- **Option B: Quiet Evening Walk (zero room setup)**
  - Step outside at dusk or night under streetlights, holding the phone at chest or eye level.
  - Record all `[A]` lines walking one direction or framing slightly from the left, then switch hand/side slightly for all `[B]` lines. Raw night streetlights and natural breath sound authentic on TikTok.

## 3. Fast DaVinci Resolve Free (Linux) Edit Recipe
- **Step 0, Linux Codec Prep:** DaVinci Resolve Free on Linux does not decode standard H.264/H.265/AAC `.mp4` files cleanly. Convert both clips first:
  ```bash
  ffmpeg -i raw_A.mp4 -c:v dnxhd -profile:v dnxhr_sq -pix_fmt yuv422p -c:a pcm_s16le footage/angleA_resolve.mov
  ffmpeg -i raw_B.mp4 -c:v dnxhd -profile:v dnxhr_sq -pix_fmt yuv422p -c:a pcm_s16le footage/angleB_resolve.mov
  ```
- **Step 1, J-Cuts & L-Cuts:** On a `1080x1920`, `30fps` timeline, intercut `[A]` and `[B]` turns tightly with `0.1 to 0.2s` audio overlap so it feels like a live 2-person conversation rather than stitched clips.
- **Step 2, 3-Node Deep-Night Grade:**
  - **Node 1 (Exposure/Contrast):** Protect natural skin tones, pull background shadows down cleanly.
  - **Node 2 (Color Wheels):** Subtle cool teal-navy tint in Lift (`#0B0E14`), faint warm gold in Gain (`#C9A45C`).
  - **Node 3 (Texture):** Light Film Grain at low strength.
- **Step 3, Captions:** Small white italic serif captions (`Cormorant Garamond Italic` or clean white italic serif) centered quietly with a soft shadow. No loud pop-up colors, no engagement-bait CTA card.
- **Step 4, Audio:** Normalize dialogue to `-14 LUFS`. Keep natural room/street tone subtle underneath, with an optional quiet ambient piano pad at `-26 LUFS`. Hold 2 seconds in silence on the final line before cutting.
