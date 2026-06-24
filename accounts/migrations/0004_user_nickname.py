from django.db import migrations, models


def copy_username_to_nickname(apps, schema_editor):
    User = apps.get_model('accounts', 'User')
    for user in User.objects.filter(nickname=''):
        user.nickname = user.first_name or user.username
        user.save(update_fields=['nickname'])


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0003_friend_delete_connection'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='nickname',
            field=models.CharField(blank=True, max_length=50),
        ),
        migrations.RunPython(copy_username_to_nickname, migrations.RunPython.noop),
    ]
