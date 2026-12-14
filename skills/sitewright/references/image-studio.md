# Image studio: AI Studio through Claude in Chrome

Claude Code writes the site; Google AI Studio makes the images, driven in the user's own signed-in browser.

## Before the first image

1. Check the browser tools exist (`mcp__claude-in-chrome__*`). In the CLI they need `claude --chrome` or `/chrome`, a direct Anthropic plan and the Claude in Chrome extension. They are not available in WSL.
2. Plan the whole set in `.sitewright/assets.json`: id, section, prompt, references, aspect ratio, transparent or not, target file, status.
3. Tell the user once, and get a yes: roughly how many images, that each one spends their quota or money, and that each result will be downloaded from AI Studio into the project.
4. Open https://aistudio.google.com. If a sign-in, CAPTCHA, terms dialog, billing or API key prompt appears, stop and ask the user to handle it. Never enter credentials or accept terms for them.
5. Select the newest Nano Banana image model shown in the model picker (Nano Banana 3 as of December 2026; check the UI). Image models there need a paid API key or a Google AI Pro/Ultra subscription. If the account has neither, use the manual fallback or ask.

## Per image

1. Start a fresh chat for a new subject; stay in the same chat to make variants of it.
2. Attach the reference images (brand board, main product). Uploads are limited to 10 MB in total.
3. Set aspect ratio and resolution, paste the prompt, run once.
4. Wait, then look at the result. Judge it against the reference: geometry, logo, colours, stray text, extra parts.
5. At most three attempts per image, changing the prompt each time. Then show the user the best one and ask.
6. Download with the download control in AI Studio. Find the new file in the browser's download folder by time, move it to the planned path, and record it in `assets.json`. Confirm the file exists and opens before marking it done.

Browser download behaviour varies with the user's settings (a "Save as" dialog blocks automation). If a download does not appear, ask the user to save it or to turn that setting off; do not try to extract the image by other routes.

Do not read the user's other chats, files or account pages. Use only what this task needs.

## Order

Brand board (approval) → logo → hero → colour variants → details and lifestyle → layers. Later images reference earlier approved ones, so consistency holds.

## Process and check

```
python <skill>/scripts/check_images.py public/assets
python <skill>/scripts/process_images.py cutout in.png out.png
python <skill>/scripts/process_images.py web public/assets/raw public/assets/web
```

- **Transparency**: request a transparent background, then verify with `check_images.py`. A file can look transparent and be opaque, or contain a painted checkerboard. If so, regenerate on a flat solid colour absent from the subject (pure magenta or green) and run `cutout`.
- **Layers**: every layer must share one canvas size and line up. Run `check_images.py layers <dir>`, which writes a stacked composite; look at it next to the original. Separately generated layers often drift: regenerate, offset them in code, or drop the layer animation for a simpler reveal.
- **Variants**: compare side by side; if geometry changed, the colour swap will visibly jump. Regenerate, or show variants as separate photos.
- Keep originals in `raw/`; ship resized WebP.

## Honesty about generated images

Generated product pictures must match what the customer will actually receive. For a real physical product, use real photos of it as references or use the photos themselves. Never generate fake customers, staff or testimonials presented as real. Nano Banana images carry an invisible SynthID watermark and content credentials.

## Manual fallback (no Chrome tools or no access)

Write `.sitewright/image-prompts.md` with each prompt, its references, settings and target filename. The user generates them anywhere, drops them into `public/assets/raw/`, and you continue with the check and processing steps. The site can also ship with real photos or typography-only design.
