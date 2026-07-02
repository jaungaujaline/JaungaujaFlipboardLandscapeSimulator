# Jaungauja Flipboard - Patched Font Assets

Assets rendered from the patched Latvian Swis721 font.

The font file is NOT included in this package.
The user's simulator_landscape.py baseline is retained.

Run:
```bash
pip install pillow
python simulator_landscape.py
```


Header updated to inverted style: black panel with cream JAUNGAUJA text and cream border.


## Text assets

This package includes `text_assets.json` with bilingual LV/EN presets.
The simulator loads presets from that JSON and keeps the visual assets unchanged.


## Auto-cycle

The simulator now automatically cycles:

```text
LV preset 1 → EN preset 1 → LV preset 2 → EN preset 2 → ...
```

Default delay: 12 seconds.

To adjust it, edit this value in `simulator_landscape.py`:

```python
self.auto_cycle_delay_ms = 12000
```


## Permanent line 5

Line 5 is forced to:

```text
MIND THE GAP
```

It is redrawn on every board update, even when the visible text does not change.


## Character set fix

Added missing `Y` character tile and animation assets, required for `SAFE JOURNEY`.


## Full Latin character set

Added printable ASCII characters 32–126, Latvian letters, and common symbols:

```text
ĀČĒĢĪĶĻŅŠŪŽāčēģīķļņšūž
€£°–—×÷
```

Existing approved tiles were left untouched. Missing tiles were generated from the patched Latvian Swis721 font.


## Text assets cleanup

`text_assets.json` has been rebuilt so every displayed board line is 12 symbols or fewer.

Line rules:
```text
1 destination
2 departure time
3 platform / track
4 status / announcement
5 MIND THE GAP
```

`MIND THE GAP` stays permanently on line 5 and is redrawn every update.


## Text assets correction

Removed meaningless `doors` announcement.

Replacements:
```text
DURVIS -> LAIKĀ
DOORS  -> ON TIME
```

All preset board lines remain 12 symbols or fewer.
Line 5 remains permanently `MIND THE GAP`.


## Platform wording correction

Line 3 now uses:

```text
LV: PLATFORMA 1 / PLATFORMA 2
EN: PLATFORM 1 / PLATFORM 2
```

All lines remain 12 symbols or fewer.
Line 5 remains permanently `MIND THE GAP`.
