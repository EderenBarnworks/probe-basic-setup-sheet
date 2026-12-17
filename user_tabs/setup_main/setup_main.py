# -*- coding: utf-8 -*-
"""
Setup sheet tab for Probe Basic and Probe Basic Lathe (QtPyVCP 6 / PySide6)

The whole tab is built in code; the .ui only gives tab name and size.

  [ title ............................ ZOOM-  ZOOM+  RELOAD ]
  [ setup sheet (HTML)       | side panel | WCS G54..G59.3   ]
  [                          | (optional) | DRO rows + 0 /2  ]

* Shows <program>.html next to the loaded G-code file (e.g. a Fusion setup sheet).
  QtWebEngine if available, otherwise a plain QTextBrowser.
* One row per axis with a "calculating" DRO field: type a value or a term
  (12,5/2+3 · /2 · +5 · -=3 · -) and press Enter -> G10 L20 on the active WCS.
* Mills and lathes: axes come from [TRAJ] COORDINATES, lathe from [DISPLAY] LATHE.

INI (all optional):

    [SETUP_SHEET]
    LANGUAGE = en                 # en | de
    AXES = X Z                    # default: [TRAJ] COORDINATES
    BUTTONS = 0 /2                # default buttons for linear axes
    BUTTONS_X = 0                 # per axis; rotary axes and lathe X default to 0
    SHEET_EXT = .html .htm        # files looked for next to the program
    HEADER = 1                    # title + zoom + reload row
    WCS = 1                       # G54..G59.3 buttons
    DRO = 1                       # calculating DRO rows
    COLUMN_WIDTH = 410            # right column (WCS + DRO)
    WEBENGINE = 1                 # 0 = always QTextBrowser
    SOFTWARE_RENDERING = 0        # 1 = Chromium without GPU (remote desktop, weak graphics)
    SIDE_PANEL = my_panel:MyPanel # module:class, own widget between sheet and column
    SIDE_PANEL_PATH = ../my_widgets
    SIDE_PANEL_WIDTH = 400
"""
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
if HIER not in sys.path:
    sys.path.insert(0, HIER)


def ini(abschnitt, name, std=None):
    """Value from the running INI; outside LinuxCNC or if empty: default."""
    try:
        import linuxcnc
        pfad = os.getenv('INI_FILE_NAME')
        if pfad:
            w = linuxcnc.ini(pfad).find(abschnitt, name)
            if w is not None and w.strip() != '':
                return w.split('#')[0].strip()
    except Exception:
        pass
    return std


def schalter(name, std):
    return (ini('SETUP_SHEET', name, std) or std).strip().lower() in ('1', 'true', 'yes', 'on')


# Must be set before QtWebEngine is imported for the first time
if schalter('SOFTWARE_RENDERING', '0'):
    os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu --disable-gpu-compositing')
    os.environ.setdefault('QT_QUICK_BACKEND', 'software')

from qtpy import uic                                                  # noqa: E402
from qtpy.QtCore import QUrl                                          # noqa: E402
from qtpy.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel,  # noqa: E402
                            QPushButton, QTextBrowser, QVBoxLayout, QWidget)

from qtpyvcp.plugins import getPlugin                                 # noqa: E402
from qtpyvcp.utilities import logger                                  # noqa: E402

LOG = logger.getLogger(__name__)
STATUS = getPlugin('status')

HAVE_WEBENGINE = False
if schalter('WEBENGINE', '1'):
    try:
        from qtpy.QtWebEngineWidgets import QWebEngineView
        HAVE_WEBENGINE = True
    except Exception as exc:
        LOG.warning('Setup sheet: QtWebEngine not available (%s) - using QTextBrowser', exc)

TEXTE = {
    'en': {'wcs': 'WCS (TAP)', 'mach': 'MACHINE', 'offsets': 'WORK COORDINATE OFFSETS',
           'hint': 'Tap + Enter sets the work offset. Terms: 12.5/2+3 · /2 · +5 · -=3 · - (sign)',
           'title_none': 'No setup sheet loaded', 'title_missing': 'No setup sheet',
           'no_program': 'No program loaded.',
           'notfound': 'No setup sheet found for:<br><b>{}</b><br><br>Expected: <b>{}.html</b> in the same folder.',
           'reload': 'RELOAD'},
    'de': {'wcs': 'WCS (TIPPEN)', 'mach': 'MASCHINE', 'offsets': 'NULLPUNKTE',
           'hint': 'Tippen + Enter setzt den Nullpunkt. Terme: 12,5/2+3 · /2 · +5 · -=3 · - (Vorzeichen)',
           'title_none': 'Kein Setup-Sheet geladen', 'title_missing': 'Kein Setup-Sheet',
           'no_program': 'Kein Programm geladen.',
           'notfound': 'Kein Setup-Sheet gefunden fuer:<br><b>{}</b><br><br>Erwartet wird <b>{}.html</b> im selben Ordner.',
           'reload': 'NEU LADEN'},
}
T = TEXTE.get((ini('SETUP_SHEET', 'LANGUAGE', 'en') or 'en').lower(), TEXTE['en'])

FONT = '"Probe Basic Bebas Mono"'
STIL = """
QLabel#ss_titel { color: white; font: 16pt %(f)s; }
QPushButton#ss_kopfknopf { font: 14pt %(f)s; min-height: 40px; min-width: 110px; }
QFrame#ss_spalte { background: #353a3f; border-radius: 6px; }
QFrame#ss_spalte QLabel { color: #f2f4f6; background: transparent; font-family: %(f)s; }
QFrame#ss_spalte QPushButton { font: 15pt %(f)s; min-height: 38px; }
QFrame#ss_spalte QPushButton:checked { background: #4aa3e8; color: black; }
""" % {'f': FONT}

ACHSFOLGE = 'XYZABCUVW'
KNOEPFE = {'0': '{a}0', '/2': '{a}[#<_{k}>/2]'}
WCS_NAMEN = ['G54', 'G55', 'G56', 'G57', 'G58', 'G59', 'G59.1', 'G59.2', 'G59.3']


def ist_drehbank():
    return (ini('DISPLAY', 'LATHE', '0') or '0').strip().lower() in ('1', 'true', 'yes')


def achsen():
    """Axis letters, unique, in machine order: [SETUP_SHEET] AXES, else [TRAJ] COORDINATES."""
    roh = (ini('SETUP_SHEET', 'AXES') or ini('TRAJ', 'COORDINATES') or 'XYZ').upper()
    return [a for a in ACHSFOLGE if a in roh] or list('XYZ')


def knoepfe(a):
    """Buttons for one axis: BUTTONS_<A>, else BUTTONS (linear) / '0' (rotary, lathe X)."""
    eigen = ini('SETUP_SHEET', 'BUTTONS_' + a)
    if eigen is None:
        if a in 'ABC' or (a == 'X' and ist_drehbank()):
            eigen = '0'
        else:
            eigen = ini('SETUP_SHEET', 'BUTTONS', '0 /2')
    return [b for b in eigen.split() if b in KNOEPFE]


try:
    import ausdruck
    from qtpyvcp.widgets.input_widgets.dro_line_edit import DROLineEdit
    from qtpyvcp.widgets.display_widgets.dro_label import DROLabel
    from qtpyvcp.actions.machine_actions import issue_mdi

    class RechenDRO(DROLineEdit):
        """DROLineEdit that evaluates terms (comma as decimal point allowed)."""

        def evaluate_(self):
            try:
                try:
                    alt = float(str(self.orig_value).replace(',', '.'))
                except ValueError:
                    alt = None
                self.setText('%.4f' % ausdruck.berechne(self.text(), alt))
            except Exception as x:
                LOG.warning('Term "%s" not valid: %s', self.text(), x)
                self.setText(str(self.orig_value))
except Exception:
    RechenDRO = None
    issue_mdi = None
    LOG.exception('Calculating DRO fields not available')


class UserTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        uic.loadUi(os.path.join(HIER, os.path.splitext(os.path.basename(__file__))[0] + '.ui'), self)
        self.setStyleSheet(STIL)
        self.sheet_path = None
        self.zoom = 1.0

        lay = self.layout() or QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)

        self.title = QLabel(T['title_none'], objectName='ss_titel')
        if schalter('HEADER', '1'):
            kopf = QHBoxLayout()
            kopf.addWidget(self.title, 1)
            for txt, ruf in (('ZOOM -', lambda: self._set_zoom(self.zoom - 0.1)),
                             ('ZOOM +', lambda: self._set_zoom(self.zoom + 0.1)),
                             (T['reload'], self._reload)):
                b = QPushButton(txt, objectName='ss_kopfknopf')
                b.clicked.connect(ruf)
                kopf.addWidget(b)
            lay.addLayout(kopf)

        zeile = QHBoxLayout()
        zeile.setSpacing(6)
        lay.addLayout(zeile, 1)

        if HAVE_WEBENGINE:
            self.view = QWebEngineView(self)
        else:
            self.view = QTextBrowser(self)
            self.view.setOpenExternalLinks(False)
            self.view.setStyleSheet('QTextBrowser { background: white; color: black; }')
        zeile.addWidget(self.view, 1)

        if ini('SETUP_SHEET', 'SIDE_PANEL'):
            try:
                zeile.addWidget(self._seitenpanel())
            except Exception:
                LOG.exception('Side panel not loaded')

        if schalter('WCS', '1') or (schalter('DRO', '1') and RechenDRO is not None):
            try:
                zeile.addWidget(self._spalte())
            except Exception:
                LOG.exception('WCS/DRO column not built')

        self._show_message(T['no_program'])
        try:
            STATUS.file.notify(self.onFileLoaded)
        except Exception as exc:
            LOG.error('Setup sheet: cannot follow program changes: %s', exc)

    # ------------------------------------------------------------------ side panel
    def _seitenpanel(self):
        modul, _, klasse = ini('SETUP_SHEET', 'SIDE_PANEL').partition(':')
        pfad = ini('SETUP_SHEET', 'SIDE_PANEL_PATH')
        if pfad:
            pfad = os.path.normpath(os.path.join(HIER, pfad))
            if pfad not in sys.path:
                sys.path.insert(0, pfad)
        cls = getattr(__import__(modul.strip()), (klasse or 'Panel').strip())
        self.seitenpanel = cls(self)
        self.seitenpanel.setFixedWidth(int(ini('SETUP_SHEET', 'SIDE_PANEL_WIDTH', '400')))
        return self.seitenpanel

    # ------------------------------------------------------------------ WCS + DRO column
    def _spalte(self):
        f = QFrame(self, objectName='ss_spalte')
        f.setFixedWidth(int(ini('SETUP_SHEET', 'COLUMN_WIDTH', '410')))
        v = QVBoxLayout(f)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(8)
        kopf = QLabel(T['offsets'])
        kopf.setStyleSheet('font-size: 14pt;')
        v.addWidget(kopf)

        if schalter('WCS', '1'):
            g = QGridLayout()
            g.setSpacing(4)
            self.wcs_knoepfe = []
            for i, name in enumerate(WCS_NAMEN):
                b = QPushButton(name)
                b.setCheckable(True)
                b.clicked.connect(lambda _=False, n=name: self._mdi(n))
                self._bind(b)
                g.addWidget(b, i // 3, i % 3)
                self.wcs_knoepfe.append(b)
            v.addLayout(g)
            try:
                STATUS.g5x_index.notify(self._wcs_aktiv)
                self._wcs_aktiv(STATUS.stat.g5x_index)
            except Exception:
                LOG.debug('Active WCS not shown', exc_info=True)

        if schalter('DRO', '1') and RechenDRO is not None:
            v.addLayout(self._dro_zeilen())
        v.addStretch(1)
        return f

    def _wcs_aktiv(self, index):
        for i, b in enumerate(self.wcs_knoepfe, 1):
            b.setChecked(i == int(index or 0))

    def _dro_zeilen(self):
        g = QGridLayout()
        g.setHorizontalSpacing(6)
        for c, t in enumerate(['', T['wcs'], T['mach'], '', '']):
            l = QLabel(t)
            l.setStyleSheet('font-size: 12pt;')
            g.addWidget(l, 0, c)
        stil_dro = ('border: 1px solid rgb(235,235,235); border-radius: 5px; color: black; '
                    'background: rgb(235,235,235); font: 17pt %s;' % FONT)
        self.dro = {}
        liste = achsen()
        for r, a in enumerate(liste, 1):
            nr = ACHSFOLGE.index(a)
            l = QLabel(a)
            l.setStyleSheet('font-size: 20pt;')
            d = RechenDRO(self)
            d.setProperty('axisNumber', nr)
            d.setProperty('referenceType', 1)
            d.setProperty('virtualInputType', 'number')
            d.setMinimumSize(120, 38)
            d.setStyleSheet('RechenDRO {%s}' % stil_dro)
            m = DROLabel(self)
            m.setProperty('axisNumber', nr)
            m.setProperty('referenceType', 0)
            m.setMinimumSize(95, 38)
            m.setStyleSheet('DROLabel {%s color: #555; font-size: 13pt;}' % stil_dro)
            g.addWidget(l, r, 0)
            g.addWidget(d, r, 1)
            g.addWidget(m, r, 2)
            for c, txt in enumerate(knoepfe(a), 3):
                b = QPushButton(txt)
                b.setMinimumSize(55, 38)
                b.setMaximumWidth(60)
                bf = KNOEPFE[txt].format(a=a, k=a.lower())
                b.clicked.connect(lambda _=False, w=bf: self._setze(w))
                self._bind(b)
                g.addWidget(b, r, c)
            self.dro[a] = d
        hinweis = QLabel(T['hint'])
        hinweis.setWordWrap(True)
        hinweis.setStyleSheet('font-size: 10pt; color: #d0d4d8; font-family: sans-serif;')
        g.addWidget(hinweis, len(liste) + 1, 0, 1, 5)
        return g

    def _bind(self, b):
        try:
            issue_mdi.bindOk(widget=b)
        except Exception:
            pass

    def _mdi(self, befehl):
        if issue_mdi is not None:
            issue_mdi(befehl)

    def _setze(self, wort):
        self._mdi('G10 L20 P%d %s' % (STATUS.stat.g5x_index, wort))

    # ------------------------------------------------------------------ sheet
    def onFileLoaded(self, fpath):
        if not fpath:
            return
        root = os.path.splitext(os.path.abspath(fpath))[0]
        exts = (ini('SETUP_SHEET', 'SHEET_EXT', '.html .htm') or '.html .htm').split()
        for ext in exts + [e.upper() for e in exts]:
            if os.path.isfile(root + ext):
                self._load(root + ext)
                return
        self.sheet_path = None
        self.title.setText(T['title_missing'])
        self._show_message(T['notfound'].format(fpath, os.path.basename(root)))

    def _load(self, path):
        self.sheet_path = path
        self.title.setText(os.path.basename(path))
        url = QUrl.fromLocalFile(path)
        if HAVE_WEBENGINE:
            self.view.setUrl(url)
            self.view.setZoomFactor(self.zoom)
        else:
            self.view.setSearchPaths([os.path.dirname(path)])
            self.view.setSource(url)
        LOG.info('Setup sheet loaded: %s', path)

    def _reload(self):
        if self.sheet_path:
            self._load(self.sheet_path)

    def _set_zoom(self, wert):
        groesser = wert > self.zoom
        self.zoom = max(0.3, min(3.0, round(wert, 2)))
        if HAVE_WEBENGINE:
            self.view.setZoomFactor(self.zoom)
        elif groesser:
            self.view.zoomIn(1)
        else:
            self.view.zoomOut(1)

    def _show_message(self, text):
        self.view.setHtml("<html><body style='background:#33393b;color:#ddd;font-family:sans-serif;"
                          "font-size:16pt;padding:20px'>%s</body></html>" % text)
