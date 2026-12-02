/* Modo oscuro por defecto ("Obsidian Ledger") con soporte de modo claro en #tema.
   Se aplica antes de dibujar para evitar parpadeo. */
(function () {
  var t = null;
  try { t = localStorage.getItem('finflow-tema'); } catch (e) { /* sin almacenamiento */ }
  if (t !== 'light' && t !== 'dark') t = 'dark';
  document.documentElement.setAttribute('data-bs-theme', t);
  var m = document.querySelector('meta[name="theme-color"]');
  if (m) m.setAttribute('content', t === 'dark' ? '#090D16' : '#F8FAFC');
})();
