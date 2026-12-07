from django.shortcuts import redirect, render

# Grupu (role) iha sistema. Uza-na'in ida iha grupu ida de'it.
SUPERADMIN = 'Superadmin'
ADMIN = 'Admin'
STAFF = 'Staff'
DRIVER = 'Driver'
KLIENTE = 'Kliente'
OWNER = 'Owner'          # Na'in kompania: dashboard rezumu + menu hotu hanesan Admin

# Ema interna ne'ebé haree mapa/lista hotu (Staff = haree no ajuda de'it, la bele troka dadus sensivel)
GRUPU_INTERNU = [SUPERADMIN, ADMIN, STAFF, OWNER]
# Ema ne'ebé bele kelola driver (rejistu, edit, aprova, reset password) no haree osan
GRUPU_KELOLA = [SUPERADMIN, ADMIN, OWNER]


def grupu_user(user):
    """Naran grupu uza-na'in nian (None se la iha)."""
    if user.is_authenticated and user.groups.exists():
        return user.groups.all()[0].name
    return None


def anauthenticated_user(view_func):
    def wrapper_func(request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('home')
        else:
            return view_func(request, *args, **kwargs)
    return wrapper_func


def allowed_users(allowed_roles=[]):
    def decorator(view_func):
        def wrapper_func(request, *args, **kwargs):
            group = None
            if request.user.groups.exists():
                group = request.user.groups.all()[0].name
            if group in allowed_roles:
                return view_func(request, *args, **kwargs)
            else:
                return render(request, 'Home/404.html', status=403)
        return wrapper_func
    return decorator
