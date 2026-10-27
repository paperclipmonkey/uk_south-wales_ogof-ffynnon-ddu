# Ogof Draenen route planner

[![Ogof Draenen in 3D beneath the ground, from above the Blorenge. Click to open the route planner.](images/preview.jpg)](https://paperclipmonkey.github.io/ogof-draenen-route-planner/)

## **[Open the route planner →](https://paperclipmonkey.github.io/ogof-draenen-route-planner/)**

**Ogof Draenen**, under the hill at Pwll Du near Blaenavon, South
Wales, in 3D beneath the ground, with turn-by-turn routes through the
cave. The site has the cave under the Welsh Government's LiDAR ground
and satellite imagery, a route planner between any two places, ready-made
routes from the entrance, and the survey data. It's rebuilt from this
repository every time it changes, and it works offline on a phone, so
it can go underground.

It's made from the Oxford University Cave Club's
[Ogof Draenen survey data](https://www.oucc.org.uk/surveys/surveys%20and%20data%20-%20draenen/survex/draenen_survex_data.htm),
and the 3D view started as the one made for the
[Swildons Hole survey](https://github.com/CaveSurveying/uk_mendips_swildons-hole).

| On the site | |
|---|---|
| [The landing page](https://paperclipmonkey.github.io/ogof-draenen-route-planner/) | The ready-made routes from the entrance, how to use it underground, the data and the credits. |
| [3D view and route planner](https://paperclipmonkey.github.io/ogof-draenen-route-planner/3d/) | The cave beneath the ground; **Routes** under the title for the way between any two places. |
| [Entrance to Big Country](https://paperclipmonkey.github.io/ogof-draenen-route-planner/3d/#from=Entrance&to=Big%20Country) | An example route: the address keeps the route and the step, so routes can be shared. |
| [OD2.3d](https://paperclipmonkey.github.io/ogof-draenen-route-planner/data/OD2.3d), [Grade2.zip](https://paperclipmonkey.github.io/ogof-draenen-route-planner/data/Grade2.zip) | OUCC's survey data, as published. |

## What's surveyed

The survey is **48.2 km** of centreline with **89 m** of vertical range,
fixed at the entrance at SO 24650 11750, 380 m. It's OUCC's processed
survey of the whole cave from **November 2003**, so it has none of the
passages found since (the cave is now much longer), and it's a
centreline only: no passage walls, cross-sections or splays.

## The route planner

[![A step of the route from the entrance to Big Country: the way on in blue, the way not to take in red, and the junction from above on the step card.](images/route.jpg)](https://paperclipmonkey.github.io/ogof-draenen-route-planner/3d/#from=Entrance&to=Big%20Country&step=6)

**Routes**, under the title, finds the way between any two named places:
the shortest way through the survey's centreline. It's the
[Swildons route cards](https://github.com/CaveSurveying/uk_mendips_swildons-hole/tree/main/tools/routes)
brought into the 3D view.

- **The whole route** first: the route from side on with its length,
  climbs and drops, height range and the passages it goes through. A
  **height profile** of the way, with the steps on it (point at it to see
  the place in 3D), and a **curtain** hung from the route in 3D,
  coloured by altitude, so the climbs and drops show from any angle.
- **Turn by turn:** *Next* and *Back* (or the arrow keys, or a swipe on
  the step card) step through it. Each step flies to the junction from
  behind and above, facing the way you arrive, so a right turn goes off
  to the right: the way on in blue, the ways not to take in red.
- **The junction from above:** each step card has a small plan of the
  junction, turned so the way you arrive comes up from the bottom: the
  way on with its arrowhead, the ways not to take ending in a cross, and
  the survey nearby. Easier to read at a glance than the 3D.
- **The steps** are worked out from the survey as the Swildons route
  cards' are: every junction with a side passage of 10 m or more is a
  decision, with the turn (straight on, bear, turn, sharply back), up or
  down over the next 10 m, the next passage it leads towards and where
  the ways not taken lead. Steep drops and climbs of 3 m or more, and
  the passages entered, are steps too.
- **I'm somewhere else:** there's no GPS underground, so if you're not
  where the route says, tap the passage on the 3D view (or pick it) and
  the route is worked out again from there.
- **Print:** the printer button (or the browser's Print) prints the
  route as a card, black on white: the numbers, a plan of the way with
  the steps numbered, the profile, and every step with its junction and
  directions.

> The directions describe the survey's geometry, and this is a coarse,
> old centreline with long legs, so treat them as a guide to the shape of
> the way rather than the passage as it feels. Never depend on a phone
> underground: take the printed card, and someone who knows the way.

## Underground

- **Offline.** Everything the page needs is in the repository (three.js
  and the font in `tools/model3d/vendor/`), and a service worker keeps
  the whole page on the phone once it has been opened with a signal; the
  chip under the title says *Works offline* when it has. Satellite tiles
  are kept as they're seen. Add it to the home screen as an app.
- **Battery.** It only draws when something changes, so a still page
  costs next to nothing, route open or not: the route's dashes move for a
  few seconds after each step, to show the way it goes, then stop. While
  a route is open the screen is kept awake.
- **On a phone** the route panel is a sheet: pull its handle up for the
  pickers, profile and steps, up again for nearly the whole screen, or
  down to just the step and its buttons, which are big enough for
  gloves. The view is centred in the part of the screen the sheet leaves
  clear.
- **Compass mode:** tap the compass and the view turns with the way the
  phone is facing, as in a map app, so turning round turns the survey
  with you (iPhones ask for permission the first time). Phone compasses
  wander by 10–20°, and more near metal such as the scaffolded entrance
  shafts, so trust the step's left and right over it.

## Moving around in 3D

Drag to turn the model, right-drag (or two fingers) to move sideways.
Scrolling zooms towards whatever is under the pointer and, close in,
carries on forward through the cave, so you can travel along a passage.
Double-click (or double-tap) the cave to centre the view on the station
nearest the pointer. Drag **the compass** sideways to turn the model
and up or down to tilt it; tap it to face north (or, on a phone, for
compass mode).

## Building the site

```bash
python3 -m tools.site              # writes site/
python3 -m http.server -d site     # then open http://localhost:8000
```

It needs only Python 3, no packages. Set `CHROMIUM` to a Chrome or
Chromium binary for the landing page's preview still. GitHub Actions
builds the site on every push to `main` and publishes it to GitHub
Pages ([`.github/workflows/pages.yml`](.github/workflows/pages.yml)).
Offline use and compass mode need the page over https or localhost.

| File | What it is |
|---|---|
| `data/OD2.3d`, `data/Grade2.zip` | OUCC's survey data, copied unchanged. |
| `data/names.json` | Passage names, by the top-level survey name in `OD2.3d`. |
| `lidar/` | The LiDAR, fetched once and kept, averaged to 4 m. |
| `tools/site/` | Builds `site/`: the landing page, the 3D view and the data. |
| `tools/model3d/__main__.py` | Reads the survey, fetches the LiDAR if it isn't in `lidar/`, writes `site/3d/`. |
| `tools/model3d/formats.py` | Readers for Survex `.3d` (v3 to v8), Therion `.lox` and GeoTIFF. Plain Python. |
| `tools/model3d/viewer.html` | The 3D view and route planner: one page, no build step. |
| `tools/model3d/vendor/` | three.js 0.160.0 and the Inter font, so the page needs nothing from the internet. |
| `tools/model3d/static/` | The service worker template, the app manifest and icons. |

## The data

The survey is OUCC's Survex data for the whole cave, copied unchanged
into `data/`:

| File | What it is |
|---|---|
| `data/OD2.3d` | The whole cave, processed by Survex (20 November 2003). The 3D view and routes are made from this. |
| `data/Grade2.zip` | The Grade 2 survey data (`.svx` files). |

OUCC: *"These data are freely downloadable. If you publish them, or a
survey derived from them, please acknowledge the source of the data."*
The site credits them, and anything made from this repository should
too.

The zip can't be reprocessed on its own: `OD2.svx` includes `Defaults`,
`Fixes`, `links`, `linkfixes` and `BCRA2`, which aren't in it, and the
data uses `.` in station names, which current Survex reads as a survey
separator. So the site uses `OD2.3d`, an old (version 3) `.3d` file;
`tools/model3d/formats.py` reads it, and gives the same legs and stations
as Survex's own `dump3d`.

**Passage names** are in `data/names.json`, keyed by the top-level survey
name in `OD2.3d` and taken from the headers and file names of the Grade 2
data. Each is labelled at the station nearest the middle of its surveys,
and the routes use them to say which passage you're in and where side
passages lead. Add or correct them there.

**The ground** is the Welsh Government's 1 m LiDAR terrain model (DTM,
2020–22), from the
[DataMapWales tile catalogue](https://datamap.gov.wales/layers/geonode:welsh_government_lidar_tile_catalogue_2020_2023),
covering the cave plus 250 m around it and averaged to 4 m. (The
Environment Agency's LiDAR covers England only.) The tool fetches the
1 km tiles the first time and keeps the result in `lidar/`. It lines up
well: the survey's entrance is fixed at 380 m, and the LiDAR there is
378.9 m.

**Lining up the imagery:** the survey is on the National Grid, in the
SO square; the imagery (Esri World Imagery, loaded by the page) is on
Web Mercator. The tool converts with the Ordnance Survey's formulae and a
Helmert shift, good to a few metres.

## Credits

- **Survey:** Ogof Draenen survey data, Oxford University Cave Club and
  the many clubs and cavers who surveyed the cave (named in the headers
  of the `.svx` files),
  [oucc.org.uk](https://www.oucc.org.uk/surveys/surveys%20and%20data%20-%20draenen/survex/draenen_survex_data.htm).
- **Ground:** Welsh Government LiDAR 2020–22, © Welsh Government,
  [Open Government Licence v3](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- **Imagery:** © Esri, Maxar, Earthstar Geographics and the GIS User
  Community.
- **Software:** [three.js](https://threejs.org/) (MIT) and the
  [Inter](https://rsms.me/inter/) font (SIL Open Font License), copied
  into `tools/model3d/vendor/` with their licences.
- The code is GPL-3.0, as in the Swildons Hole repository it comes from.
