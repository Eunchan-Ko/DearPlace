from django.db import migrations, models


def normalize_nicknames(apps, schema_editor):
    User = apps.get_model('accounts', 'User')
    seen = set()
    for user in User.objects.order_by('id'):
        nickname = (user.nickname or '').strip()
        if not nickname:
            user.nickname = None
            user.save(update_fields=['nickname'])
            continue

        key = nickname.lower()
        if key in seen:
            nickname = f'{nickname}_{user.id}'
            key = nickname.lower()
        seen.add(key)

        if user.nickname != nickname:
            user.nickname = nickname
            user.save(update_fields=['nickname'])


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0004_user_nickname'),
    ]

    operations = [
        migrations.RunPython(normalize_nicknames, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='user',
            name='nickname',
            field=models.CharField(blank=True, max_length=50, null=True, unique=True),
        ),
    ]
