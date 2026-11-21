# Ogof Ffynnon Ddu

[![Ogof Ffynnon Ddu in 3D beneath the ground at Penwyllt, coloured by altitude. Click to open the 3D view and route planner.](images/preview.jpg)](https://paperclipmonkey.github.io/uk_south-wales_ogof-ffynnon-ddu/)

## **[Open the 3D view and route planner →](https://paperclipmonkey.github.io/uk_south-wales_ogof-ffynnon-ddu/)**

**Ogof Ffynnon Ddu**, under Penwyllt in the Upper Swansea Valley, South
Wales, in 3D beneath the Welsh Government's LiDAR ground and satellite
imagery, with turn-by-turn routes through the cave that work offline
underground. It's made from South Wales Caving Club's
[OFD centreline survey](http://www.clipstone1.plus.com/survey3D.htm),
used with their permission.

| | |
|---|---|
| **[The site](https://paperclipmonkey.github.io/uk_south-wales_ogof-ffynnon-ddu/)** | The landing page, with the through trips and other ready-made routes. |
| **[The 3D view](https://paperclipmonkey.github.io/uk_south-wales_ogof-ffynnon-ddu/3d/)** | The cave beneath the ground; **Routes**, under the title, for the way between any two places. |
| **[Top Entrance to OFD I](https://paperclipmonkey.github.io/uk_south-wales_ogof-ffynnon-ddu/3d/#from=Top%20Entrance&to=OFD%20I%20Entrance)** | A through trip: the address keeps the route and the step, so routes can be shared. |
| **[OFDCPT.3d](https://paperclipmonkey.github.io/uk_south-wales_ogof-ffynnon-ddu/data/OFDCPT.3d)** | SWCC's survey, as published, for Aven. |

| | |
|---|---|
| **62.3 km** surveyed | **336 m** deep |
| **Seven entrances**, three joined to the surveyed cave | Top Entrance, Cwm Dwr and OFD I |

**Access:** OFD needs a permit, and its keys come from South Wales Caving
Club. The arrangements change, so they aren't given here: see
[SWCC's Access to OFD page](https://www.swcc.org.uk/joomla-swcc/caving/local-caves-access/2-uncategorised/79-access-to-ofd).
Every page links there.

## The route planner

[![A step of the through trip from Top Entrance to OFD I: the way on in cyan, the ways not to take in red, the junction from above on the step card.](images/route.jpg)](https://paperclipmonkey.github.io/uk_south-wales_ogof-ffynnon-ddu/3d/#from=Top%20Entrance&to=OFD%20I%20Entrance&step=4)

**Routes** finds the shortest way through the survey between any two
named places, with ready-made routes on the landing page: the through
trips (Top Entrance to Cwm Dwr, Top Entrance to OFD I, Cwm Dwr to OFD I),
and from the entrances to OFD III, Crystal Canal and the OFD I sumps.

- **The whole route** first: its length, climbs and drops, a height
  profile, and a curtain hung from it in 3D.
- **Turn by turn:** each junction from behind and above, the way on in
  blue and the ways not to take in red, with a plan of the junction on
  the step card, which way to turn, up or down, and where the ways not
  taken lead. Steps keep the zoom you've chosen; touching the view stops
  any move.
- **I'm somewhere else:** tap the passage you're in and it routes again
  from there.
- **Print** the route as a card; **share** it, as the address keeps the
  route and the step.
- **Underground:** open it once with a signal and it works offline. It
  only draws when something changes, to save battery, and the compass can
  turn the survey as you turn.
- **In AR** on an iPhone or iPad: the route floating above a base on the
  floor or a table, drawn as on screen (gold dashes running along it, the
  curtain and posts beneath it, the step you're on and the ways not to
  take, and the names), turned to north.

> The routes haven't all been checked underground: they mostly take the
> shortest way through the survey.

## How it reads OFD

- **Names.** `OFDCPT.3d` names its stations with SWCC's codes (`bcms12`,
  `1bcws30`), not passages, so the names of the entrances and passages come
  from SWCC's survey and SWCC members. Four entrances (Cwm Dwr II and III,
  Ogof y Dynion and Twll Gwynt Oer) don't join the surveyed cave in this
  file, so they're labelled but can't be routed to.
- **Sumps** are marked in `names.json`. Routes never go through one if
  there's another way. Each sump is a place at its dry end, and places
  only reachable through one (Deep Passage) aren't places to go.
- **The ground** is the Welsh Government's 1 m LiDAR (2020–22), averaged
  to 4 m and kept in [`lidar/`](lidar/). It agrees with the survey's
  entrances to within 2 m.

## Where the 3D data comes from

Everything underground comes from one file, **`OFDCPT.3d`**, South Wales
Caving Club's centreline survey of the whole cave, processed by Survex. It's
published on [Brian Clipstone's OFD Survex page](http://www.clipstone1.plus.com/survey3D.htm),
his own site rather than SWCC's official one, [swcc.org.uk](https://www.swcc.org.uk/).
The page says it was updated 16 June 2022, and the copy here was the same
as the published one on 21 November 2026. It's used with SWCC's permission,
given in October 2026, credited to them with a link back. It's in
[`data/`](data/) exactly as downloaded, and the site offers it for
download for Aven.

It isn't in any of the Cave Registry's Subversion repositories, so there's
no history to sync here. Instead, a weekly check
([`.github/workflows/survey-check.yml`](.github/workflows/survey-check.yml))
compares the published file with the copy here and opens an issue when
it changes, to be checked and brought in by hand.

The ground is the Welsh Government's LiDAR, and the imagery Esri's (see
Credits). SWCC's drawn survey isn't part of this repository or the site.

## Building

```bash
pip install -r requirements.txt     # cave-viewer, the 3D view's build
python3 -m tools.site              # writes site/
python3 -m http.server -d site     # then open http://localhost:8000
```

The 3D view and route planner are built by
[cave-viewer](https://github.com/CaveSurveying/cave-viewer), the viewer
shared with other caves' repos, as [`caves.json`](caves.json) configures
it; the landing page is this repo's own (`tools/site`). Set `CHROMIUM` to
a Chrome binary for the preview image. GitHub Actions builds the site on every push to `main` and
publishes it to GitHub Pages ([`.github/workflows/pages.yml`](.github/workflows/pages.yml)).

## Credits

- **Survey:** Ogof Ffynnon Ddu centreline survey (`OFDCPT.3d`),
  © South Wales Caving Club and the cavers who surveyed the cave, used
  with permission, [clipstone1.plus.com](http://www.clipstone1.plus.com/survey3D.htm).
  It's SWCC's: the code's licence doesn't cover it.
- **Ground:** Welsh Government LiDAR 2020–22, © Welsh Government,
  [Open Government Licence v3](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- **Imagery:** © Esri, Maxar, Earthstar Geographics and the GIS User
  Community.
- **Software:** the code is GPL-3.0 ([`LICENSE`](LICENSE)), from the
  [Ogof Draenen route planner](https://github.com/paperclipmonkey/draenen)
  and the [Swildons Hole](https://github.com/CaveSurveying/uk_mendips_swildons-hole)
  3D view before it, with [three.js](https://threejs.org/) (MIT) and
  [Inter](https://rsms.me/inter/) (SIL Open Font Licence).
