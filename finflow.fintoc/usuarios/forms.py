# Formularios de la cuenta: registro, entrar, recuperar y crear contraseña nueva.

import re

from django import forms

from .models import Usuario

ATTRS_CORREO = {'class': 'form-control', 'autocomplete': 'email', 'placeholder': 'tu@correo.cl'}


# Formulario de registro.
class RegistroForm(forms.Form):
    nombre = forms.CharField(max_length=80, widget=forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'name', 'placeholder': 'Ej: Valentina Rojas'}))
    email = forms.CharField(label='Correo electrónico', max_length=300, widget=forms.EmailInput(attrs=ATTRS_CORREO))
    clave = forms.CharField(label='Contraseña', widget=forms.PasswordInput(attrs={'class': 'form-control', 'minlength': 8, 'autocomplete': 'new-password', 'placeholder': 'Mínimo 8 caracteres'}))

    # Exige un nombre.
    def clean_nombre(self):
        nombre = self.cleaned_data['nombre'].strip()
        if not nombre:
            raise forms.ValidationError('Escribe tu nombre.')
        return nombre

    # Valida el correo y que no exista.
    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if len(email) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
            raise forms.ValidationError('Escribe un correo válido.')
        if Usuario.objects.filter(email=email).exists():
            raise forms.ValidationError('Ya existe una cuenta con ese correo.')
        return email

    # Exige una contraseña de 8 a 200 caracteres.
    def clean_clave(self):
        clave = self.cleaned_data['clave']
        if len(clave) < 8 or len(clave) > 200:
            raise forms.ValidationError('La contraseña debe tener al menos 8 caracteres.')
        return clave


# Formulario de inicio de sesión.
class EntrarForm(forms.Form):
    email = forms.CharField(label='Correo electrónico', max_length=300, widget=forms.EmailInput(attrs=ATTRS_CORREO))
    clave = forms.CharField(label='Contraseña', strip=False, widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'current-password'}))

    # Normaliza el correo.
    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


# Formulario para recuperar la contraseña.
class OlvideForm(forms.Form):
    email = forms.CharField(label='Correo electrónico', max_length=300, widget=forms.EmailInput(attrs=ATTRS_CORREO))

    # Normaliza el correo.
    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


# Formulario de contraseña nueva.
class NuevaClaveForm(forms.Form):
    clave = forms.CharField(label='Contraseña nueva', strip=False, widget=forms.PasswordInput(attrs={'class': 'form-control', 'minlength': 8, 'autocomplete': 'new-password', 'placeholder': 'Mínimo 8 caracteres'}))
    clave2 = forms.CharField(label='Repite la contraseña', strip=False, widget=forms.PasswordInput(attrs={'class': 'form-control', 'minlength': 8, 'autocomplete': 'new-password', 'placeholder': 'Repite tu contraseña'}))

    # Exige que las dos contraseñas coincidan.
    def clean(self):
        datos = super().clean()
        clave = datos.get('clave') or ''
        if clave != datos.get('clave2'):
            raise forms.ValidationError('Las dos contraseñas no son iguales.')
        if len(clave) < 8 or len(clave) > 200:
            raise forms.ValidationError('La contraseña debe tener al menos 8 caracteres.')
        return datos
