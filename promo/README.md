# Private teaser rebuild

The generator replaces the October cuts' imitation Quest toast. It uses the same source recordings. The standalone version illustrates relay setup, not an in-game notification; the PCVR demo renders real Windows layer pixels from clearly labeled sample chat in a panel separate from the gameplay HUD. It does not claim a real headset capture or a completed first-run test. Each version is silent (source audio, music and voiceover omitted).

With FFmpeg, Pillow, Segoe UI and a built 64-bit Windows layer:

```text
python promo/make_teasers.py --recordings <recording-folder> --dll <layer-dll> --setup <actual-public-step-2-crop.png> --out <private-output-folder>
python -m unittest discover -s promo -p test_teasers.py
```

Inputs are authorized local recordings named in the script, a sanitized actual public screenshot of the Discord connection step, and the approved Visor App Tile repo asset. The product logo’s possible resemblance to Discord has been flagged; no legal clearance is recorded. Rendered MP4s and the private review are evidence artifacts, not public repo assets. Do not publish any part of the package ahead of Brendan's approval.
