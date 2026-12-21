# Web apps

Each folder here is one web app: a self-contained `index.html` (markup, style and script inline)
and a web app `manifest.json`. There is no build step and no package dependency.

## Apps

| Folder | Name |
|--------|------|
| `dice` | Dice Roller |
| `ebirds` | eBirds Flappy |
| `eblocks` | eBlocks Puzzle |
| `ebot` | eBot AI Assistant |
| `ebuffer` | eBuffer Clipboard |
| `ecal` | eCalendar |
| `echat` | eChat Messenger |
| `echess` | eChess |
| `eclock` | eClock World Time |
| `econverter` | eConverter |
| `ecrush` | eCrush Match-3 |
| `efiles` | eFiles Manager |
| `egallery` | eGallery |
| `emusic` | eMusic Player |
| `enote` | eNote |
| `epaint` | ePaint Canvas |
| `epdf` | ePDF Viewer |
| `eplay` | ePlay Video |
| `eride` | eRide Transport |
| `esocial` | eSocial Network |
| `esurfer` | eSurfer Browser |
| `etimer` | eTimer Pomodoro |
| `etools` | eTools Dev Kit |
| `etrack` | eTrack Tasks |
| `etravel` | eTravel Planner |
| `evideo` | eVideo Editor |
| `eviewer` | eViewer Image |
| `evirustower` | eVirus Tower Defense |
| `eweb` | eWeb Inspector |
| `ezip` | eZip Archive |
| `minesweeper` | Minesweeper |
| `snake` | Snake Game |
| `tetris` | Tetris |

The names are the `name` field of each `manifest.json`.

Eighteen of these share the same template and the same feature script (Copy to Clipboard, Search
Web, Word Count, Shuffle Text): `ebot`, `ebuffer`, `ecal`, `echat`, `efiles`, `egallery`,
`emusic`, `epdf`, `eplay`, `eride`, `esocial`, `esurfer`, `etools`, `etravel`, `evideo`,
`eviewer`, `eweb`, `ezip`.

Every `index.html` registers a `service-worker.js`, but no app folder contains one yet, so the
apps do not work offline. The manifests reference `icon-192.png` and `icon-512.png`, which are not
in the folders either.

## Open or serve an app

Serve the folder over HTTP and open an app by its folder name:

```bash
python3 -m http.server 8000 --directory web-apps
# then open http://localhost:8000/<app>/
```

Copy to Clipboard needs the Clipboard API, which browsers provide only on `https://` and
`localhost` pages.

## Deployment

`.github/workflows/build-web-apps.yml` runs on pushes to `master` that change `web-apps/**`. It
copies each folder to `<app>/` in a GitHub Pages site.

## Tests

The apps with a regression test have a `tests/test_<app>_web.py`. Each one runs the page's inline
script in Node.js with a small DOM stub and is skipped when Node.js is not installed:

```bash
python3 -m pip install pytest
python3 -m pytest tests/test_*_web.py -v
```

`tests/test_web_apps.py` checks the manifest and HTML structure of every app. It is not run in CI
and currently fails on the missing service workers described above.
