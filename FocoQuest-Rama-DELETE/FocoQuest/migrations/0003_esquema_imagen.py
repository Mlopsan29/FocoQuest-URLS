from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('FocoQuest', '0002_alter_tarjeta_proximo_repaso'),
    ]

    operations = [
        migrations.AddField(
            model_name='esquema',
            name='imagen',
            field=models.ImageField(blank=True, null=True, upload_to='esquemas/'),
        ),
    ]
