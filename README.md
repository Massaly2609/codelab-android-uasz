# Codelabs Android — UASZ

Site statique qui rejoue chaque TP du module **Développement mobile Android** (Master 1 GL-RS, UASZ) au format *codelab* : une page par TP, découpée en étapes, avec le code réel des projets de `LABS/`, les captures de l'émulateur, les pièges classiques et un quiz.

## Organisation

```
docs/
├── index.html               généré : accueil et parcours des TP
├── tpN-<slug>.html          généré : un codelab par TP
├── .nojekyll                généré : GitHub Pages sert les fichiers tels quels
├── assets/
│   ├── site.css             design (thème clair/sombre, cadres de téléphone, quiz…)
│   └── site.js              navigation par étapes, progression, copie, quiz, zoom
├── images/tpN/              captures de l'émulateur (PNG, 540 px de large)
└── source/
    ├── build.py             générateur
    └── tps/tpN.html         contenu de chaque TP : c'est ce fichier qu'on modifie
```

Les pages `.html` à la racine de `docs/` sont **générées** : modifiez `source/tps/tpN.html`, puis relancez le build.

## Générer et prévisualiser

```powershell
cd docs
python source/build.py
python -m http.server 8765
```

Ouvrez ensuite <http://localhost:8765>. Le build affiche le nombre d'étapes et la durée de chaque TP. Il signale par `ATTENTION` toute image manquante, tout fichier introuvable et tout `from`/`to` absent du code, et se termine alors avec le code de sortie 1. Python 3.10 ou plus suffit ; Pillow, s'il est installé, ajoute les dimensions des images, ce qui évite les sauts de mise en page.

## Ajouter un TP

1. Réaliser le TP dans un projet Android Studio sous `LABS/<Projet>` et le vérifier sur l'émulateur.
2. Enregistrer les captures dans `docs/images/tpN/`.
3. Créer `docs/source/tps/tpN.html` : un bloc `META`, puis une `<section class="step">` par étape (voir ci-dessous). Partir du fichier d'un TP existant est le plus simple.
4. Dans `build.py`, retirer le TP de la liste `UPCOMING` (les cartes « Bientôt » de l'accueil) et y annoncer le suivant.
5. Lancer le build, corriger les `ATTENTION`, vérifier dans le navigateur.

## Format d'un fichier source

### Bloc META

```html
<!--META
{
  "id": "tp5", "num": 5, "slug": "tp5-cycle-de-vie",
  "title": "Titre court", "h1": "Titre de la page",
  "lede": "Chapeau de l'introduction.",
  "summary": "Résumé de la carte sur l'accueil.",
  "chips": ["onCreate()", "&lt;queries&gt;"],
  "pills": ["Java", "Leçon 2.2"], "level": "Débutant",
  "result_img": "images/tp5/resultat.png", "result_alt": "…",
  "result_text": "Ce que l'on obtient à la fin.", "result_note": "Projet de référence : <code>LABS/…</code>",
  "goals": ["Objectif 1", "Objectif 2"],
  "diagram": "implicit", "diagram_title": "Titre du schéma"
}
-->
```

`chips`, `pills`, `level`, `result_*` (sauf `result_text`), `diagram` et `diagram_title` sont facultatifs. Les valeurs peuvent contenir du HTML.

### Étapes

```html
<section class="step" data-title="Créer le projet" data-min="15">
  …contenu HTML…
</section>
```

Les étapes sont numérotées automatiquement. `data-min` est une durée en minutes ; un texte (`à la demande`, `bonus`) s'affiche tel quel et ne compte pas dans la durée totale.

### Marqueurs remplacés au build

Les valeurs d'attributs ne peuvent pas contenir de guillemets doubles.

| Marqueur | Rôle |
|---|---|
| `<!--CODE path="Projet/app/src/…" -->` | Insère un fichier **réel** de `LABS/`. `from="…"` et `to="…"` découpent un extrait : de la première ligne qui contient `from` à la première ligne suivante qui contient `to`. `plus="1"` ajoute des lignes après `to`, `before="1"` des lignes avant `from` (pour garder un `@Override`). |
| `<!--SNIP lang="java" title="…"-->code<!--/SNIP-->` | Code écrit dans la page : états intermédiaires, variantes. |
| `<!--IMG src="images/tpN/x.png" alt="…" caption="…" phone width="200"-->` | Capture ; `phone` l'affiche dans un cadre de téléphone (cadre paysage automatique si l'image est plus large que haute). Sans `phone`, image pleine largeur. |
| `<!--DIAGRAM name="implicit"-->` | Schéma « dessiné à la main », défini dans `build.py` (`build`, `hellotoast`, `twoactivities`, `implicit`, `lifecycle`). Peut aussi servir de `diagram` dans le META : il s'affiche alors sur l'accueil du TP. |

Options communes à `CODE` et `SNIP` :

- `title="…"` : nom affiché au-dessus du code (par défaut, le chemin sans le nom du projet) ;
- `mark="a|b"` : surligne les lignes qui contiennent l'un de ces textes ;
- `hl="3,5-7"` : surligne des numéros de ligne ;
- `note="…"` : légende sous le bloc surligné (`note=""` la supprime) ;
- `lang="…"` : `java`, `kts`, `groovy`, `xml`, `toml`, `shell`, `log`, `tree`, `text` (pour `CODE`, déduit de l'extension).

### Composants

```html
<div class="callout warn"><svg class="ico" aria-hidden="true"><use href="#i-alert"/></svg><div>
  <p class="lbl">Piège classique</p>
  <p>…</p>
</div></div>
```

Variantes de `callout` : `info` (icône `#i-info`), `tip` (`#i-bulb`), `warn` (`#i-alert`) et `diff` (`#i-diff`, pour signaler un écart entre l'énoncé et le projet de référence). Autres composants :

- `<div class="checkpoint">` : point de contrôle en fin d'étape ;
- `<ol class="steps-list" start="4">` : liste d'actions numérotées, `start` compris ;
- `<div class="table-wrap"><table>…` : tableau défilant sur mobile ;
- `<div class="phones">` : plusieurs captures côte à côte (restent sur une ligne sur mobile) ; `<div class="phones land">` pour des captures en paysage, qui passent l'une sous l'autre sur mobile ;
- `<details class="reveal"><summary>Voir le journal obtenu</summary>…</details>` : contenu à déplier (résultat attendu, solution) ;
- le quiz :

```html
<div class="quiz">
  <div class="q" data-ok="b">
    <p class="q-t">1. Question ?</p>
    <div class="opts">
      <button type="button" data-k="a"><span class="k">A</span><span>Réponse A</span></button>
      <button type="button" data-k="b"><span class="k">B</span><span>Réponse B</span></button>
    </div>
    <p class="expl">Explication affichée après la réponse.</p>
  </div>
  <p class="quiz-score" aria-live="polite"></p>
  <p><button type="button" class="btn ghost small quiz-reset" hidden>Recommencer le quiz</button></p>
</div>
```

## Publication

Le dépôt des TP, `labs-android-uasz`, reste privé. Le site est publié depuis un dépôt public à part, `codelab-android-uasz`, qui ne contient que ce dossier `docs/` (à sa racine) : <https://massaly2609.github.io/codelab-android-uasz/>. Dans ce dépôt, GitHub Pages est réglé sur **Deploy from a branch**, branche `main`, dossier `/ (root)`.

Pour mettre le site à jour après un TP, depuis la racine de `LABS` :

```powershell
python docs/source/build.py
git add docs
git commit -m "Site : TP N"
git push origin main
git subtree push --prefix docs site main
```

`site` est le remote du dépôt public (`git remote add site https://github.com/Massaly2609/codelab-android-uasz.git`, une seule fois). La page est en ligne une à deux minutes après le push.
