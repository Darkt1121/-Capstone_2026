/* Abre el widget de Fintoc (es la única parte que necesita JavaScript). Cuando termina, manda el
   exchange_token al servidor con el formulario #fintoc-listo; si el usuario lo cierra, lo manda vacío. */
(function () {
  var form = document.getElementById('fintoc-listo');
  if (!form) return;
  var enviar = function (token) { form.querySelector('[name="exchange_token"]').value = token || ''; form.submit(); };
  if (!window.Fintoc) { enviar(''); return; }
  var widget = window.Fintoc.create({
    publicKey: form.dataset.llave,
    widgetToken: form.dataset.widget,
    onSuccess: function (li) { enviar(li.exchangeToken); },
    onExit: function () { enviar(''); },
  });
  if (widget && typeof widget.open === 'function') widget.open();
})();
