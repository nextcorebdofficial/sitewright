# Image studio: making images through the user's browser

Claude Code writes the site; an image model makes the pictures, driven in the user's own signed-in browser.

## Which tool

| Order | Tool | Address | Notes |
|---|---|---|---|
| 1 | Google AI Studio | https://aistudio.google.com | Aspect ratio and resolution controls. The newest image model (Nano Banana 3, December 2026) is marked Paid; Nano Banana 2 Lite generated an image without payment when checked. Read the tag in the model picker, and never add a key or billing for the user |
| 2 | ChatGPT | https://chatgpt.com | Good at readable text in images and at editing an existing picture. Login required; free accounts have a small image limit |
| 3 | Gemini | https://gemini.google.com | Uses the Gemini app's image model; may add a visible mark, check the result |
| 4 | Manual | none | Write the prompts; the user generates and drops files into `public/assets/raw/` |

Use the first one the user has access to, unless they name another. Keep one set of images on one tool so the style matches. Check the model names and limits in the page itself.

## Before the first image

1. Check the browser tools exist (`mcp__claude-in-chrome__*`, or the browser tools your client offers). In the CLI: `claude --chrome` or `/chrome`.
2. Plan the set in `.sitewright/assets.json`: id, section, prompt, references, aspect ratio, transparency, target file, status.
3. Tell the user once and get a yes: how many images, that each uses their quota or money, and that results will be downloaded.
4. Open the site in a new tab. **Stop and hand over to the user** for sign-in, CAPTCHA, a terms or "Continue" consent screen, billing or an API key prompt. Never enter credentials or accept terms for them.

## Per image

1. New chat for a new subject; stay in the chat to edit or make variants.
2. Attach references (brand board, main product) where the tool allows.
3. Write the prompt on one line (Enter sends), with size, exact text in quotes and what to leave out.
4. Wait and look. Check spelling letter by letter, geometry, logo, colours, extra parts.
5. At most three attempts, changing the prompt each time; then show the best and ask.
6. Open the image full size and use its download button. Find the newest file in the download folder by time (tools name files from the chat title), move it to the planned path and record it.

If the browser stops answering while the machine is busy (a render or build running), wait for that work to finish before retrying. If no file arrives (a "Save as" dialog can block it), ask the user to save it. Do not read the user's other chats or account pages.

## Many products from one picture

When free quota is small, ask for one sheet: "an exact grid of 3 columns by 2 rows with thin white gaps, same background and light in every cell, one item per cell", listing the items left to right. Then split it:

```
python <skill>/scripts/slice_sheet.py sheet.png public/assets/web --cols 3 --rows 2 --names bread,bun,tart,roll,loaf,cake
```

Look at every cut file; if a tall item lost its top or bottom, run again with `--contain`. Check that each picture matches its written description (icing, colour, size, count) and change the text or regenerate when it does not.

## Turning one picture into an animation

This gives moving objects from a single generated image.

1. Generate the finished picture.
2. In the same chat, ask for an edit that removes only the moving objects and keeps everything else identical (the clean background).
3. Compare the two images; the difference gives each object's mask. Refine with a polygon per object, and keep the original pixels outside the object area so text stays sharp.
4. Extend lower layers a little underneath upper ones so movement leaves no gap.
5. Animate the layers (CSS or SVG on a website; Blender, or a script, for a video or banner) with small motions that complete whole cycles, so the loop has no seam.
6. Export: animated WebP for a README, MP4 or WebM with a poster for websites. Respect reduced motion.
7. Look at several frames before publishing.

## Process and check

```
python <skill>/scripts/check_images.py public/assets
python <skill>/scripts/slice_sheet.py sheet.png public/assets/web --cols 3 --rows 2 --names a,b,c,d,e,f
python <skill>/scripts/process_images.py cutout in.png out.png
python <skill>/scripts/process_images.py web public/assets/raw public/assets/web
```

- **Transparency**: a file can look transparent and be opaque, or hold a painted checkerboard. Check it; if so, regenerate on a flat colour absent from the subject and run `cutout`.
- **Layers**: same canvas size and position. `check_images.py layers <dir>` writes a stacked preview; compare it with the original.
- **Variants**: compare side by side; if geometry changed, regenerate or present them as separate photos.
- Keep originals in `raw/`; ship resized WebP.

## Honesty

Product pictures must match what the customer receives; prefer real photos of real products. Never present generated people or testimonials as real. Follow each tool's usage terms. Some tools embed invisible provenance marks; do not remove them on purpose.
