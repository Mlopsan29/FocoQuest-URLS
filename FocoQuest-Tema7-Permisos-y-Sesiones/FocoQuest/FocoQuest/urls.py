from django.urls import path, re_path
from . import views

urlpatterns = [
# Index: desde aquí se accede a todas las URLs
path('', views.index, name='index'),

# URL 1
path('estudiante/<int:id_estudiante>/temarios/', views.temarios_estudiante, name='temarios_estudiante'),
    
# URL 2
path('psicologos/especialidad/<str:nombre_especialidad>/', views.psicologos_especialidad, name='psicologos_especialidad'),

    # URL 3
path('psicologos/<str:modalidad>/<int:precio_maximo>/', views.psicologos_modalidad_precio, name='psicologos_modalidad_precio'),

# URL 4
path('estudiantes/destacados/', views.estudiantes_destacados, name='estudiantes_destacados'),

# URL 5
path('psicologos/estadisticas/', views.psicologos_estadisticas, name='psicologos_estadisticas'),

# URL 6 
path('estudiantes/ranking/', views.ranking_estudiantes, name='ranking_estudiantes'),

# URL 7 
re_path(r'^estudiantes/examen/(?P<anio>[0-9]{4})/$', views.estudiantes_examen_anio, name='estudiantes_examen_anio'),

#URL8
path('estudiantes/sin-logros/', views.estudiantes_sin_logros, name='estudiantes_sin_logros'),

#URL9
path('logro/<int:id_logro>/estudiantes/', views.estudiantes_logro, name='estudiantes_logro'),

#URL10
path('trabajadores/favoritos/', views.trabajadores_favoritos, name='trabajadores_favoritos'),
   # --- URLs de prueba para provocar a mano los errores personalizados ---
path('probar-error/400/', views.probar_error_400, name='probar_error_400'),
path('probar-error/403/', views.probar_error_403, name='probar_error_403'),
path('probar-error/500/', views.probar_error_500, name='probar_error_500'),


    # Operaciones CRUD añadidas en la rama correspondiente
    path('crud/temarios/crear/', views.temario_crear, name='temario_crear'),
    path('crud/sesiones/crear/', views.sesion_crear, name='sesion_crear'),
    path('crud/animos/crear/', views.animo_crear, name='animo_crear'),
    path('crud/metodos/crear/', views.metodo_crear, name='metodo_crear'),
    path('crud/tarjetas/crear/', views.tarjeta_crear, name='tarjeta_crear'),
    path('crud/esquemas/crear/', views.esquema_crear, name='esquema_crear'),


    # Operaciones CRUD añadidas en la rama correspondiente
    path('crud/temarios/', views.temario_lista, name='temario_lista'),
    path('crud/temarios/buscar/', views.temario_buscar, name='temario_buscar'),
    path('crud/sesiones/', views.sesion_lista, name='sesion_lista'),
    path('crud/sesiones/buscar/', views.sesion_buscar, name='sesion_buscar'),
    path('crud/animos/', views.animo_lista, name='animo_lista'),
    path('crud/animos/buscar/', views.animo_buscar, name='animo_buscar'),
    path('crud/metodos/', views.metodo_lista, name='metodo_lista'),
    path('crud/metodos/buscar/', views.metodo_buscar, name='metodo_buscar'),
    path('crud/tarjetas/', views.tarjeta_lista, name='tarjeta_lista'),
    path('crud/tarjetas/buscar/', views.tarjeta_buscar, name='tarjeta_buscar'),
    path('crud/esquemas/', views.esquema_lista, name='esquema_lista'),
    path('crud/esquemas/buscar/', views.esquema_buscar, name='esquema_buscar'),


    # Operaciones CRUD añadidas en la rama correspondiente
    path('crud/temarios/<int:pk>/editar/', views.temario_editar, name='temario_editar'),
    path('crud/sesiones/<int:pk>/editar/', views.sesion_editar, name='sesion_editar'),
    path('crud/animos/<int:pk>/editar/', views.animo_editar, name='animo_editar'),
    path('crud/metodos/<int:pk>/editar/', views.metodo_editar, name='metodo_editar'),
    path('crud/tarjetas/<int:pk>/editar/', views.tarjeta_editar, name='tarjeta_editar'),
    path('crud/esquemas/<int:pk>/editar/', views.esquema_editar, name='esquema_editar'),


    # Operaciones CRUD añadidas en la rama correspondiente
    path('crud/temarios/<int:pk>/eliminar/', views.temario_eliminar, name='temario_eliminar'),
    path('crud/sesiones/<int:pk>/eliminar/', views.sesion_eliminar, name='sesion_eliminar'),
    path('crud/animos/<int:pk>/eliminar/', views.animo_eliminar, name='animo_eliminar'),
    path('crud/metodos/<int:pk>/eliminar/', views.metodo_eliminar, name='metodo_eliminar'),
    path('crud/tarjetas/<int:pk>/eliminar/', views.tarjeta_eliminar, name='tarjeta_eliminar'),
    path('crud/esquemas/<int:pk>/eliminar/', views.esquema_eliminar, name='esquema_eliminar'),


    # --- Registro de usuarios (el login/logout/reinicio de contraseña están en mysite/urls.py: accounts/) ---
    path('registrar/', views.registrar_usuario, name='registrar_usuario'),

    # --- Psicólogos favoritos del usuario logueado ---
    path('favoritos/', views.mis_favoritos, name='mis_favoritos'),
    path('favoritos/<int:id_psicologo>/quitar/', views.favorito_quitar, name='favorito_quitar'),
]
