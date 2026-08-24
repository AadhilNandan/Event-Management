from django.db.models import Q
from django.core.cache import cache
from .models import Message, UserProfile, Announcement, Member

def announcements_processor(request):
    if request.user.is_authenticated:
        cache_key = f'announcements_ctx_{request.user.pk}'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        profile = getattr(request.user, 'profile', None)
        role = profile.role if profile else 'participant'

        user_registered_event_ids = Member.objects.filter(
            user=request.user, is_active=True
        ).values_list('event_id', flat=True)
        user_organized_event_ids = request.user.organized_events.filter(
            is_active=True
        ).values_list('id', flat=True)
        user_event_ids = list(set(list(user_registered_event_ids) + list(user_organized_event_ids)))

        audience_filter = Q(audience='all') | Q(audience=role)
        if role in ['admin', 'organizer']:
            audience_filter |= Q(audience='organizer')
        if role == 'volunteer':
            audience_filter |= Q(audience='volunteer')
        if role == 'participant':
            audience_filter |= Q(audience='participant')

        announcements = list(
            Announcement.objects.filter(is_active=True).filter(
                Q(event__isnull=True) | Q(event_id__in=user_event_ids)
            ).filter(audience_filter).order_by('-created_at')[:5]
        )

        result = {
            'global_announcements': announcements,
            'global_announcements_count': len(announcements),
        }
        cache.set(cache_key, result, 60)  # cache for 60 seconds
        return result
    return {
        'global_announcements': [],
        'global_announcements_count': 0,
    }


def unread_messages_processor(request):
    if request.user.is_authenticated:
        cache_key = f'unread_msgs_ctx_{request.user.pk}'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        total_unread = Message.objects.filter(recipient=request.user, is_read=False).count()
        # Use already-loaded profile from related manager to avoid extra DB hit
        user_profile = getattr(request.user, 'profile', None)
        if user_profile is None:
            user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

        result = {
            'total_unread_messages': total_unread,
            'global_user_profile': user_profile,
        }
        cache.set(cache_key, result, 60)  # cache for 60 seconds
        return result
    return {
        'total_unread_messages': 0,
        'global_user_profile': None,
    }

def user_preferences(request):
    if request.user.is_authenticated:
        cache_key = f'user_prefs_ctx_{request.user.pk}'
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        profile = getattr(request.user, 'profile', None)
        if not profile:
            profile, _ = UserProfile.objects.get_or_create(user=request.user)

        result = {
            'user_theme': profile.theme_preference,
            'user_accent': profile.accent_color,
            'user_font': profile.font,
            'user_border_radius': profile.border_radius,
            'user_compact': profile.compact_mode,
            'user_animations': profile.animations_enabled,
            'user_reduced_motion': profile.reduced_motion,
            'user_role': profile.role,
        }
        cache.set(cache_key, result, 300)  # cache for 5 minutes
        return result
    return {
        'user_theme': 'light',
        'user_accent': 'indigo',
        'user_font': 'plus-jakarta',
        'user_border_radius': 'rounded',
        'user_compact': False,
        'user_animations': True,
        'user_reduced_motion': False,
        'user_role': 'participant',
    }
