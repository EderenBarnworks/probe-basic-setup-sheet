# -*- coding: utf-8 -*-
"""
Wully - Terme in Zahlenfeldern                                    (13.12.2026)

Sicherer Rechner (nur Zahlen, + - * / ** %, Klammern, wenige Funktionen),
Komma als Dezimaltrenner erlaubt. Bedienung wie EvalLineEdit von QtPyVCP:

  12.5/2+3   -> 9.25
  /2  *2  +5 -> mit dem bisherigen Wert weiterrechnen (wenn einer da ist)
  -=3        -> 3 vom bisherigen Wert abziehen  ('-3' bleibt minus drei)
  -          -> Vorzeichen umdrehen

Funktionen: sqrt, abs, sin, cos, tan (Grad), atan (Grad), pi.
"""
import ast
import math
import operator

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod}
_FUNK = {'sqrt': math.sqrt, 'abs': abs,
         'sin': lambda g: math.sin(math.radians(g)), 'cos': lambda g: math.cos(math.radians(g)),
         'tan': lambda g: math.tan(math.radians(g)), 'atan': lambda x: math.degrees(math.atan(x))}
_KONST = {'pi': math.pi}


class Fehler(ValueError):
    pass


def _wert(k):
    if isinstance(k, ast.Expression):
        return _wert(k.body)
    if isinstance(k, ast.Constant) and isinstance(k.value, (int, float)) and not isinstance(k.value, bool):
        return float(k.value)
    if isinstance(k, ast.BinOp) and type(k.op) in _OPS:
        a, b = _wert(k.left), _wert(k.right)
        if isinstance(k.op, ast.Pow) and abs(b) > 10:
            raise Fehler('Exponent zu gross')
        return _OPS[type(k.op)](a, b)
    if isinstance(k, ast.UnaryOp) and isinstance(k.op, (ast.UAdd, ast.USub)):
        v = _wert(k.operand)
        return v if isinstance(k.op, ast.UAdd) else -v
    if isinstance(k, ast.Name) and k.id.lower() in _KONST:
        return _KONST[k.id.lower()]
    if (isinstance(k, ast.Call) and isinstance(k.func, ast.Name) and k.func.id.lower() in _FUNK
            and len(k.args) == 1 and not k.keywords):
        return float(_FUNK[k.func.id.lower()](_wert(k.args[0])))
    raise Fehler('nicht erlaubt')


def berechne(text, alt=None):
    """Text -> float. alt: bisheriger Wert fuer /2, +5, -=3, '-'. Wirft Fehler."""
    t = (text or '').strip().replace(',', '.').replace('mm', '')
    if not t:
        raise Fehler('leer')
    if alt is not None:
        if t == '-':
            return -float(alt)
        if t.startswith('-='):
            t = '(%r)-(%s)' % (float(alt), t[2:])
        elif t[0] in '+*/' and not t.startswith('**'):
            t = '(%r)%s' % (float(alt), t.replace('=', '', 1) if t[1:2] == '=' else t)
    if len(t) > 120:
        raise Fehler('zu lang')
    try:
        baum = ast.parse(t, mode='eval')
    except SyntaxError:
        raise Fehler('Term unvollstaendig')
    try:
        v = _wert(baum)
    except ZeroDivisionError:
        raise Fehler('Division durch 0')
    except (OverflowError, ValueError) as x:
        raise Fehler(str(x))
    if math.isnan(v) or math.isinf(v):
        raise Fehler('kein Ergebnis')
    return v


def ist_term(text):
    """True, wenn der Text mehr als eine einfache Zahl ist."""
    t = (text or '').strip().replace(',', '.')
    try:
        float(t)
        return False
    except ValueError:
        return bool(t)


def zahl(text, std=None):
    """Fuer die Modelle: leer -> std, sonst Term ausrechnen (ValueError bei Unsinn)."""
    if text is None:
        return std
    if isinstance(text, (int, float)):
        return float(text)
    t = text.strip()
    if not t:
        return std
    try:
        return float(t.replace(',', '.'))
    except ValueError:
        pass
    try:
        return berechne(t)
    except Fehler as x:
        raise ValueError('"%s": %s' % (text, x))
