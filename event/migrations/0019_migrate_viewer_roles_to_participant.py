from django.db import migrations

def convert_viewer_to_participant(apps, schema_editor):
    UserProfile = apps.get_model('event', 'UserProfile')
    User = apps.get_model('auth', 'User')

    # Convert viewer to participant
    UserProfile.objects.filter(role='viewer').update(role='participant')

    # Initial sync for existing profiles
    for profile in UserProfile.objects.all():
        if profile.role in ['admin', 'organizer']:
            User.objects.filter(pk=profile.user_id).update(is_staff=True)
        elif profile.role in ['volunteer', 'participant']:
            User.objects.filter(pk=profile.user_id).update(is_staff=False)

def reverse_convert(apps, schema_editor):
    UserProfile = apps.get_model('event', 'UserProfile')
    UserProfile.objects.filter(role='participant').update(role='viewer')

class Migration(migrations.Migration):

    dependencies = [
        ('event', '0018_update_roles_and_add_changelog'),
    ]

    operations = [
        migrations.RunPython(convert_viewer_to_participant, reverse_convert),
    ]

