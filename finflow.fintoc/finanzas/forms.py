# Formularios de finanzas: configuración inicial, cartolas, mínimo, presupuestos, metas, reglas, movimientos y boletas.

from django import forms

from .models import MetaAhorro, Presupuesto, Regla
from .servicios.util import normalizar

AMBITOS = [('personal', 'Personal'), ('negocio', 'Negocio')]
BANCOS = ['BancoEstado CuentaRUT', 'Mercado Pago', 'Banco de Chile', 'Santander', 'MACH', 'Otro banco']
MAX_BOLETA = 2 * 1024 * 1024


# Paso 1: enfoque, nombre del titular y consentimiento.
class BienvenidaForm(forms.Form):
    modo = forms.ChoiceField(choices=[('negocio', 'Negocio'), ('personal', 'Personal')], widget=forms.RadioSelect(attrs={'class': 'form-check-input'}))
    titular = forms.CharField(min_length=3, max_length=120, widget=forms.TextInput(attrs={
        'class': 'form-control', 'placeholder': 'Ej: Valentina Rojas Fuentes', 'autocomplete': 'name'}))
    consentimiento = forms.BooleanField(required=True, error_messages={'required': 'Necesitamos tu autorización para guardar tus movimientos.'})


# Paso 2: subir cartola (banco, archivo y clave del PDF si tiene).
class CartolaForm(forms.Form):
    banco = forms.ChoiceField(choices=[(b, b) for b in BANCOS])
    archivo = forms.FileField(error_messages={'required': 'Elige el archivo de tu cartola.'})
    clave = forms.CharField(required=False, strip=False, widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'off'}))


# Saldo mínimo que el usuario quiere proteger.
class MinimoForm(forms.Form):
    minimo = forms.IntegerField(min_value=0, max_value=2_000_000_000)


# Tope mensual de gasto para una categoría.
class PresupuestoForm(forms.ModelForm):
    class Meta:
        model = Presupuesto
        fields = ['categoria', 'monto']

    monto = forms.IntegerField(min_value=1, max_value=2_000_000_000, error_messages={'min_value': 'El tope debe ser mayor que cero.'})

    # Categoría en minúsculas y sin espacios en los bordes.
    def clean_categoria(self):
        return self.cleaned_data['categoria'].strip().lower()[:40]


# Meta de ahorro: nombre, monto, fecha, cuánto lleva y aporte mensual.
class MetaForm(forms.ModelForm):
    class Meta:
        model = MetaAhorro
        fields = ['nombre', 'monto', 'fecha', 'ahorrado', 'aporte']

    monto = forms.IntegerField(min_value=1, max_value=2_000_000_000)
    ahorrado = forms.IntegerField(min_value=0, max_value=2_000_000_000, required=False)
    aporte = forms.IntegerField(min_value=0, max_value=2_000_000_000, required=False)

    # Si lo deja vacío, cuenta como 0.
    def clean_ahorrado(self):
        return self.cleaned_data.get('ahorrado') or 0

    # Si lo deja vacío, cuenta como 0.
    def clean_aporte(self):
        return self.cleaned_data.get('aporte') or 0


# Regla de clasificación: si la glosa dice X, va a tal categoría y ámbito.
class ReglaForm(forms.ModelForm):
    class Meta:
        model = Regla
        fields = ['texto', 'categoria', 'ambito']

    # Texto normalizado (sin tildes, mayúsculas) de al menos 2 letras.
    def clean_texto(self):
        texto = normalizar(self.cleaned_data['texto'])[:60]
        if len(texto) < 2:
            raise forms.ValidationError('La regla necesita un texto de al menos 2 letras.')
        return texto

    # Categoría en minúsculas y sin espacios en los bordes.
    def clean_categoria(self):
        return self.cleaned_data['categoria'].strip().lower()[:40]


# Corrección de un movimiento: ámbito, categoría, aplicar a todos y si es traspaso propio.
class MovimientoForm(forms.Form):
    scope = forms.ChoiceField(choices=AMBITOS, required=False)
    categoria = forms.CharField(max_length=40, required=False)
    a_todos = forms.BooleanField(required=False)
    interno = forms.BooleanField(required=False)


# Archivo de boleta adjunto a un movimiento.
class BoletaForm(forms.Form):
    archivo = forms.FileField()

    # Máximo 2 MB.
    def clean_archivo(self):
        f = self.cleaned_data['archivo']
        if f.size > MAX_BOLETA:
            raise forms.ValidationError('La boleta debe pesar menos de 2 MB.')
        return f
