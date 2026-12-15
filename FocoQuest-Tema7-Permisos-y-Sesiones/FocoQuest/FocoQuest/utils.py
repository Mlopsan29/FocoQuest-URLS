"""Utilidades de sesión y permisos (Tema 7)."""
from django.contrib.auth.decorators import login_required, permission_required


def acceso(permiso):
    """Decorador de vistas: exige estar logueado Y tener un permiso.

    * Anónimo                      -> redirige a la página de login (LOGIN_URL) con ?next=<página pedida>.
    * Logueado SIN el permiso       -> error 403 (página de error personalizada).
    * Logueado CON el permiso       -> entra en la vista.

    Equivale a apilar @login_required y @permission_required('app.permiso', raise_exception=True).
    """
    def decorador(vista):
        return login_required(permission_required(permiso, raise_exception=True)(vista))
    return decorador


def perfil_estudiante(usuario):
    """Devuelve el perfil Estudiante del usuario o None (anónimo, trabajador, administrador)."""
    return usuario.estudiante if hasattr(usuario, 'estudiante') else None


def perfil_trabajador(usuario):
    return usuario.trabajador if hasattr(usuario, 'trabajador') else None


def es_administrador(usuario):
    return usuario.is_authenticated and (usuario.is_superuser or getattr(usuario, 'rol', None) == 1)


def filtrar_por_usuario(queryset, usuario, ruta_estudiante):
    """Deja en el queryset solo lo que pertenece al usuario logueado.

    ruta_estudiante es el camino desde el modelo del queryset hasta el Estudiante dueño del registro
    (por ejemplo 'estudiante', 'temario__estudiante' o 'metodo__temario__estudiante').

    * Estudiante     -> solo sus registros.
    * Administrador  -> todos.
    * Cualquier otro -> ninguno.
    """
    estudiante = perfil_estudiante(usuario)
    if estudiante is not None:
        return queryset.filter(**{ruta_estudiante: estudiante})
    if es_administrador(usuario):
        return queryset
    return queryset.none()
