from functools import wraps

from django.core.exceptions import PermissionDenied

from .models import Perfil


def perfil_de(user):
    try:
        return user.perfil.perfil
    except Perfil.DoesNotExist:
        return Perfil.TECNICO


def pode_editar(user):
    """Administrador e Técnico alteram dados; Gestor apenas consulta e gera relatórios."""
    return user.is_authenticated and perfil_de(user) in (Perfil.ADMIN, Perfil.TECNICO)


def editor_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not pode_editar(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper
