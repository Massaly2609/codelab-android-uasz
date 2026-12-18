#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Générateur des Codelabs Android · UASZ.

    python docs/source/build.py

Lit
  - source/tps/tpN.html : le contenu d'un TP (bloc META + étapes <section class="step">) ;
  - les projets Android du dossier LABS, via les marqueurs CODE : le code affiché est
    exactement celui des projets qui compilent et tournent.
Écrit
  - docs/index.html      : l'accueil, avec le parcours de tous les TP ;
  - docs/<slug>.html     : un codelab par TP.

Marqueurs utilisables dans un fichier de TP
  <!--CODE path="Lab1/app/src/main/java/.../MainActivity.java" title="..." from="texte" to="texte" mark="Log.d|setContentView" hl="3,5-7"-->
  <!--SNIP lang="xml" title="app/src/main/res/values/strings.xml" mark="..." hl="..."-->
  ...code brut...
  <!--/SNIP-->
  <!--IMG src="images/tp1/hello.png" alt="..." caption="..." phone width="250"-->
  <!--DIAGRAM name="build"-->

Ajouter un TP : créer source/tps/tpN.html (copier un TP existant), relancer ce script.
"""
import html
import json
import math
import random
import re
import sys
import textwrap
import urllib.parse
from pathlib import Path

SRC = Path(__file__).resolve().parent      # docs/source
SITE = SRC.parent                          # docs
LABS = SITE.parent                         # LABS : les projets Android

INFO = {
    "name": "Codelabs Android",
    "module": "Développement mobile Android",
    "kicker": "Développement mobile Android · Master 1 GL-RS · UASZ",
    "footer_left": "Préparé par Medoune Massaly · Master 1 Génie Logiciel · UASZ · Enseignant : M. Assane Gueye",
    "footer_right": "Code vérifié sur l'émulateur Pixel 8 · Android 14 (API 34)",
}

# Prochains TP, affichés « Bientôt » sur l'accueil (vide tant que l'énoncé suivant n'est pas connu)
UPCOMING = []

WARNINGS = []


def warn(msg):
    WARNINGS.append(msg)


def esc(s):
    return html.escape(s, quote=False)


def esc_attr(s):
    return html.escape(s, quote=True)


# ============================================================ Coloration syntaxique
LANGS = {}
LANG_LABEL = {"java": "Java", "xml": "XML", "kts": "Kotlin DSL", "groovy": "Groovy", "toml": "TOML",
              "shell": "Terminal", "log": "Logcat", "tree": "Arborescence", "text": "Texte"}
EXT = {".java": "java", ".xml": "xml", ".kts": "kts", ".gradle": "groovy", ".toml": "toml",
       ".properties": "text", ".kt": "kts"}


def define(name, rules, flags=0):
    pattern = "|".join(f"(?P<{g}>{rx})" for g, rx, _ in rules)
    LANGS[name] = (re.compile(pattern, flags), {g: cls for g, _, cls in rules})


JAVA_KW = ("abstract|assert|boolean|break|byte|case|catch|char|class|continue|default|do|double|else|enum|"
           "extends|final|finally|float|for|if|implements|import|instanceof|int|interface|long|new|null|"
           "package|private|protected|public|return|short|static|super|switch|synchronized|this|throw|"
           "throws|true|false|try|void|volatile|while|var")
define("java", [
    ("com", r"//[^\n]*|/\*[\s\S]*?\*/", "t-com"),
    ("str", r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\'', "t-str"),
    ("ann", r"@[A-Za-z_]\w*", "t-ann"),
    ("kw", rf"\b(?:{JAVA_KW})\b", "t-kw"),
    ("cst", r"\b[A-Z][A-Z0-9_]+\b", "t-num"),
    ("ty", r"\b[A-Z][A-Za-z0-9_]*\b", "t-ty"),
    ("num", r"\b\d+(?:\.\d+)?[fFdDlL]?\b", "t-num"),
])
KTS_RULES = [
    ("com", r"//[^\n]*|/\*[\s\S]*?\*/", "t-com"),
    ("str", r'"(?:\\.|[^"\\\n])*"', "t-str"),
    ("kw", r"\b(?:val|var|fun|true|false|null|apply|alias|setOf|release)\b", "t-kw"),
    ("fn", r"\b[a-z][A-Za-z0-9_]*(?=\s*[({])", "t-ann"),
    ("cst", r"\b[A-Z][A-Z0-9_]+\b", "t-num"),
    ("ty", r"\b[A-Z][A-Za-z0-9_]*\b", "t-ty"),
    ("num", r"\b\d+(?:\.\d+)?\b", "t-num"),
]
define("kts", KTS_RULES)
define("groovy", [KTS_RULES[0], ("str", r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', "t-str")] + KTS_RULES[2:])
define("xml", [
    ("com", r"<!--[\s\S]*?-->", "t-com"),
    ("pi", r"<\?[\s\S]*?\?>", "t-ann"),
    ("tag", r"</?[A-Za-z_][\w:.\-]*|/?>", "t-kw"),
    ("attr", r"[A-Za-z_][\w:.\-]*(?=\s*=\s*\")", "t-key"),
    ("str", r'"[^"]*"', "t-str"),
])
define("toml", [
    ("com", r"#[^\n]*", "t-com"),
    ("sec", r"^[ \t]*\[[^\]\n]+\]", "t-kw"),
    ("str", r'"(?:\\.|[^"\\\n])*"', "t-str"),
    ("key", r"[A-Za-z0-9_\-]+(?:\.[A-Za-z0-9_\-]+)*(?=\s*=)", "t-key"),
    ("num", r"\b\d+(?:\.\d+)*\b", "t-num"),
], re.M)
define("shell", [
    ("com", r"(?:^|(?<=\s))#[^\n]*", "t-com"),
    ("str", r'"[^"\n]*"|\'[^\'\n]*\'', "t-str"),
    ("cmd", r"^(?:adb|\./gradlew|gradlew|git|cd|python)\b", "t-kw"),
    ("flag", r"(?<=\s)--?[A-Za-z][\w\-]*", "t-ann"),
], re.M)
define("log", [
    ("time", r"^\d{2,4}-\d{2}(?:-\d{2})? \d{2}:\d{2}:\d{2}\.\d{3}", "t-com"),
    ("lvl", r"\b[VDIWEA]/(?=\w)|(?<= )[VDIWEA](?= )", "t-kw"),
    ("tag", r"(?<=[VDIWEA]/)[\w.$]+|\b(?:MainActivity|SecondActivity|ImplicitIntents)\b", "t-ty"),
], re.M)
define("tree", [
    ("com", r"#[^\n]*|←[^\n]*", "t-com"),
    ("dir", r"[\w.\-]+/", "t-dir"),
])


def tokens(code, lang):
    if lang not in LANGS:
        return [("", code)]
    rx, classes = LANGS[lang]
    out, pos = [], 0
    for m in rx.finditer(code):
        if not m.group():
            continue
        if m.start() > pos:
            out.append(("", code[pos:m.start()]))
        out.append((classes[m.lastgroup], m.group()))
        pos = m.end()
    if pos < len(code):
        out.append(("", code[pos:]))
    return out


def highlight(code, lang, hl=frozenset()):
    """Colore le code ligne par ligne : aucun <span> ne traverse un saut de ligne."""
    lines = [[]]
    for cls, text in tokens(code, lang):
        for i, part in enumerate(text.split("\n")):
            if i:
                lines.append([])
            if part:
                lines[-1].append(f'<span class="{cls}">{esc(part)}</span>' if cls else esc(part))
    out = []
    for i, parts in enumerate(lines, 1):
        inner = "".join(parts)
        out.append(f'<span class="hl">{inner}</span>' if i in hl else inner)
    return "\n".join(out)


def ranges(spec):
    out = set()
    for part in filter(None, (p.strip() for p in (spec or "").split(","))):
        if "-" in part:
            a, b = part.split("-")
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def normalize(code):
    return code.replace("\r\n", "\n").replace("\t", "    ").rstrip()


def code_block(code, lang, title="", hl="", note=None, mark=None):
    code = normalize(code)
    hls = ranges(hl)
    if mark:
        needles = mark.split("|")
        for i, line in enumerate(code.split("\n"), 1):
            if any(n in line for n in needles):
                hls.add(i)
    label = LANG_LABEL.get(lang, lang)
    head = (f'<figcaption class="code-head"><span class="code-file">{esc(title)}</span>'
            f'<span class="code-lang">{label}</span>'
            f'<button class="copy" type="button"><svg class="ico" aria-hidden="true"><use href="#i-copy"/></svg><span>Copier</span></button>'
            f'</figcaption>')
    block = f'<figure class="code">{head}<pre><code class="lang-{lang}">{highlight(code, lang, hls)}</code></pre></figure>'
    if hls and note != "":
        block += f'<p class="code-note">{note or "Les lignes surlignées sont celles à ajouter ou à modifier."}</p>'
    return block


# ============================================================ Schémas « dessinés à la main »
class Rough:
    """Petit moteur de dessin façon Excalidraw : traits doublés, légèrement tremblés."""

    def __init__(self, w, h, name, seed=7):
        self.w, self.h, self.name = w, h, name
        self.r = random.Random(seed)
        self.out = []
        self.clips = 0

    def _j(self, a=1.3):
        return self.r.uniform(-a, a)

    def _stroke(self, x1, y1, x2, y2, cls, width):
        for k in range(2):
            ax, ay, bx, by = x1 + self._j(), y1 + self._j(), x2 + self._j(), y2 + self._j()
            mx, my = (ax + bx) / 2 + self._j(1.8), (ay + by) / 2 + self._j(1.8)
            self.out.append(f'<path class="{cls}" d="M{ax:.1f} {ay:.1f} Q{mx:.1f} {my:.1f} {bx:.1f} {by:.1f}" '
                            f'fill="none" stroke-width="{width if k == 0 else width * .65:.2f}" stroke-linecap="round"/>')

    def rect(self, x, y, w, h, color=None, cls="rk", width=2, hatch=True):
        if color:
            self.out.append(f'<rect class="fill-{color}" x="{x + 2:.1f}" y="{y + 2:.1f}" width="{w - 4:.1f}" height="{h - 4:.1f}" rx="5"/>')
            if hatch and color != "card":
                self.clips += 1
                cid = f"{self.name}-c{self.clips}"
                d = " ".join(f"M{x + k:.1f} {y + h:.1f} L{x + k + h:.1f} {y:.1f}" for k in range(-int(h), int(w), 10))
                self.out.append(f'<clipPath id="{cid}"><rect x="{x + 3}" y="{y + 3}" width="{w - 6}" height="{h - 6}"/></clipPath>'
                                f'<path class="hatch-{color}" clip-path="url(#{cid})" d="{d}" stroke-width="1.1" fill="none"/>')
        for ax, ay, bx, by in ((x, y, x + w, y), (x + w, y, x + w, y + h), (x + w, y + h, x, y + h), (x, y + h, x, y)):
            self._stroke(ax, ay, bx, by, cls, width)

    def arrow(self, x1, y1, x2, y2, cls="rk", width=2, bend=0, head=13):
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1
        cx, cy = mx - dy / length * bend, my + dx / length * bend
        for k in range(2):
            self.out.append(f'<path class="{cls}" d="M{x1 + self._j():.1f} {y1 + self._j():.1f} Q{cx + self._j(2):.1f} {cy + self._j(2):.1f} {x2:.1f} {y2:.1f}" '
                            f'fill="none" stroke-width="{width if k == 0 else width * .6:.2f}" stroke-linecap="round"/>')
        ang = math.atan2(y2 - cy, x2 - cx)
        for s in (-1, 1):
            a = ang + math.pi + s * .45
            self._stroke(x2, y2, x2 + head * math.cos(a), y2 + head * math.sin(a), cls, width)

    def text(self, x, y, s, size=22, cls="sv-hand", anchor="middle", weight=None):
        w = f' font-weight="{weight}"' if weight else ""
        self.out.append(f'<text class="{cls}" x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}"{w}>{esc(s)}</text>')

    def svg(self, label):
        return (f'<figure class="diagram"><svg viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc_attr(label)}" '
                f'xmlns="http://www.w3.org/2000/svg">{"".join(self.out)}</svg></figure>')


def d_build():
    r = Rough(900, 290, "build", seed=11)
    r.rect(20, 45, 235, 125, "blue")
    r.text(137, 90, "Code source", 29)
    r.text(137, 122, "MainActivity.java", 15, "sv-mono")
    r.text(137, 146, "activity_main.xml", 15, "sv-mono")
    r.arrow(266, 108, 364, 108)
    r.text(314, 92, "Gradle", 23, "sv-hand sv-green")
    r.rect(376, 58, 170, 100, "green")
    r.text(461, 102, "APK", 31)
    r.text(461, 132, "app-debug.apk", 15, "sv-mono")
    r.arrow(557, 108, 652, 108)
    r.text(604, 92, "Run", 23, "sv-hand sv-green")
    r.rect(664, 35, 216, 145, "orange")
    r.text(772, 88, "Émulateur", 29)
    r.text(772, 118, "ou téléphone (USB)", 17, "sv-ui")
    r.text(772, 146, "Pixel 8 · API 34", 15, "sv-mono")
    r.arrow(760, 190, 150, 182, cls="rk-violet", bend=-62)
    r.text(455, 268, "Logcat ← Log.d(\"MainActivity\", \"Hello World\")", 21, "sv-hand sv-violet")
    return r.svg("Le code Java et XML est construit par Gradle en APK, installé sur l'émulateur ; les messages de journal reviennent dans Logcat.")


def d_hellotoast():
    r = Rough(900, 350, "toast", seed=5)
    r.rect(30, 14, 196, 322, "gray", hatch=False)
    r.rect(48, 32, 160, 44, "violet")
    r.text(128, 60, "TOAST", 15, "sv-ui", weight=700)
    r.rect(48, 92, 160, 166, "yellow")
    r.text(128, 200, "0", 84)
    r.rect(48, 274, 160, 44, "violet")
    r.text(128, 302, "COUNT", 15, "sv-ui", weight=700)
    r.rect(470, 30, 410, 300, "blue", hatch=False)
    r.text(675, 62, "MainActivity.java", 17, "sv-mono", weight=600)
    r.text(500, 112, "showToast(View view)", 18, "sv-mono", anchor="start", weight=600)
    r.text(500, 138, "Toast.makeText(…).show();", 14, "sv-mono", anchor="start")
    r.text(500, 222, "countUp(View view)", 18, "sv-mono", anchor="start", weight=600)
    r.text(500, 250, "mCount++;", 14, "sv-mono", anchor="start")
    r.text(500, 274, "mShowCount.setText(…);", 14, "sv-mono", anchor="start")
    r.arrow(214, 54, 490, 106, bend=-22)
    r.text(352, 56, "android:onClick", 20, "sv-hand sv-blue")
    r.arrow(214, 296, 490, 292, bend=10)
    r.text(352, 328, "android:onClick", 20, "sv-hand sv-blue")
    r.arrow(490, 262, 216, 176, cls="rk-green", bend=-26)
    r.text(352, 196, "setText()", 21, "sv-hand sv-green")
    r.text(700, 165, "→ « Hello Toast! » s'affiche", 20, "sv-hand sv-violet")
    return r.svg("Le bouton Toast appelle showToast(), le bouton Count appelle countUp(), qui met à jour le TextView.")


def d_twoactivities():
    r = Rough(900, 330, "two", seed=3)
    r.rect(20, 95, 250, 150, "blue")
    r.text(145, 140, "MainActivity", 29)
    r.text(145, 172, "EditText + bouton Send", 16, "sv-ui")
    r.text(145, 204, "onActivityResult()", 14, "sv-mono")
    r.rect(630, 95, 250, 150, "green")
    r.text(755, 140, "SecondActivity", 29)
    r.text(755, 172, "EditText + bouton Reply", 16, "sv-ui")
    r.text(755, 204, "returnReply()", 14, "sv-mono")
    r.arrow(272, 118, 626, 118, bend=-58)
    r.text(450, 40, "Intent explicite → startActivityForResult()", 22, "sv-hand sv-blue")
    r.text(450, 64, "putExtra(EXTRA_MESSAGE, message)", 14, "sv-mono")
    r.arrow(628, 222, 274, 222, bend=-58)
    r.text(450, 292, "setResult(RESULT_OK, replyIntent) puis finish()", 22, "sv-hand sv-green")
    r.text(450, 316, "putExtra(EXTRA_REPLY, reply)", 14, "sv-mono")
    return r.svg("MainActivity démarre SecondActivity avec un Intent explicite et un extra ; SecondActivity renvoie la réponse avec setResult puis finish.")


def d_implicit():
    r = Rough(900, 390, "impl", seed=9)
    r.rect(20, 125, 225, 140, "blue")
    r.text(132, 170, "Implicit Intents", 26)
    r.text(132, 200, "new Intent(action, uri)", 13, "sv-mono")
    r.text(132, 226, "startActivity(intent)", 13, "sv-mono")
    r.arrow(249, 195, 338, 195)
    r.text(293, 180, "Intent", 21, "sv-hand sv-blue")
    r.rect(345, 135, 200, 120, "yellow")
    r.text(445, 180, "Système Android", 24)
    r.text(445, 208, "compare l'Intent aux", 14, "sv-ui")
    r.text(445, 228, "filtres d'Intent", 14, "sv-ui")
    targets = [(20, "Chrome ou Receiver", "VIEW · http://developer…"),
               (115, "Google Maps", "VIEW · geo:0,0?q=…"),
               (210, "Sélecteur de partage", "SEND · text/plain"),
               (305, "Appareil photo", "IMAGE_CAPTURE")]
    for y, name, flt in targets:
        r.rect(640, y, 240, 64, "green")
        r.text(760, y + 29, name, 21)
        r.text(760, y + 51, flt, 12.5, "sv-mono")
        r.arrow(549, 195, 634, y + 32, bend=(y - 162) * -.08)
    return r.svg("L'application crée un Intent implicite ; le système Android le compare aux filtres d'Intent et propose les applications capables de le traiter.")


def d_lifecycle():
    r = Rough(900, 440, "cycle", seed=13)
    states = [  # x, y, couleur, état, description
        (110, 56, "blue", "Created", "créée"),
        (380, 56, "yellow", "Started", "visible"),
        (650, 56, "green", "Resumed", "au premier plan"),
        (650, 290, "orange", "Paused", "partiellement visible"),
        (380, 290, "violet", "Stopped", "invisible"),
        (110, 290, "gray", "Destroyed", "détruite"),
    ]
    for x, y, color, name, sub in states:
        r.rect(x, y, 160, 72, color)
        r.text(x + 80, y + 35, name, 27)
        r.text(x + 80, y + 59, sub, 14, "sv-ui")
    # Aller : création, puis premier plan
    r.arrow(16, 92, 104, 92)
    r.text(60, 80, "onCreate()", 13, "sv-mono")
    r.arrow(274, 92, 374, 92)
    r.text(324, 80, "onStart()", 13, "sv-mono")
    r.arrow(544, 92, 644, 92)
    r.text(594, 80, "onResume()", 13, "sv-mono")
    # Descente : perte du premier plan, de la visibilité, destruction
    r.arrow(770, 132, 770, 284)
    r.text(782, 214, "onPause()", 13, "sv-mono", anchor="start")
    r.arrow(644, 326, 548, 326)
    r.text(596, 314, "onStop()", 13, "sv-mono")
    r.arrow(374, 326, 278, 326)
    r.text(326, 314, "onDestroy()", 13, "sv-mono")
    # Retours
    r.arrow(700, 284, 700, 132, cls="rk-green")
    r.text(688, 214, "onResume()", 13, "sv-mono sv-green", anchor="end")
    r.arrow(460, 284, 460, 132, cls="rk-violet")
    r.text(472, 202, "onRestart()", 13, "sv-mono sv-violet", anchor="start")
    r.text(472, 222, "puis onStart()", 13, "sv-mono sv-violet", anchor="start")
    r.text(450, 412, "Rotation : onPause → onStop → onDestroy, puis onCreate → onStart → onResume", 20, "sv-hand sv-orange")
    return r.svg("Les six états d'une Activity (Created, Started, Resumed, Paused, Stopped, Destroyed) et les méthodes de rappel appelées à chaque transition.")


def d_menus():
    r = Rough(900, 340, "menus", seed=7)
    # Ligne 1 : le menu d'options
    r.text(22, 24, "1. Menu d'options (Droid Cafe)", 18, "sv-hand sv-violet", anchor="start")
    r.rect(20, 40, 230, 112, "blue")
    r.text(135, 80, "menu_main.xml", 25)
    r.text(135, 108, "<item> · orderInCategory", 13, "sv-mono")
    r.text(135, 130, "app:showAsAction", 13, "sv-mono")
    r.arrow(254, 96, 318, 96)
    r.text(286, 82, "inflate()", 18, "sv-hand sv-blue")
    r.rect(324, 40, 270, 112, "violet")
    r.text(459, 78, "Barre d'application", 23)
    r.text(459, 106, "icônes : always, ifRoom", 14, "sv-ui")
    r.text(459, 128, "débordement : never", 14, "sv-ui")
    r.arrow(598, 96, 652, 96)
    r.text(625, 82, "clic", 18, "sv-hand sv-green")
    r.rect(658, 40, 232, 112, "green")
    r.text(774, 78, "Gestionnaire", 23)
    r.text(774, 106, "onOptionsItemSelected()", 12.5, "sv-mono")
    r.text(774, 128, "if / else if → Toast, Intent", 12.5, "sv-mono")
    # Ligne 2 : le sélecteur de date
    r.text(22, 200, "2. Sélecteur de date (Picker For Date)", 18, "sv-hand sv-orange", anchor="start")
    r.rect(20, 216, 230, 112, "yellow")
    r.text(135, 256, "Bouton Date", 24)
    r.text(135, 284, "showDatePicker()", 13, "sv-mono")
    r.text(135, 306, "FragmentManager", 13, "sv-mono")
    r.arrow(254, 272, 318, 272)
    r.text(286, 258, "show()", 18, "sv-hand sv-blue")
    r.rect(324, 216, 270, 112, "orange")
    r.text(459, 256, "DatePickerFragment", 22)
    r.text(459, 284, "extends DialogFragment", 13, "sv-mono")
    r.text(459, 306, "onCreateDialog() → DatePickerDialog", 11.5, "sv-mono")
    r.arrow(598, 272, 652, 272)
    r.text(625, 258, "OK", 18, "sv-hand sv-green")
    r.rect(658, 216, 232, 112, "green")
    r.text(774, 256, "onDateSet()", 23)
    r.text(774, 284, "processDatePickerResult()", 12, "sv-mono")
    r.text(774, 306, "Toast « Date: 12/15/2026 »", 13, "sv-ui")
    return r.svg("Le menu défini dans menu_main.xml est gonflé dans la barre d'application ; un clic appelle onOptionsItemSelected(). "
                 "Le bouton Date affiche un DatePickerFragment ; la date choisie revient à l'Activity par processDatePickerResult().")


def d_recycler():
    r = Rough(900, 340, "recycler", seed=17)
    r.text(450, 30, "Le LayoutManager demande des vues ; l'Adapter les crée puis les remplit", 19, "sv-hand sv-blue")
    r.rect(20, 104, 190, 124, "yellow")
    r.text(115, 144, "Données", 26)
    r.text(115, 172, "LinkedList<Word>", 13, "sv-mono")
    r.text(115, 196, "DataSource.loadWords()", 11.5, "sv-mono")
    r.arrow(214, 166, 262, 166)
    r.rect(268, 64, 220, 200, "blue")
    r.text(378, 104, "Adapter", 28)
    r.text(378, 132, "WordListAdapter", 14, "sv-mono")
    r.text(378, 172, "onCreateViewHolder()", 12.5, "sv-mono")
    r.text(378, 198, "onBindViewHolder()", 12.5, "sv-mono")
    r.text(378, 224, "getItemCount()", 12.5, "sv-mono")
    r.arrow(492, 166, 540, 166)
    r.rect(546, 104, 164, 124, "green")
    r.text(628, 144, "ViewHolder", 25)
    r.text(628, 172, "WordViewHolder", 12.5, "sv-mono")
    r.text(628, 196, "wordItemView", 12.5, "sv-mono")
    r.arrow(714, 166, 756, 166)
    r.rect(762, 54, 120, 224, "violet")
    r.text(822, 84, "Recycler", 19)
    r.text(822, 104, "View", 19)
    for k, word in enumerate(("Word 0", "Word 1", "Word 2", "Word 3")):
        r.text(822, 140 + 26 * k, word, 15, "sv-ui", weight=600)
    r.text(822, 264, "LayoutManager", 11, "sv-mono")
    r.arrow(816, 284, 650, 234, cls="rk-green", bend=-34)
    r.text(560, 318, "Vue sortie de l'écran : recyclée, puis remplie par onBindViewHolder()", 18, "sv-hand sv-green")
    return r.svg("Les données passent par l'adaptateur, qui crée les ViewHolder (onCreateViewHolder) et les remplit (onBindViewHolder) ; "
                 "la RecyclerView les affiche avec son LayoutManager et recycle les vues qui sortent de l'écran.")


DIAGRAMS = {"build": d_build, "hellotoast": d_hellotoast, "twoactivities": d_twoactivities, "implicit": d_implicit,
            "lifecycle": d_lifecycle, "menus": d_menus, "recycler": d_recycler}


# ============================================================ Marqueurs
ATTR_RX = re.compile(r'([\w-]+)(?:="([^"]*)")?')


def attrs(s):
    return {k: v for k, v in ATTR_RX.findall(s)}


def excerpt(text, start=None, end=None, plus=0, before=0):
    lines = text.split("\n")
    i = 0
    if start:
        i = next((k for k, l in enumerate(lines) if start in l), None)
        if i is None:
            raise ValueError(f"from introuvable : {start!r}")
    j = len(lines) - 1
    if end:
        j = next((k for k in range(i, len(lines)) if end in lines[k]), None)
        if j is None:
            raise ValueError(f"to introuvable : {end!r}")
    j = min(j + plus, len(lines) - 1)
    return textwrap.dedent("\n".join(lines[max(i - before, 0):j + 1]))   # before : lignes gardées avant from (@Override…)


def image_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def process(text, ctx):
    keep = []

    def stash(s):
        keep.append(s)
        return f"\x00{len(keep) - 1}\x00"

    def m_snip(m):
        a = attrs(m.group(1))
        code = textwrap.dedent(m.group(2)).strip("\n")
        return stash(code_block(code, a.get("lang", "text"), a.get("title", ""), a.get("hl", ""), a.get("note"), a.get("mark")))

    def m_code(m):
        a = attrs(m.group(1))
        path = LABS / a["path"]
        try:
            code = normalize(path.read_text(encoding="utf-8"))
            if a.get("from") or a.get("to"):
                code = excerpt(code, a.get("from"), a.get("to"), int(a.get("plus") or 0), int(a.get("before") or 0))
        except Exception as e:
            warn(f"{ctx}: CODE {a['path']} : {e}")
            return stash(f'<p class="callout warn">Fichier introuvable : {esc(a["path"])}</p>')
        lang = a.get("lang") or EXT.get(path.suffix, "text")
        title = a.get("title") or "/".join(Path(a["path"]).parts[1:])
        return stash(code_block(code, lang, title, a.get("hl", ""), a.get("note"), a.get("mark")))

    def m_img(m):
        a = attrs(m.group(1))
        src = a["src"]
        if not (SITE / src).is_file():
            warn(f"{ctx}: image manquante {src}")
        size = image_size(SITE / src)  # None si Pillow n'est pas installé : l'image s'affiche quand même
        wh = f' width="{size[0]}" height="{size[1]}"' if size else ""
        cap = f'<figcaption>{a["caption"]}</figcaption>' if a.get("caption") else ""
        img = f'<img src="{esc_attr(src)}" alt="{esc_attr(a.get("alt", ""))}"{wh} loading="lazy" decoding="async">'
        if "phone" in a:
            land = " paysage" if size and size[0] > size[1] else ""   # capture en mode paysage
            return stash(f'<figure class="phone-fig"><div class="phone{land}" style="width:{a.get("width") or 250}px">{img}</div>{cap}</figure>')
        style = f' style="max-width:{a["width"]}px"' if a.get("width") else ""
        return stash(f'<figure class="shot"{style}>{img}{cap}</figure>')

    def m_diagram(m):
        name = attrs(m.group(1))["name"]
        if name not in DIAGRAMS:
            warn(f"{ctx}: schéma inconnu {name}")
            return ""
        # Le même schéma peut aussi figurer sur l'accueil du TP : des id distincts évitent les doublons.
        return stash(re.sub(r'(id="|url\(#)([\w-]+-c\d+)', r"\1s-\2", DIAGRAMS[name]()))

    text = re.sub(r"<!--SNIP\s*(.*?)-->\n?(.*?)<!--/SNIP-->", m_snip, text, flags=re.S)
    text = re.sub(r"<!--CODE\s+(.*?)-->", m_code, text)
    text = re.sub(r"<!--IMG\s+(.*?)-->", m_img, text)
    text = re.sub(r"<!--DIAGRAM\s+(.*?)-->", m_diagram, text)
    return re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], text)


# ============================================================ Gabarit commun
SPRITE = """<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <defs>
  <symbol id="i-copy" viewBox="0 0 24 24"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></symbol>
  <symbol id="i-check" viewBox="0 0 24 24"><polyline points="20 6 9 17 4 12"/></symbol>
  <symbol id="i-left" viewBox="0 0 24 24"><line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></symbol>
  <symbol id="i-right" viewBox="0 0 24 24"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></symbol>
  <symbol id="i-flag" viewBox="0 0 24 24"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" y1="22" x2="4" y2="15"/></symbol>
  <symbol id="i-alert" viewBox="0 0 24 24"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></symbol>
  <symbol id="i-info" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></symbol>
  <symbol id="i-bulb" viewBox="0 0 24 24"><path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7V17h8v-2.3A7 7 0 0 0 12 2z"/></symbol>
  <symbol id="i-menu" viewBox="0 0 24 24"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></symbol>
  <symbol id="i-moon" viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1 1 11.2 3 7 7 0 0 0 21 12.8z"/></symbol>
  <symbol id="i-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M1 12h2M21 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4"/></symbol>
  <symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></symbol>
  <symbol id="i-phone" viewBox="0 0 24 24"><rect x="6" y="2" width="12" height="20" rx="2.5"/><line x1="11" y1="18" x2="13" y2="18"/></symbol>
  <symbol id="i-diff" viewBox="0 0 24 24"><circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="M6 8.5V14a4 4 0 0 0 4 4h5.5"/><path d="M18 15.5V10a4 4 0 0 0-4-4H8.5"/></symbol>
  <symbol id="i-help" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></symbol>
  <symbol id="i-book" viewBox="0 0 24 24"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></symbol>
  <symbol id="i-print" viewBox="0 0 24 24"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></symbol>
  <symbol id="i-save" viewBox="0 0 24 24"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></symbol>
  <symbol id="i-key" viewBox="0 0 24 24"><rect x="2" y="6" width="20" height="13" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 15h10"/></symbol>
  </defs>
</svg>"""

FONTS = ("https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700;12..96,800"
         "&family=Caveat:wght@600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap")
FAVICON = "data:image/svg+xml," + urllib.parse.quote(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="3" y="3" width="58" height="58" rx="14" '
    'fill="#3DDC84" stroke="#1E1E1E" stroke-width="4"/><rect x="21" y="12" width="22" height="40" rx="5" fill="none" '
    'stroke="#1E1E1E" stroke-width="4"/><line x1="29" y1="45" x2="35" y2="45" stroke="#1E1E1E" stroke-width="4" '
    'stroke-linecap="round"/></svg>')


def icon(name):
    return f'<svg class="ico" aria-hidden="true"><use href="#i-{name}"/></svg>'


def shell(title, description, body_attrs, header_extra, main):
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc_attr(description)}">
<link rel="icon" href="{FAVICON}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="assets/site.css">
<script>try{{var t=localStorage.getItem('codelab-theme');if(t)document.documentElement.setAttribute('data-theme',t)}}catch(e){{}}</script>
</head>
<body {body_attrs}>
{SPRITE}
<header class="topbar gutter">
  <div class="topbar-in">
    <a class="brand" href="index.html" aria-label="Accueil des codelabs">
      <span class="logo">{icon("phone")}</span>
      <span class="brand-t">Codelabs <b>Android</b></span>
    </a>
    {header_extra}
    <button class="icon-btn" id="theme" type="button" aria-label="Basculer entre thème clair et sombre">{icon("moon")}</button>
  </div>
</header>

<main>
{main}
</main>

<footer class="gutter">
  <div class="wrap">
    <span>{esc(INFO["footer_left"])}</span>
    <span>{esc(INFO["footer_right"])}</span>
  </div>
</footer>
<script src="assets/site.js"></script>
</body>
</html>
"""


def duration(minutes):
    m = int(5 * round(minutes / 5))
    if m < 60:
        return f"{m} min"
    h, r = divmod(m, 60)
    return f"{h} h {r:02d}" if r else f"{h} h"


def min_label(v):
    return f"{v} min" if v.isdigit() else v


# ============================================================ Pages de TP
STEP_RX = re.compile(r'<section class="step"([^>]*)>')
META_RX = re.compile(r"<!--META\s*(\{.*?\})\s*-->", re.S)


def read_tp(path):
    text = path.read_text(encoding="utf-8")
    m = META_RX.search(text)
    if not m:
        raise SystemExit(f"{path.name} : bloc <!--META {{...}} --> manquant")
    meta = json.loads(m.group(1))
    body = text[m.end():]
    steps = []

    def number(mm):
        a = attrs(mm.group(1))
        n = len(steps) + 1
        title, mins = a["data-title"], a.get("data-min", "")
        steps.append((n, title, mins))
        pill = f'<span class="pill">{icon("clock")}{esc(min_label(mins))}</span>' if mins else ""
        return (f'<section class="step" data-step="{n}" data-title="{esc_attr(title)}" data-min="{esc_attr(mins)}" hidden>\n'
                f'  <p class="eyebrow">Étape {n} {pill}</p>\n  <h2>{title}</h2>')

    body = STEP_RX.sub(number, body)
    meta["steps"] = steps
    meta["minutes"] = sum(int(s[2]) for s in steps if s[2].isdigit())
    meta["body"] = body
    return meta


def tp_page(tp, prev_tp, next_tp):
    steps = tp["steps"]
    n = len(steps)
    label = f"TP {tp['num']}"
    body = process(tp["body"], tp["slug"])
    # Les compteurs CSS ignorent l'attribut start : on reprend la numérotation à la main
    body = re.sub(r'<ol class="steps-list" start="(\d+)">',
                  lambda m: f'<ol class="steps-list" start="{m.group(1)}" style="counter-reset: s {int(m.group(1)) - 1}">', body)

    side = "".join(f'<a class="side-item" href="#etape-{k}" data-n="{k}"><span class="num">{k}</span><span>{esc(t)}</span></a>'
                   for k, t, _ in steps)
    links = []
    if prev_tp:
        links.append(f'<a href="{prev_tp["slug"]}.html">← TP {prev_tp["num"]}</a>')
    links.append('<a href="index.html#parcours">Tous les TP</a>')
    if next_tp:
        links.append(f'<a href="{next_tp["slug"]}.html">TP {next_tp["num"]} →</a>')
    side += (f'<div class="side-foot">{" · ".join(links)}<br>'
             f'<a href="#" data-print>{icon("print")} Imprimer tout le TP</a></div>')

    mods = "".join(f'<a class="mod" href="#etape-{k}" data-n="{k}"><span class="num">{k}</span>'
                   f'<span class="mod-t">{esc(t)}</span><span class="mod-d">{esc(min_label(m))}</span></a>'
                   for k, t, m in steps)
    goals = "".join(f'<div class="goal"><span class="chk">{icon("check")}</span><span>{g}</span></div>' for g in tp["goals"])
    pills = "".join(f'<span class="pill">{p}</span>' for p in tp.get("pills", []))
    result = ""
    if tp.get("result_img"):
        size = image_size(SITE / tp["result_img"])
        if not size:
            warn(f"{tp['slug']}: image manquante {tp['result_img']}")
        wh = f' width="{size[0]}" height="{size[1]}"' if size else ""
        result = (f'<aside class="card result"><div><h2>{tp.get("result_title", "Le résultat")}</h2>'
                  f'<p>{tp["result_text"]}</p><p class="small">{tp.get("result_note", "")}</p></div>'
                  f'<div class="phone"><img src="{tp["result_img"]}" alt="{esc_attr(tp.get("result_alt", ""))}"{wh}></div></aside>')
    diagram = ""
    if tp.get("diagram"):
        diagram = (f'<div class="wrap gutter archi"><h2 class="sec-title">{tp.get("diagram_title", "Ce que vous allez construire")}</h2>'
                   f'{DIAGRAMS[tp["diagram"]]()}</div>')

    intro = f"""<section id="intro" class="intro">
  <div class="wrap gutter">
    <div class="hero">
      <div>
        <p class="hand">{label} · {esc(INFO["module"])} · UASZ</p>
        <h1>{tp["h1"]}</h1>
        <p class="lede">{tp["lede"]}</p>
        <div class="pills">
          <span class="pill yellow">{icon("clock")}{n} étapes · environ {duration(tp["minutes"])}</span>
          {pills}
          <span class="pill">{tp.get("level", "Débutant")}</span>
        </div>
        <div class="cta">
          <a class="btn" href="#etape-1">Commencer le TP {icon("right")}</a>
          <a class="btn ghost" href="#programme">Voir les étapes</a>
          <a class="btn ghost" id="resume" href="#etape-1" hidden>{icon("flag")}<span>Reprendre</span></a>
        </div>
      </div>
      {result}
    </div>
  </div>
  <div class="band">
    <div class="wrap gutter">
      <h2 class="center">À la fin de ce TP, vous saurez…</h2>
      <div class="goals">{goals}</div>
    </div>
  </div>
  <div class="wrap gutter prog" id="programme">
    <h2 class="sec-title">Le programme</h2>
    <div class="mods">{mods}</div>
  </div>
  {diagram}
</section>"""

    course = f"""<div id="course" class="course gutter" hidden>
  <div>
    <button class="steps-toggle" id="stepsToggle" type="button" aria-expanded="false" aria-controls="sidebar">
      {icon("menu")}<span data-progress></span><span class="st-title" id="stTitle"></span>
    </button>
    <nav class="sidebar" id="sidebar" aria-label="Étapes du {label}">{side}</nav>
  </div>
  <div class="content">
{body.strip()}
    <nav class="stepnav" aria-label="Navigation entre les étapes">
      <a class="btn ghost" id="prev" href="#">{icon("left")}Retour</a>
      <a class="btn" id="next" href="#etape-2"><span id="nextLabel">Suivant</span>{icon("right")}</a>
    </nav>
  </div>
</div>"""

    header = (f'<span class="crumb"><a href="#">{label} · {esc(tp["title"])}</a></span>'
              f'<div class="top-progress" aria-hidden="true"><span id="bar"></span></div>'
              f'<span class="top-step"><span data-progress>{n} étapes</span><small data-remaining></small></span>')
    attrs_ = f'data-page="tp" data-tp="{tp["id"]}" data-href="{tp["slug"]}.html" data-label="{label}"'
    title = f"{label} · {tp['title']} — {INFO['name']} UASZ"
    return shell(title, re.sub("<[^>]+>", "", tp["lede"]), attrs_, header, intro + "\n" + course)


# ============================================================ Accueil
def home_page(tps):
    total_steps = sum(len(t["steps"]) for t in tps)
    cards = []
    for tp in tps:
        n = len(tp["steps"])
        chips = "".join(f'<span class="chip">{c}</span>' for c in tp.get("chips", []))
        href = f'{tp["slug"]}.html'
        cards.append(f"""<li class="tp-card" data-tp="{tp["id"]}" data-n="{n}" data-href="{href}">
      <div class="tp-num">TP<b>{tp["num"]}</b></div>
      <div>
        <h3><a href="{href}">{esc(tp["title"])}</a></h3>
        <p>{tp["summary"]}</p>
        <div class="chips">{chips}</div>
      </div>
      <div class="tp-side">
        <span class="tp-meta">{icon("clock")} environ {duration(tp["minutes"])} · {n} étapes</span>
        <div class="mini-bar" aria-hidden="true"><span></span></div>
        <span class="tp-meta" data-status>{n} étapes</span>
        <a class="btn small" data-go href="{href}"><span>Commencer</span>{icon("right")}</a>
      </div>
    </li>""")
    for up in UPCOMING:
        chips = "".join(f'<span class="chip">{c}</span>' for c in up.get("chips", []))
        cards.append(f"""<li class="tp-card soon">
      <div class="tp-num">TP<b>{up["num"]}</b></div>
      <div>
        <h3>{esc(up["title"])}</h3>
        <p>{up["summary"]}</p>
        <div class="chips">{chips}</div>
      </div>
      <div class="tp-side"><span class="pill">Bientôt</span><span class="tp-meta">Le codelab sera ajouté dès que le TP sera réalisé.</span></div>
    </li>""")

    shots = [t for t in tps if t.get("result_img")][:3]
    collage = "".join(f'<div class="phone"><img src="{t["result_img"]}" alt="{esc_attr(t.get("result_alt", ""))}"></div>' for t in shots)
    first = tps[0]
    main = f"""<section class="wrap gutter hero home-hero">
  <div>
    <p class="hand">{esc(INFO["kicker"])}</p>
    <h1>Les TP Android, pas à pas, façon codelab</h1>
    <p class="lede">Chaque TP du module est rejoué ici étape par étape : ce qu'il faut faire dans Android Studio, le code exact à copier (celui des projets qui tournent), le résultat attendu sur l'émulateur et les pièges qui font perdre du temps.</p>
    <div class="pills">
      <span class="pill yellow">{icon("book")}{len(tps)} TP · {total_steps} étapes</span>
      <span class="pill">Java · Android Studio</span>
      <span class="pill green" id="globalProgress">Progression enregistrée dans votre navigateur</span>
    </div>
    <div class="cta">
      <a class="btn" href="{first["slug"]}.html">Commencer par le TP {first["num"]} {icon("right")}</a>
      <a class="btn ghost" href="#parcours">Voir le parcours</a>
      <a class="btn ghost" id="resumeAll" href="#" hidden>{icon("flag")}<span>Reprendre</span></a>
    </div>
  </div>
  <div class="collage" aria-hidden="true">{collage}</div>
</section>

<section class="wrap gutter prog" id="parcours">
  <h2 class="sec-title">Le parcours</h2>
  <ol class="path">
    {"".join(cards)}
  </ol>
</section>

<div class="band">
  <div class="wrap gutter">
    <h2 class="center">Comment utiliser ces codelabs</h2>
    <div class="how">
      <div class="goal"><span class="chk">{icon("copy")}</span><span><b>Le code exact</b>Chaque bloc indique le chemin du fichier. Le code vient directement des projets qui compilent : un clic sur « Copier » suffit.</span></div>
      <div class="goal"><span class="chk">{icon("check")}</span><span><b>Des points de contrôle</b>Chaque étape se termine par un encadré jaune : ne passez à la suite que lorsqu'il est validé.</span></div>
      <div class="goal"><span class="chk">{icon("save")}</span><span><b>Votre progression</b>Les étapes validées sont mémorisées dans ce navigateur. Le bouton « Reprendre » vous ramène où vous en étiez.</span></div>
      <div class="goal"><span class="chk">{icon("key")}</span><span><b>Au clavier</b>Les flèches <kbd>←</kbd> et <kbd>→</kbd> passent d'une étape à l'autre. Chaque TP s'imprime en entier depuis sa barre latérale.</span></div>
    </div>
  </div>
</div>"""
    header = '<span class="spacer"></span>'
    return shell(f"{INFO['name']} — UASZ", "Les TP de développement mobile Android de l'UASZ, rédigés étape par étape façon codelab.",
                 'data-page="home"', header, main)


# ============================================================ Construction
def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    pages = sorted((SRC / "tps").glob("tp*.html"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))
    tps = [read_tp(p) for p in pages]
    for i, tp in enumerate(tps):
        out = tp_page(tp, tps[i - 1] if i else None, tps[i + 1] if i + 1 < len(tps) else None)
        (SITE / f'{tp["slug"]}.html').write_text(out, encoding="utf-8")
        print(f'  {tp["slug"]}.html : {len(tp["steps"])} étapes, environ {duration(tp["minutes"])}')
    (SITE / "index.html").write_text(home_page(tps), encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    print(f"  index.html : {len(tps)} TP")
    for w in WARNINGS:
        print("  ATTENTION :", w)
    return 1 if WARNINGS else 0


if __name__ == "__main__":
    sys.exit(main())
