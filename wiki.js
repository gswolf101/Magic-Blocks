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
