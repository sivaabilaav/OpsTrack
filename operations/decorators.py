from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect
from django.core.exceptions import PermissionDenied

# Check user roles before allowing access
def roles_required(*roles):

    def decorator(view):

        @wraps(view)
        def wrapped(request, *args, **kwargs):

            # Redirect users who are not logged in
            if not request.user.is_authenticated:
                return redirect("login")

            # Get the user's role
            profile = getattr(request.user, "profile", None)

            role = (
                profile.role
                if profile
                else (
                    "ADMIN"
                    if request.user.is_superuser
                    else "EMPLOYEE"
                )
            )

            # Allow access to authorized users
            if request.user.is_superuser or role in roles:
                return view(request, *args, **kwargs)

            # Deny access to unauthorized users
            raise PermissionDenied(
                "You do not have permission to perform this action."
            )

        return wrapped

    return decorator
