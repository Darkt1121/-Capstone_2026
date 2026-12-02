/* Modo oscuro por defecto ("Obsidian Ledger") con soporte de modo claro en #tema.
   Se aplica antes de dibujar para evitar parpadeo. */
(function () {
  // Lee el tema guardado (oscuro si no hay ninguno)
  var t = null;
  try { t = localStorage.getItem('finflow-tema'); } catch (e) { /* sin almacenamiento */ }
  if (t !== 'light' && t !== 'dark') t = 'dark';
  // Aplica el tema a la página
  document.documentElement.setAttribute('data-bs-theme', t);
  // Color de la barra del navegador en el celular
  var m = document.querySelector('meta[name="theme-color"]');
  if (m) m.setAttribute('content', t === 'dark' ? '#090D16' : '#F8FAFC');
})();
