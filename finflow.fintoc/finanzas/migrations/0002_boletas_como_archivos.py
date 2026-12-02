"""Las boletas pasan de estar guardadas dentro de la base de datos (bytes) a ser archivos en MEDIA_ROOT.
Las que ya existían se copian a archivos antes de borrar la columna."""

from django.core.files.base import ContentFile
from django.db import migrations, models

import finanzas.models


def a_archivos(apps, schema_editor):
    Boleta = apps.get_model('finanzas', 'Boleta')
    for b in Boleta.objects.all():
        b.archivo.save('boleta', ContentFile(bytes(b.datos)), save=True)


class Migration(migrations.Migration):

    dependencies = [
        ('finanzas', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='boleta',
            name='archivo',
            field=models.FileField(null=True, upload_to=finanzas.models.ruta_boleta),
        ),
        migrations.RunPython(a_archivos, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name='boleta',
            name='datos',
        ),
        migrations.AlterField(
            model_name='boleta',
            name='archivo',
            field=models.FileField(upload_to=finanzas.models.ruta_boleta),
        ),
    ]
