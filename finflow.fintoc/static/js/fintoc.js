/* Abre el widget de Fintoc (es la única parte que necesita JavaScript). Cuando termina, manda el
   exchange_token al servidor con el formulario #fintoc-listo; si el usuario lo cierra, lo manda vacío. */
(function () {
  var form = document.getElementById('fintoc-listo');
  if (!form) return;
  // Pone el token en el formulario y lo envía al servidor
  var enviar = function (token) { form.querySelector('[name="exchange_token"]').value = token || ''; form.submit(); };
  // Si no cargó el script de Fintoc, vuelve sin conectar
  if (!window.Fintoc) { enviar(''); return; }
  // Crea la ventana de Fintoc con las llaves del formulario
  var widget = window.Fintoc.create({
    publicKey: form.dataset.llave,
    widgetToken: form.dataset.widget,
    onSuccess: function (li) { enviar(li.exchangeToken); },
    onExit: function () { enviar(''); },
  });
  // La abre
  if (widget && typeof widget.open === 'function') widget.open();
})();
