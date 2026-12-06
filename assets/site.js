/* Codelabs Android · UASZ — navigation par étapes, progression enregistrée dans le navigateur,
   temps restant, copie du code, onglets, quiz, visionneuse d'images, thème clair/sombre. */
(function () {
  var NS = 'codelab-android-uasz';
  var root = document.documentElement;
  var body = document.body;

  function load(key) { try { return JSON.parse(localStorage.getItem(key) || 'null'); } catch (e) { return null; } }
  function store(key, val) { try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) {} }
  function fmt(min) {
    if (min < 60) return min + ' min';
    var h = Math.floor(min / 60), m = min % 60;
    return h + ' h' + (m ? ' ' + (m < 10 ? '0' : '') + m : '');
  }
  function countDone(st, n) {
    if (!st || !st.done) return 0;
    var c = 0;
    for (var i = 1; i <= n; i++) if (st.done[i]) c++;
    return c;
  }

  /* ---------------------------------------------------------------- Page d'un TP */
  function initTP() {
    var tp = body.getAttribute('data-tp');
    var page = body.getAttribute('data-href');
    var label = body.getAttribute('data-label');
    var KEY = NS + ':' + tp;
    var steps = Array.prototype.slice.call(document.querySelectorAll('.step'));
    var N = steps.length;
    var intro = document.getElementById('intro');
    var course = document.getElementById('course');
    var prev = document.getElementById('prev');
    var next = document.getElementById('next');
    var nextLabel = document.getElementById('nextLabel');
    var sidebar = document.getElementById('sidebar');
    var toggle = document.getElementById('stepsToggle');
    var stTitle = document.getElementById('stTitle');
    var bar = document.getElementById('bar');
    var resume = document.getElementById('resume');
    var baseTitle = document.title;
    var state = load(KEY) || {};
    state.done = state.done || {};
    var current = 0;

    function minutes(i) { var v = parseInt(steps[i].getAttribute('data-min'), 10); return isNaN(v) ? 0 : v; }
    function remaining(from) { var t = 0; for (var i = from - 1; i < N; i++) t += minutes(i); return t; }

    function marks() {
      document.querySelectorAll('.side-item, .mod').forEach(function (a) {
        var k = +a.getAttribute('data-n');
        var ok = !!state.done[k];
        a.classList.toggle('done', ok);
        var num = a.querySelector('.num');
        if (num) num.textContent = ok ? '✓' : String(k);
      });
      var c = countDone(state, N);
      if (bar) bar.style.width = Math.round(100 * c / N) + '%';
      if (resume) {
        var last = state.last || 0;
        resume.hidden = !(last > 1 && c < N);
        if (!resume.hidden) {
          resume.href = '#etape-' + last;
          resume.querySelector('span').textContent = 'Reprendre à l’étape ' + last;
        }
      }
    }

    function render() {
      var m = /^#etape-(\d+)$/.exec(location.hash);
      var n = m ? Math.min(Math.max(parseInt(m[1], 10), 1), N) : 0;
      if (!n) {
        current = 0;
        intro.hidden = false; course.hidden = true;
        document.querySelectorAll('[data-progress]').forEach(function (el) { el.textContent = N + ' étapes'; });
        document.querySelectorAll('[data-remaining]').forEach(function (el) { el.textContent = '≈ ' + fmt(remaining(1)); });
        document.title = baseTitle;
        marks();
        return;
      }
      current = n;
      intro.hidden = true; course.hidden = false;
      steps.forEach(function (s, i) { s.hidden = (i + 1) !== n; });
      document.querySelectorAll('.side-item').forEach(function (a) {
        var on = +a.getAttribute('data-n') === n;
        a.classList.toggle('active', on);
        if (on) a.setAttribute('aria-current', 'step'); else a.removeAttribute('aria-current');
      });
      var left = remaining(n);
      document.querySelectorAll('[data-progress]').forEach(function (el) { el.textContent = 'Étape ' + n + ' sur ' + N; });
      document.querySelectorAll('[data-remaining]').forEach(function (el) { el.textContent = left ? '≈ ' + fmt(left) + ' restantes' : 'Dernière ligne droite'; });
      var title = steps[n - 1].getAttribute('data-title');
      stTitle.textContent = title;
      document.title = title + ' · ' + baseTitle;
      prev.href = n > 1 ? '#etape-' + (n - 1) : '#';
      next.href = n < N ? '#etape-' + (n + 1) : 'index.html#parcours';
      nextLabel.textContent = n < N ? 'Suivant' : 'Terminer le TP';
      sidebar.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
      state.last = n;
      store(KEY, state);
      store(NS + ':recent', { tp: tp, href: page + '#etape-' + n, label: label + ' · étape ' + n });
      marks();
      window.scrollTo(0, 0);
    }

    next.addEventListener('click', function () { if (current) { state.done[current] = true; store(KEY, state); } });
    toggle.addEventListener('click', function () {
      var open = sidebar.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('keydown', function (e) {
      if (!current || e.altKey || e.ctrlKey || e.metaKey) return;
      var t = e.target.tagName;
      if (t === 'INPUT' || t === 'TEXTAREA' || t === 'SELECT') return;
      if (e.key === 'ArrowRight') next.click();
      if (e.key === 'ArrowLeft') prev.click();
    });
    window.addEventListener('hashchange', render);
    render();
  }

  /* ---------------------------------------------------------------- Accueil du site */
  function initHome() {
    var total = 0, totalDone = 0;
    document.querySelectorAll('.tp-card[data-tp]').forEach(function (card) {
      var n = +card.getAttribute('data-n');
      var href = card.getAttribute('data-href');
      var st = load(NS + ':' + card.getAttribute('data-tp'));
      var c = countDone(st, n);
      total += n; totalDone += c;
      card.querySelector('.mini-bar span').style.width = Math.round(100 * c / n) + '%';
      var status = card.querySelector('[data-status]');
      var btn = card.querySelector('[data-go]');
      card.classList.toggle('done', c >= n);
      if (c >= n) {
        status.textContent = 'Terminé ✓ · ' + n + ' étapes';
        btn.querySelector('span').textContent = 'Revoir le TP';
      } else if (st && st.last) {
        status.textContent = c + ' / ' + n + ' étapes validées';
        btn.href = href + '#etape-' + st.last;
        btn.querySelector('span').textContent = 'Reprendre · étape ' + st.last;
      } else {
        status.textContent = 'Pas encore commencé · ' + n + ' étapes';
      }
    });
    var gp = document.getElementById('globalProgress');
    if (gp && total) gp.textContent = 'Votre progression : ' + totalDone + ' / ' + total + ' étapes';
    var recent = load(NS + ':recent');
    var rb = document.getElementById('resumeAll');
    if (rb && recent && recent.href) {
      rb.hidden = false;
      rb.href = recent.href;
      rb.querySelector('span').textContent = 'Reprendre : ' + recent.label;
    }
  }

  /* ---------------------------------------------------------------- Copier le code */
  document.addEventListener('click', function (e) {
    var btn = e.target.closest('.copy');
    if (!btn) return;
    var code = btn.closest('.code').querySelector('code');
    var lbl = btn.querySelector('span');
    function fini(txt) {
      lbl.textContent = txt; btn.classList.add('ok');
      setTimeout(function () { lbl.textContent = 'Copier'; btn.classList.remove('ok'); }, 2000);
    }
    function selectionner() {
      var r = document.createRange(); r.selectNodeContents(code);
      var s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
      fini('Ctrl+C');
    }
    try {
      navigator.clipboard.writeText(code.textContent).then(function () { fini('Copié !'); }, selectionner);
    } catch (err) { selectionner(); }
  });

  /* ---------------------------------------------------------------- Onglets */
  document.querySelectorAll('.tabs').forEach(function (tabs) {
    var btns = Array.prototype.slice.call(tabs.querySelectorAll('[role="tab"]'));
    btns.forEach(function (b) {
      b.addEventListener('click', function () {
        btns.forEach(function (o) {
          var on = o === b;
          o.setAttribute('aria-selected', on ? 'true' : 'false');
          document.getElementById(o.getAttribute('aria-controls')).hidden = !on;
        });
      });
    });
  });

  /* ---------------------------------------------------------------- Quiz */
  document.querySelectorAll('.quiz').forEach(function (quiz) {
    var qs = Array.prototype.slice.call(quiz.querySelectorAll('.q'));
    var score = quiz.querySelector('.quiz-score');
    var reset = quiz.querySelector('.quiz-reset');
    var good = 0, answered = 0;
    function maj() {
      if (!answered) { score.textContent = ''; if (reset) reset.hidden = true; return; }
      if (reset) reset.hidden = false;
      score.textContent = answered < qs.length
        ? good + ' bonne(s) réponse(s) sur ' + answered + '…'
        : 'Score : ' + good + ' / ' + qs.length + (good === qs.length ? ' — parfait !' : good >= qs.length / 2 ? ' — bien joué, relisez les explications.' : ' — relisez les étapes concernées.');
    }
    qs.forEach(function (q) {
      var ok = q.getAttribute('data-ok');
      var opts = Array.prototype.slice.call(q.querySelectorAll('.opts button'));
      opts.forEach(function (b) {
        b.addEventListener('click', function () {
          if (q.classList.contains('answered')) return;
          q.classList.add('answered'); answered++;
          var right = b.getAttribute('data-k') === ok;
          if (right) good++;
          opts.forEach(function (o) { o.disabled = true; if (o.getAttribute('data-k') === ok) o.classList.add('right'); });
          if (!right) b.classList.add('wrong');
          maj();
        });
      });
    });
    if (reset) reset.addEventListener('click', function () {
      good = 0; answered = 0;
      qs.forEach(function (q) {
        q.classList.remove('answered');
        q.querySelectorAll('.opts button').forEach(function (o) { o.disabled = false; o.classList.remove('right', 'wrong'); });
      });
      maj();
    });
  });

  /* ---------------------------------------------------------------- Visionneuse d'images */
  (function () {
    var dlg = document.createElement('dialog');
    if (typeof dlg.showModal !== 'function') return;
    dlg.className = 'lightbox';
    dlg.innerHTML = '<form method="dialog"><button class="icon-btn" aria-label="Fermer l’image">✕</button></form><img alt="">';
    body.appendChild(dlg);
    var big = dlg.querySelector('img');
    document.addEventListener('click', function (e) {
      var img = e.target.closest('.shot img, .phone img');
      if (!img) return;
      big.src = img.currentSrc || img.src; big.alt = img.alt;
      dlg.showModal();
    });
    dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
  })();

  /* ---------------------------------------------------------------- Thème clair / sombre */
  var themeBtn = document.getElementById('theme');
  function sombre() {
    var t = root.getAttribute('data-theme');
    return t ? t === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  function icone() { if (themeBtn) themeBtn.querySelector('use').setAttribute('href', sombre() ? '#i-sun' : '#i-moon'); }
  if (themeBtn) themeBtn.addEventListener('click', function () {
    var t = sombre() ? 'light' : 'dark';
    root.setAttribute('data-theme', t);
    try { localStorage.setItem('codelab-theme', t); } catch (e) {}
    icone();
  });
  icone();

  /* ---------------------------------------------------------------- Imprimer le TP */
  document.querySelectorAll('[data-print]').forEach(function (a) {
    a.addEventListener('click', function (e) { e.preventDefault(); window.print(); });
  });

  if (body.getAttribute('data-page') === 'tp') initTP();
  if (body.getAttribute('data-page') === 'home') initHome();
})();
