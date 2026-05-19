from django.db import migrations


def remove_h5_login_mode(apps, schema_editor):
    SystemConfig = apps.get_model("system_config", "SystemConfig")
    SystemConfig.objects.filter(key="h5_login_mode").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("system_config", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(remove_h5_login_mode, migrations.RunPython.noop),
    ]
