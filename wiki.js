// Magic & Blocks wiki (site estatico: funciona direto no GitHub Pages ou abrindo o arquivo no navegador).
// Busca da barra lateral: filtra a lista e as entradas da pagina pelo nome.
// Destaca na lista a entrada que esta visivel na tela.
(function () {
  var input = document.getElementById('busca');
  var links = Array.prototype.slice.call(document.querySelectorAll('.side-list a'));
  var entries = Array.prototype.slice.call(document.querySelectorAll('.entry'));
  if (!input) return;

  function norm(s) {
    return s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  }

  input.addEventListener('input', function () {
    var q = norm(input.value.trim());
    entries.forEach(function (e, i) {
      var show = !q || norm(e.getAttribute('data-name')).indexOf(q) >= 0 || norm(e.textContent).indexOf(q) >= 0;
      e.style.display = show ? '' : 'none';
      if (links[i]) links[i].style.display = show ? '' : 'none';
    });
  });

  if ('IntersectionObserver' in window) {
    var obs = new IntersectionObserver(function (items) {
      items.forEach(function (it) {
        if (!it.isIntersecting) return;
        links.forEach(function (a) { a.classList.toggle('on', a.getAttribute('href') === '#' + it.target.id); });
      });
    }, { rootMargin: '-40% 0px -55% 0px' });
    entries.forEach(function (e) { obs.observe(e); });
  }
})();

// Armaduras girando na aba Sets: giram sozinhas e dá para arrastar (mouse ou dedo).
(function () {
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  Array.prototype.forEach.call(document.querySelectorAll('.spin'), function (el) {
    var n = parseInt(el.getAttribute('data-frames'), 10) || 1, f = 0, dragX = null, startF = 0, pausedUntil = 0, visible = true;
    function show(i) { f = ((i % n) + n) % n; el.style.backgroundPosition = (n > 1 ? f / (n - 1) * 100 : 0) + '% 0'; }
    show(0);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (it) { visible = it[0].isIntersecting; }).observe(el);
    }
    if (!calm) setInterval(function () { if (visible && dragX === null && Date.now() > pausedUntil) show(f + 1); }, 110);
    el.addEventListener('pointerdown', function (e) { dragX = e.clientX; startF = f; el.classList.add('drag'); el.setPointerCapture(e.pointerId); });
    el.addEventListener('pointermove', function (e) { if (dragX !== null) show(startF - Math.round((e.clientX - dragX) / 12)); });
    function end() { dragX = null; el.classList.remove('drag'); pausedUntil = Date.now() + 2500; }
    el.addEventListener('pointerup', end);
    el.addEventListener('pointercancel', end);
  });
})();

// Clique num print para ver grande.
(function () {
  var imgs = document.querySelectorAll('.prints img');
  if (!imgs.length) return;
  var box = document.createElement('div');
  box.className = 'lightbox';
  box.innerHTML = '<img alt=""><p></p>';
  document.body.appendChild(box);
  function close() { box.classList.remove('on'); }
  box.addEventListener('click', close);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  Array.prototype.forEach.call(imgs, function (img) {
    img.addEventListener('click', function () {
      box.querySelector('img').src = img.src;
      box.querySelector('p').textContent = img.alt || '';
      box.classList.add('on');
    });
  });
})();

// Lupa flutuante: fica no canto superior esquerdo, acompanha a rolagem e abre a busca da página.
(function () {
  var main = document.getElementById('busca');
  if (!main) return;
  var btn = document.createElement('button');
  btn.className = 'fab-search';
  btn.type = 'button';
  btn.setAttribute('aria-label', 'Buscar nesta página');
  btn.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><circle cx="10" cy="10" r="6.5" fill="none" stroke="currentColor" stroke-width="2.6"/><line x1="15" y1="15" x2="21" y2="21" stroke="currentColor" stroke-width="2.8" stroke-linecap="round"/></svg>';
  var bar = document.createElement('div');
  bar.className = 'fab-bar';
  bar.innerHTML = '<input type="search" placeholder="Buscar nesta página..." aria-label="Buscar nesta página"><span class="fab-count"></span>';
  document.body.appendChild(btn);
  document.body.appendChild(bar);
  var inp = bar.querySelector('input'), count = bar.querySelector('.fab-count');
  function visible() {
    return Array.prototype.filter.call(document.querySelectorAll('.entry'), function (e) { return e.style.display !== 'none'; });
  }
  function open() { document.body.classList.add('fab-open'); bar.classList.add('on'); btn.classList.add('on'); inp.value = main.value; inp.focus(); inp.select(); }
  function close() { document.body.classList.remove('fab-open'); bar.classList.remove('on'); btn.classList.remove('on'); }
  var sideList = document.querySelector('.side-list');
  if (sideList) sideList.addEventListener('click', function (e) { if (e.target.closest('a')) close(); });
  btn.addEventListener('click', function () { bar.classList.contains('on') ? close() : open(); });
  inp.addEventListener('input', function () {
    main.value = inp.value;
    main.dispatchEvent(new Event('input'));
    var n = visible().length;
    count.textContent = inp.value.trim() ? n + (n === 1 ? ' resultado' : ' resultados') : '';
  });
  inp.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') {
      var v = visible()[0];
      if (v) { v.scrollIntoView({ behavior: 'smooth', block: 'start' }); close(); }
    } else if (e.key === 'Escape') { close(); }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && !/INPUT|TEXTAREA/.test((document.activeElement || {}).tagName || '')) { e.preventDefault(); open(); }
  });
})();

// Sub-abas (Classes, Dimensões): mostra um painel por vez. O link da barra lateral (ou a âncora do endereço)
// abre o painel certo; buscando, todos aparecem.
(function () {
  var bar = document.querySelector('.subtabs');
  if (!bar) return;
  var buttons = Array.prototype.slice.call(bar.querySelectorAll('button'));
  function pane(id) {
    return document.querySelector('[data-pane-id="' + id + '"]') || document.getElementById(id);
  }
  var panes = buttons.map(function (b) { return pane(b.getAttribute('data-pane')); });
  function show(i) {
    panes.forEach(function (p, k) { if (p) p.hidden = k !== i; });
    buttons.forEach(function (b, k) { b.classList.toggle('on', k === i); });
  }
  function fromHash() {
    var el = location.hash ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null;
    if (el) {
      for (var i = 0; i < panes.length; i++) {
        if (panes[i] && (panes[i] === el || panes[i].contains(el))) { show(i); el.scrollIntoView(); return; }
      }
    }
    show(0);
  }
  buttons.forEach(function (b, i) {
    b.addEventListener('click', function () { show(i); history.replaceState(null, '', '#' + b.getAttribute('data-pane')); });
  });
  window.addEventListener('hashchange', fromHash);
  var input = document.getElementById('busca');
  if (input) {
    input.addEventListener('input', function () {
      if (input.value.trim()) {
        panes.forEach(function (p) { if (p) p.hidden = false; });
        buttons.forEach(function (b) { b.classList.remove('on'); });
      } else {
        fromHash();
      }
    });
  }
  fromHash();
})();
