# Panel redesign — mockups

Mockups of the panel redesign (option « A »), kept here so they are not lost. They are design material only:
nothing in this folder is shipped, built or tested.

- `previews/` — one picture per screen, to look at on GitHub.
- `project/` — the design canvas: one `.dc.html` artboard per screen and `canvas.json`, which places them in rows
  (Status, System, Security, Reliability, Maintenance, Devices, Settings and YAML).
- `gen/generate.py` — writes the artboards of `project/` again (`python3 design/redesign/gen/generate.py`); the house
  of the Devices screen comes from `gen/house_block.html`. Heights in the artboards and `canvas.json` were set from
  renders afterwards, so a run only moves them by a few pixels.

The texts are in French, as the mockups were reviewed in French. Every screen keeps the information and the actions
of the current panel; the YAML tab is a later step, not part of the redesign.

Implementation plan: a first PR for what all tabs share (header, tabs, sub-tabs, tiles) and the Status tab, then one
PR per group (System, Security, Reliability, Maintenance, Devices, Settings).
