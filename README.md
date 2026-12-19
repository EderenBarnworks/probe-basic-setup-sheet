# Probe Basic – Setup Sheet tab with calculating DROs

A user tab for [Probe Basic](https://github.com/kcjengr/probe_basic) **and Probe Basic Lathe**
(LinuxCNC, QtPyVCP 6 on PySide6). Built for a retrofitted Fehlmann Picomax P100 mill ("Wully")
and a lathe ("Ditte").

![Setup sheet tab on a 4-axis mill](docs/setup_sheet.png)

![Same tab on Probe Basic Lathe, German](docs/setup_sheet_lathe.png)

## What it does

- **Setup sheet:** when a G-code file is loaded, `<same name>.html` from the same folder is
  shown – e.g. the setup sheet Fusion writes next to the program. Zoom and reload buttons.
  Uses QtWebEngine; without it, a plain QTextBrowser.
- **Work offsets:** G54 … G59.3 buttons, the active one highlighted.
- **Calculating DRO fields**, one row per axis from `[TRAJ] COORDINATES` – XYZ, XYZA, XZ …
  Tap the WCS field, type a value or a term, press Enter → `G10 L20` on the active WCS.

  | Input       | Result                                  |
  |-------------|-----------------------------------------|
  | `12,5/2+3`  | 9.25 (comma or dot as decimal point)    |
  | `/2`, `*2`, `+5` | continue from the current value    |
  | `-=3`       | current value minus 3 (`-3` stays minus three) |
  | `-`         | flip the sign                           |
  | `sqrt()`, `abs()`, `sin/cos/tan()` (degrees), `atan()`, `pi` | allowed |

  ![Typing a term](docs/dro_terms.png)

  The parser (`ausdruck.py`) uses Python's `ast` with a whitelist – no `eval()`.
- Buttons **0** and **/2** per axis (`/2` halves the current position – handy after touching off both sides).
- **Optional side panel:** your own widget between sheet and offsets column.

The whole tab is built in code; the `.ui` only gives tab name and size. So it does not depend
on the stock setup tab of Probe Basic or Probe Basic Lathe.

Two example sheets to try are in `examples/` (put a G-code file with the same name next to them).

## Requirements

- LinuxCNC 2.9.x, Probe Basic / Probe Basic Lathe on PySide6, QtPyVCP 6.x
  (tested: Debian 13, LinuxCNC 2.9.10, QtPyVCP 6.0.7)
- QtWebEngine recommended (falls back to QTextBrowser)

## Install

1. Copy `user_tabs/setup_main` into your config's `user_tabs` folder (back up what's there).
   If your existing tab has another name (e.g. `setup_sheet`), either remove it or rename
   folder, `.py` and `.ui` the same way. The tab label is `windowTitle` in the `.ui`.
2. Your INI must point Probe Basic to that folder:

   ```ini
   [DISPLAY]
   USER_TABS_PATH = user_tabs/
   ```
3. Optional settings – everything has a default:

   ```ini
   [SETUP_SHEET]
   LANGUAGE = en                 # en | de
   AXES = X Z                    # default: [TRAJ] COORDINATES
   BUTTONS = 0 /2                # default buttons for linear axes
   BUTTONS_X = 0                 # per axis (BUTTONS_A, BUTTONS_Z …)
   SHEET_EXT = .html .htm        # files looked for next to the program
   HEADER = 1                    # title + zoom + reload row
   WCS = 1                       # G54..G59.3 buttons
   DRO = 1                       # calculating DRO rows
   COLUMN_WIDTH = 410            # right column (WCS + DRO)
   WEBENGINE = 1                 # 0 = always QTextBrowser
   SOFTWARE_RENDERING = 0        # 1 = Chromium without GPU (remote desktop, black sheet)
   SIDE_PANEL = my_panel:MyPanel # module:class – leave out for no panel
   SIDE_PANEL_PATH = ../my_widgets
   SIDE_PANEL_WIDTH = 400
   ```

   Defaults: rotary axes (A/B/C) get only **0**; on a lathe (`[DISPLAY] LATHE = 1`)
   X gets only **0**. In diameter mode (G7) LinuxCNC reads the X value as a diameter.
   The side panel class is called as `MyPanel(parent)`.

## Notes

- If the calculating DRO fields can't be loaded, the tab still shows sheet and WCS buttons.
- If the sheet stays black (remote desktop, weak graphics) and `SOFTWARE_RENDERING = 1` doesn't help,
  the WebEngine flags must be set before Probe Basic creates its QApplication, e.g. in a small
  wrapper script used as `[DISPLAY] DISPLAY = …` that sets `QTWEBENGINE_CHROMIUM_FLAGS="--disable-gpu --disable-gpu-compositing"`
  and `QT_QUICK_BACKEND=software`, imports `PySide6.QtWebEngineWidgets` and then runs the original start script.
- Shared as is. Issues and pull requests are welcome, but there's no promise of support.

## Deutsch (kurz)

Setup-Sheet-Reiter für Probe Basic und Probe Basic Lathe: zeigt die zum Programm gehörende
HTML-Datei, Nullpunkt-Knöpfe und rechnende DRO-Felder (Terme wie in Fusion, Komma erlaubt).
Alles per `[SETUP_SHEET]` in der INI einstellbar, Oberfläche mit `LANGUAGE = de` auf Deutsch.

## License

GPL-3.0 (see `LICENSE`), like Probe Basic and QtPyVCP.
