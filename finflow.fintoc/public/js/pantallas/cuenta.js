/* Pantalla para crear cuenta o entrar con correo y contraseña, y para recuperar la contraseña. */
import { S, brand, panel, BADGE, getModo } from '../app/estado.js';

const marco = (titulo, sub, cuerpo) => panel(`
    <button class="btn btn-outline-secondary btn-sm touch-btn mb-3" data-act="go-landing">← Volver al inicio</button>
    <div class="card card-spotlight"><div class="card-body p-4 p-sm-5">
      <div class="mb-4">${brand()}</div>
      <h1 class="h3 fw-bold mb-1">${titulo}</h1>
      ${sub ? `<p class="small text-body-secondary mb-4">${sub}</p>` : '<div class="mb-3"></div>'}
      ${cuerpo}
    </div></div>`);
const mensajes = '<div class="text-danger small mb-3" id="auth-error" role="alert"></div><div class="text-success small mb-3" id="auth-ok" role="status"></div>';

// acceso
export function viewAuth() {
  if (S.authMode === 'olvide') {
    return marco('¿Olvidaste tu contraseña?', 'Escribe el correo de tu cuenta y te enviamos un enlace seguro para crear una nueva.', `
      <form data-form="olvide">
        <div class="mb-3"><label class="form-label small" for="email">Correo electrónico</label><input class="form-control" id="email" type="email" required autocomplete="email" placeholder="tu@correo.cl"></div>
        ${mensajes}
        <button class="btn btn-primary w-100 py-2" type="submit">Enviar enlace de recuperación</button>
      </form>
      <p class="small text-center mt-4 mb-0"><a href="#" data-act="go-auth" data-modo="entrar">Volver a iniciar sesión</a></p>`);
  }
  if (S.authMode === 'nueva') {
    return marco('Crea tu contraseña nueva', 'Usa al menos 8 caracteres. Al guardar se cerrarán sesiones en otros dispositivos.', `
      <form data-form="nueva-clave">
        <div class="mb-3"><label class="form-label small" for="pass">Contraseña nueva</label><input class="form-control" id="pass" type="password" required minlength="8" autocomplete="new-password" placeholder="Mínimo 8 caracteres"></div>
        <div class="mb-3"><label class="form-label small" for="pass2">Repite la contraseña</label><input class="form-control" id="pass2" type="password" required minlength="8" autocomplete="new-password" placeholder="Repite tu contraseña"></div>
        ${mensajes}
        <button class="btn btn-primary w-100 py-2" type="submit">Guardar y entrar</button>
      </form>`);
  }
  const entrar = S.authMode === 'entrar';
  const modo = getModo();
  const subRegistro = modo === 'personal'
    ? 'Configura tu espacio personal para ordenar tus gastos, metas y saldo disponible.'
    : 'Configura tu espacio para separar ingresos de negocio, impuestos SII y gastos personales.';
  const chipPerfil = entrar ? '' : `<div class="subtile py-2 px-3 mb-3 d-flex justify-content-between align-items-center small">
    <span>Perfil elegido: <span class="badge ${modo === 'personal' ? BADGE.personal : BADGE.negocio} ms-1">${modo === 'personal' ? 'Personal' : 'Negocio / Independiente'}</span></span>
    <a href="#" data-act="elegir-perfil">Cambiar</a>
  </div>`;
  return marco(entrar ? 'Entra a tu cuenta' : 'Crea tu cuenta en FinFlow', entrar ? 'Accede a tus cuentas, reglas y proyecciones guardadas.' : subRegistro, `
      ${chipPerfil}
      <form data-form="login">
        ${entrar ? '' : '<div class="mb-3"><label class="form-label small" for="nombre">Nombre</label><input class="form-control" id="nombre" required maxlength="80" autocomplete="name" placeholder="Ej: Valentina Rojas"></div>'}
        <div class="mb-3"><label class="form-label small" for="email">Correo electrónico</label><input class="form-control" id="email" type="email" required autocomplete="email" placeholder="tu@correo.cl"></div>
        <div class="mb-3"><label class="form-label small" for="pass">Contraseña</label><input class="form-control" id="pass" type="password" required ${entrar ? 'autocomplete="current-password"' : 'minlength="8" autocomplete="new-password" placeholder="Mínimo 8 caracteres"'}>
          ${entrar ? '<div class="text-end mt-1"><a href="#" class="small" data-act="go-auth" data-modo="olvide">¿Olvidaste tu contraseña?</a></div>' : ''}</div>
        <div class="text-danger small mb-3" id="auth-error" role="alert"></div>
        <button class="btn btn-primary w-100 py-2" type="submit">${entrar ? 'Entrar' : 'Crear cuenta'}</button>
      </form>
      ${entrar ? '' : '<p class="small text-body-secondary text-center mt-3 mb-0">Antes de guardar tus movimientos te pediremos tu autorización expresa. Revisa la <a href="#" data-act="politica">política de privacidad</a>.</p>'}
      <p class="small text-center mt-3 pt-2 border-top mb-0">${entrar ? '¿No tienes cuenta?' : '¿Ya tienes cuenta?'} <a href="#" data-act="go-auth" data-modo="${entrar ? 'registro' : 'entrar'}">${entrar ? 'Créala gratis' : 'Inicia sesión'}</a></p>`);
}
