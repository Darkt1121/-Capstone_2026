/* Abre el widget de Fintoc (es la única parte que necesita JavaScript). Cuando termina, manda el
   exchange_token al servidor con el formulario #fintoc-listo; si el usuario lo cierra, lo manda vacío. */
(function () {
  // Sale si no está el formulario
  var form = document.getElementById('fintoc-listo');
  if (!form) return;
  // Envía el token al servidor
  var enviar = function (token) { form.querySelector('[name="exchange_token"]').value = token || ''; form.submit(); };
  // Sin widget, vuelve sin conexión
  if (!window.Fintoc) { enviar(''); return; }
  // Crea el widget de Fintoc
  var widget = window.Fintoc.create({
    publicKey: form.dataset.llave,
    widgetToken: form.dataset.widget,
    onSuccess: function (li) { enviar(li.exchangeToken); },
    onExit: function () { enviar(''); },
  });
  // Abre el widget
  if (widget && typeof widget.open === 'function') widget.open();
})();
