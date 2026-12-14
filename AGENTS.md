# Working in this repository

- Skills live in `skills/`. `skills/sitewright` is ours; the others are third-party copies, so do not edit them (see `THIRD_PARTY_NOTICES.md`).
- Scripts use the Python standard library, plus Pillow for images.
- Run `python -m pytest -q tests`, and `python -m pytest -q test_app.py` inside each folder in `examples/`.
- Build the website with `python site/build.py`, then run `python skills/sitewright/scripts/site_audit.py _pages --strict`.
- Public text is plain English and states only what has been run.
