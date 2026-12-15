"""Variables de sesión del usuario (Tema 7).

Django lanza la señal `user_logged_in` cada vez que alguien inicia sesión (formulario de login, registro con login
automático o panel de administración) y `user_logged_out` al cerrarla. Aquí guardamos en `request.session` las
variables que aparecen SIEMPRE en la cabecera (estructura/menu.html con `request.session.<nombre>`) y las borramos
al hacer logout.
"""
from datetime import datetime

from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver

# Nombres de las variables que se guardan en la sesión (se usan también en los tests y en el README).
VARIABLES_SESION = ['usuario_nombre', 'usuario_rol', 'usuario_grupo', 'usuario_resumen', 'fecha_login']


def _resumen_perfil(usuario):
    """Texto corto que depende del tipo de usuario (distinto valor según el perfil)."""
    if hasattr(usuario, 'estudiante'):
        estudiante = usuario.estudiante
        return f'Nivel {estudiante.nivel} · {estudiante.xp} XP · objetivo: {estudiante.objetivo}'
    if hasattr(usuario, 'trabajador'):
        return f'Objetivo: {usuario.trabajador.objetivo}'
    return 'Acceso total al sistema' if usuario.is_superuser else 'Sin perfil asociado'


@receiver(user_logged_in)
def guardar_variables_sesion(sender, request, user, **kwargs):
    grupos = ', '.join(user.groups.values_list('name', flat=True))
    request.session['usuario_nombre'] = user.get_full_name() or user.username
    request.session['usuario_rol'] = user.get_rol_display()
    request.session['usuario_grupo'] = grupos or 'Sin grupo'
    request.session['usuario_resumen'] = _resumen_perfil(user)
    request.session['fecha_login'] = datetime.now().strftime('%d/%m/%Y %H:%M')


@receiver(user_logged_out)
def borrar_variables_sesion(sender, request, user, **kwargs):
    # logout() ya vacía la sesión entera, pero borramos explícitamente cada variable (como en el tema: del request.session[...]).
    for nombre in VARIABLES_SESION:
        request.session.pop(nombre, None)
