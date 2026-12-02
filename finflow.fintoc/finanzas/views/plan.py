# Plan: presupuestos por categoría, metas de ahorro y reglas de clasificación.

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import DeleteView

from ..forms import MetaForm, PresupuestoForm, ReglaForm
from ..models import MetaAhorro, Presupuesto, Regla
from ..navegacion import AVISO_DEMO, con_datos, es_demo, sin_demo, sit_de
from ..servicios.util import sumar_dias, clave_mes
from .comun import categorias, con_exceso

MAX_METAS = 20
ETIQUETA_META = {'ok': ('badge-negocio', 'En ritmo'), 'justo': ('badge-review', 'Ajustado'), 'mal': ('text-bg-danger', 'No alcanza')}
BARRA_META = {'ok': 'bg-success', 'justo': 'bg-warning', 'mal': 'bg-danger'}


# Borra un presupuesto, una meta o una regla del usuario (solo con POST; el de otro usuario da 404).
# El usuario de ejemplo no puede borrar nada.
class BorrarPropio(LoginRequiredMixin, DeleteView):

    http_method_names = ['post']
    success_url = reverse_lazy('plan')

    # Solo los del usuario (el de otro da 404).
    def get_queryset(self):
        return self.model.objects.filter(usuario=self.request.user)

    # El usuario de ejemplo no puede borrar.
    def post(self, request, *args, **kwargs):
        if es_demo(request.user):
            messages.info(request, AVISO_DEMO)
            return redirect('plan')
        return super().post(request, *args, **kwargs)


# La pantalla del plan. Si un formulario viene con errores, se vuelve a mostrar con ellos.
@con_datos
def plan(request, form_presupuesto=None, form_meta=None, form_regla=None):
    sit = sit_de(request)
    d = sit['d']
    metas = []
    for m in sit['metas']:
        g = m['estado']
        metas.append({**m, 'g': g, 'etiqueta': ETIQUETA_META[g['state']], 'barra': BARRA_META[g['state']], 'en_plazo': d['today'] <= m['fecha'],
                      'sobra_poco': g['surplus'] is not None and g['surplus'] < g['needed'], 'sobra': max(0, g['surplus'] or 0)})
    reglas = list(Regla.objects.filter(usuario=request.user).order_by('id'))
    return render(request, 'finanzas/plan.html', {
        'sit': sit, 'ym': clave_mes(d['today']), 'presupuestos': con_exceso(sit['presupuestos']), 'metas': metas, 'reglas': reglas,
        'usan_regla': sum(1 for t in d['txs'] if t['source'] == 'regla'), 'categorias': categorias(sit), 'fecha_min': sumar_dias(d['today'], 1),
        'form_presupuesto': form_presupuesto or PresupuestoForm(), 'form_meta': form_meta or MetaForm(), 'form_regla': form_regla or ReglaForm(),
        'ids_presupuesto': {p.categoria: p.id for p in Presupuesto.objects.filter(usuario=request.user)}})


# Crea o actualiza el tope de una categoría.
@require_POST
@sin_demo
def guardar_presupuesto(request):
    form = PresupuestoForm(request.POST)
    if not form.is_valid():
        return plan(request, form_presupuesto=form)
    Presupuesto.objects.update_or_create(usuario=request.user, categoria=form.cleaned_data['categoria'], defaults={'monto': form.cleaned_data['monto']})
    return redirect('plan')


# Crea una meta de ahorro (máximo 20).
@require_POST
@sin_demo
def guardar_meta(request):
    form = MetaForm(request.POST)
    if not form.is_valid():
        return plan(request, form_meta=form)
    if MetaAhorro.objects.filter(usuario=request.user).count() >= MAX_METAS:
        messages.error(request, f'Puedes tener hasta {MAX_METAS} metas.')
    else:
        meta = form.save(commit=False)
        meta.usuario = request.user
        meta.save()
    return redirect('plan')


# Suma el aporte mensual a lo ahorrado de la meta.
@require_POST
@sin_demo
def aportar_meta(request, meta_id):
    with transaction.atomic():
        m = get_object_or_404(MetaAhorro.objects.select_for_update(), usuario=request.user, id=meta_id)
        if m.aporte:
            m.ahorrado += m.aporte
            m.save(update_fields=['ahorrado'])
    return redirect('plan')


# Crea o actualiza una regla de clasificación.
@require_POST
@sin_demo
def guardar_regla(request):
    form = ReglaForm(request.POST)
    if not form.is_valid():
        return plan(request, form_regla=form)
    Regla.objects.update_or_create(usuario=request.user, texto=form.cleaned_data['texto'],
                                   defaults={'categoria': form.cleaned_data['categoria'], 'ambito': form.cleaned_data['ambito']})
    return redirect('plan')
