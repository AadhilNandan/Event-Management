from functools import wraps
from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import login_required

def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            user = request.user
            if user.is_superuser:
                return view_func(request, *args, **kwargs)
            profile = getattr(user, 'profile', None)
            user_role = profile.role if profile else ('organizer' if user.is_staff else 'participant')
            if user_role in allowed_roles:
                return view_func(request, *args, **kwargs)
            if user.is_staff and any(r in ['admin', 'organizer'] for r in allowed_roles):
                return view_func(request, *args, **kwargs)
            roles_str = ', '.join(allowed_roles)
            raise PermissionDenied(f"Access Denied: Requires one of the following roles: {roles_str}.")
        return _wrapped_view
    return decorator

def superuser_required(view_func):
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied("Access Denied: Only platform Superusers can access this action.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def admin_required(view_func):
    return role_required('admin')(view_func)

def organizer_required(view_func):
    return role_required('admin', 'organizer')(view_func)
