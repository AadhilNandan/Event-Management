from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import UserProfile

User = get_user_model()

@receiver(post_save, sender=UserProfile)
def sync_user_staff_status(sender, instance, **kwargs):
    """
    Automatically synchronize User.is_staff based on UserProfile.role:
    - 'admin' or 'organizer' -> is_staff = True
    - 'volunteer' or 'participant' -> is_staff = False
    Never modifies User.is_superuser.
    Uses .update() to prevent recursion loops.
    """
    target_is_staff = instance.role in ['admin', 'organizer']
    # Check current DB value to avoid redundant updates
    current_user = User.objects.filter(pk=instance.user_id).first()
    if current_user and current_user.is_staff != target_is_staff:
        User.objects.filter(pk=instance.user_id).update(is_staff=target_is_staff)

@receiver(post_save, sender=User)
def create_profile_on_user_created(sender, instance, created, **kwargs):
    """
    Ensure every User has an associated UserProfile created automatically.
    Assigns 'admin' if superuser, 'organizer' if staff, otherwise 'participant'.
    """
    if created:
        if instance.is_superuser:
            default_role = 'admin'
        elif instance.is_staff:
            default_role = 'organizer'
        else:
            default_role = 'participant'
        UserProfile.objects.get_or_create(user=instance, defaults={'role': default_role})
