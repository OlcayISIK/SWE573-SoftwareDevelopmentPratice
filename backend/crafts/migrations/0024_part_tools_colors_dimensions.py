from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("crafts", "0023_practice_status"),
    ]

    operations = [
        migrations.AddField(
            model_name="craftpart",
            name="tools",
            field=models.ManyToManyField(blank=True, related_name="craft_parts", to="crafts.tool"),
        ),
        migrations.AddField(
            model_name="craftpart",
            name="colors",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="craftpart",
            name="dimensions",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
