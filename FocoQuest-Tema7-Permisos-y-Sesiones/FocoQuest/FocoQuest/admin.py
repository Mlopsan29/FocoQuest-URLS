from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario, Estudiante, Trabajador, Administrador, Mascota, Temario, SesionEstudio, RegistroAnimo, MetodoEstudio, Tarjeta, Esquema, Resumen, Especialidad, Psicologo, Logro, ObtencionLogro

# Register your models here.

admin.site.register(Estudiante)
admin.site.register(Trabajador)
admin.site.register(Administrador)
admin.site.register(Mascota)
admin.site.register(Temario)
admin.site.register(SesionEstudio)
admin.site.register(RegistroAnimo)
admin.site.register(MetodoEstudio)
admin.site.register(Tarjeta)
admin.site.register(Esquema)
admin.site.register(Resumen)
admin.site.register(Especialidad)
admin.site.register(Psicologo)
admin.site.register(Logro)
admin.site.register(ObtencionLogro)


# El Usuario se registra con UserAdmin (formulario de usuarios de Django) añadiendo el campo rol.
@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('Rol en FocoQuest', {'fields': ('rol',)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (('Rol en FocoQuest', {'fields': ('rol',)}),)
    list_display = ('username', 'email', 'rol', 'is_staff')
    list_filter = UserAdmin.list_filter + ('rol',)
