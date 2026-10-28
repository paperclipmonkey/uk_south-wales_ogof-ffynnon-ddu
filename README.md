# Ogof Ffynnon Ddu route planner (demo)

![Ogof Ffynnon Ddu in 3D beneath the ground at Penwyllt.](images/preview.jpg)

**Ogof Ffynnon Ddu**, under Penwyllt in the Upper Swansea Valley, in 3D
beneath the ground, with turn-by-turn routes through the cave: the
[Ogof Draenen route planner](https://github.com/paperclipmonkey/ogof-draenen-route-planner)
run on South Wales Caving Club's
[OFD centreline survey](http://www.clipstone1.plus.com/survey3D.htm).

**A local demo, not for publishing.** The survey is SWCC's copyright and
their page gives no licence to republish it, so ask SWCC before putting
this, or anything made from it, online.

```bash
python3 -m tools.site              # writes site/
python3 -m http.server -d site     # then open http://localhost:8000
```

It needs only Python 3. Set `CHROMIUM` to a Chrome or Chromium binary for
the preview image.

## What's in it

The survey is SWCC's `OFDCPT.3d` (updated 2022, with sump and date
information): **62.3 km** of centreline and **336 m** of vertical range,
on full National Grid coordinates. It includes the surface surveys and
some digs and other caves nearby. The ground is the Welsh Government's 1 m
LiDAR (2020–22), averaged to 4 m. It agrees with the survey's entrances to
within 2 m.

Ready-made routes on the landing page:

- the through trips: Top Entrance to Cwm Dwr, Top Entrance to OFD I, and
  Cwm Dwr to OFD I;
- from the entrances to OFD III, Crystal Canal and the OFD I sumps.

Or pick any two places in the 3D view. Everything else (the steps, the
profile, the junction plans, print, offline use, compass mode) is as in the
Draenen planner.

## How it differs from Draenen

- **Names.** `OFDCPT.3d` names its stations with SWCC's codes (`bcms12`,
  `1bcws30`), not passages, so [`data/names.json`](data/names.json) holds
  only what the data and SWCC's plan give:
  - the **seven entrances**, by station, named and placed as in the plan's
    title block. Four of them (Cwm Dwr II and III, Ogof y Dynion and Twll
    Gwynt Oer) don't join the surveyed cave in this file, so they're
    labelled but can't be routed to;
  - the **surveys the file names**: the sumps, Deep Passage, Crystal Canal
    and the OFD III aven;
  - **parts of the cave by station code**: `1bc…` is OFD I, `cd…` is
    Cwm Dwr.

  The steps therefore say "towards OFD I" rather than naming passages.
  Adding names there (a survey, or a regular expression over station codes)
  makes the routes much better.
- **Sumps.** The sump surveys are marked in `names.json`. Routes never go
  through one if there's another way. Each sump is a place at its dry end,
  and places only reachable through one (Deep Passage) aren't places to go.
- **Several entrances**, listed first in the route pickers.

## Credits

- **Survey:** Ogof Ffynnon Ddu centreline survey, © South Wales Caving
  Club and the cavers who surveyed the cave,
  [clipstone1.plus.com](http://www.clipstone1.plus.com/survey3D.htm).
- **Ground:** Welsh Government LiDAR 2020–22, © Welsh Government,
  [Open Government Licence v3](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- **Imagery:** © Esri, Maxar, Earthstar Geographics and the GIS User
  Community.
- **Software:** [three.js](https://threejs.org/) (MIT) and
  [Inter](https://rsms.me/inter/) (SIL Open Font License). The code is
  GPL-3.0, from the Ogof Draenen route planner and the Swildons Hole 3D
  view before it.
