import re

from django.contrib.auth.models import Group
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import Usuario, Estudiante, Trabajador, Mascota, Temario, SesionEstudio, Psicologo
from .signals import VARIABLES_SESION


class BaseTest(TestCase):
    """Carga el fixture, que incluye los usuarios, los GRUPOS y los PERMISOS (sin ellos no funcionaría nada)."""
    fixtures = ['datos_iniciales']

    def entrar(self, username):
        # force_login no pasa por el formulario, pero SÍ lanza user_logged_in (variables de sesión).
        self.client.force_login(Usuario.objects.get(username=username))


class FixtureTest(BaseTest):
    def test_grupos_y_permisos_cargados(self):
        estudiantes = Group.objects.get(name='Estudiantes')
        trabajadores = Group.objects.get(name='Trabajadores')
        self.assertTrue(estudiantes.permissions.filter(codename='add_temario').exists())
        self.assertFalse(trabajadores.permissions.filter(codename='add_temario').exists())
        self.assertTrue(trabajadores.permissions.filter(codename='view_psicologo').exists())

    def test_dos_tipos_de_usuario_mas_admin(self):
        self.assertEqual(set(Usuario.objects.values_list('rol', flat=True)), {1, 2, 3})
        self.assertTrue(Usuario.objects.get(username='estudiante1').has_perm('FocoQuest.add_temario'))
        self.assertFalse(Usuario.objects.get(username='trabajador1').has_perm('FocoQuest.add_temario'))


class AccesoTest(BaseTest):
    URLS_PROTEGIDAS = ['temario_lista', 'sesion_lista', 'animo_lista', 'metodo_lista', 'tarjeta_lista',
                       'esquema_lista', 'temario_crear', 'temario_buscar', 'ranking_estudiantes',
                       'psicologos_estadisticas', 'trabajadores_favoritos', 'mis_favoritos']

    def test_anonimo_va_al_login(self):
        for nombre in self.URLS_PROTEGIDAS:
            respuesta = self.client.get(reverse(nombre))
            self.assertEqual(respuesta.status_code, 302, nombre)
            self.assertTrue(respuesta.url.startswith(reverse('login')), nombre)

    def test_indice_y_login_son_publicos(self):
        self.assertEqual(self.client.get(reverse('index')).status_code, 200)
        self.assertEqual(self.client.get(reverse('login')).status_code, 200)
        self.assertEqual(self.client.get(reverse('registrar_usuario')).status_code, 200)

    def test_estudiante_accede_a_sus_vistas_y_no_a_las_de_trabajador(self):
        self.entrar('estudiante1')
        for nombre in ['temario_lista', 'sesion_lista', 'ranking_estudiantes', 'psicologos_estadisticas', 'mis_favoritos']:
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)
        self.assertEqual(self.client.get(reverse('trabajadores_favoritos')).status_code, 403)

    def test_trabajador_solo_ve_psicologos_y_sus_favoritos(self):
        self.entrar('trabajador1')
        for nombre in ['psicologos_estadisticas', 'trabajadores_favoritos', 'mis_favoritos']:
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)
        for nombre in ['temario_lista', 'temario_crear', 'ranking_estudiantes', 'estudiantes_sin_logros']:
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 403, nombre)

    def test_trabajador_solo_se_ve_a_si_mismo_en_trabajadores_favoritos(self):
        self.entrar('trabajador1')
        respuesta = self.client.get(reverse('trabajadores_favoritos'))
        self.assertEqual(len(respuesta.context['trabajadores']), 1)

    def test_administrador_accede_a_todo(self):
        self.entrar('admin')
        for nombre in ['temario_lista', 'ranking_estudiantes', 'trabajadores_favoritos', 'psicologos_estadisticas']:
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)
        self.assertEqual(len(self.client.get(reverse('temario_lista')).context['objetos']), Temario.objects.count())

    def test_estudiante_no_ve_temarios_de_otro(self):
        yo = Usuario.objects.get(username='estudiante1').estudiante
        otro = Estudiante.objects.exclude(pk=yo.pk).first()
        self.entrar('estudiante1')
        self.assertEqual(self.client.get(reverse('temarios_estudiante', args=[yo.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('temarios_estudiante', args=[otro.pk])).status_code, 403)

    def test_menu_depende_de_los_permisos(self):
        self.entrar('trabajador1')
        html = self.client.get(reverse('index')).content.decode()
        self.assertNotIn(reverse('temario_lista'), html)
        self.assertIn(reverse('psicologos_estadisticas'), html)
        self.entrar('estudiante1')
        html = self.client.get(reverse('index')).content.decode()
        self.assertIn(reverse('temario_lista'), html)
        self.assertNotIn(reverse('trabajadores_favoritos'), html)


class SesionTest(BaseTest):
    def test_variables_de_sesion_en_cabecera_y_se_borran_al_salir(self):
        # Login real (formulario) con la contraseña del fixture.
        self.assertTrue(self.client.login(username='estudiante1', password='FocoQuest2026!'))
        respuesta = self.client.post(reverse('login'), {'username': 'estudiante2', 'password': 'FocoQuest2026!'})
        self.assertRedirects(respuesta, reverse('index'))
        sesion = self.client.session
        for nombre in VARIABLES_SESION:
            self.assertIn(nombre, sesion)
        self.assertGreaterEqual(len(VARIABLES_SESION), 4)
        pagina = self.client.get(reverse('index')).content.decode()
        self.assertIn(sesion['usuario_nombre'], pagina)
        self.assertIn(sesion['fecha_login'], pagina)
        self.assertIn('Estudiantes', pagina)

        self.client.post(reverse('logout'))
        for nombre in VARIABLES_SESION:
            self.assertNotIn(nombre, self.client.session)
        self.assertIn('No has iniciado sesión', self.client.get(reverse('index')).content.decode())

    def test_login_con_contrasena_incorrecta(self):
        respuesta = self.client.post(reverse('login'), {'username': 'estudiante1', 'password': 'mal'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn('usuario_nombre', self.client.session)

    def test_valores_de_sesion_distintos_segun_tipo(self):
        self.entrar('trabajador1')
        self.assertEqual(self.client.session['usuario_rol'], 'trabajador')
        self.assertIn('Objetivo', self.client.session['usuario_resumen'])
        self.entrar('estudiante1')
        self.assertEqual(self.client.session['usuario_rol'], 'estudiante')
        self.assertIn('XP', self.client.session['usuario_resumen'])


class RegistroTest(BaseTest):
    DATOS = {'username': 'nuevo', 'first_name': 'Nuria', 'last_name': 'Prueba Gómez', 'email': 'nuevo@example.com',
             'fecha_nacimiento': '2000-05-10', 'password1': 'ClaveSegura#2026x', 'password2': 'ClaveSegura#2026x'}

    def test_registro_de_estudiante(self):
        datos = dict(self.DATOS, rol=2, objetivo_estudiante='Opositor')
        respuesta = self.client.post(reverse('registrar_usuario'), datos)
        self.assertRedirects(respuesta, reverse('index'))
        usuario = Usuario.objects.get(username='nuevo')
        self.assertEqual(usuario.rol, Usuario.ESTUDIANTE)
        self.assertEqual(usuario.estudiante.objetivo, 'Opositor')
        self.assertEqual((usuario.estudiante.nivel, usuario.estudiante.xp), (1, 0))
        self.assertTrue(Mascota.objects.filter(estudiante=usuario.estudiante).exists())
        self.assertTrue(usuario.groups.filter(name='Estudiantes').exists())
        self.assertTrue(usuario.has_perm('FocoQuest.add_temario'))
        # Login automático tras registrarse (variables de sesión incluidas).
        self.assertEqual(self.client.session['usuario_rol'], 'estudiante')

    def test_registro_de_trabajador(self):
        datos = dict(self.DATOS, rol=3, objetivo_trabajador='Certificación')
        self.client.post(reverse('registrar_usuario'), datos)
        usuario = Usuario.objects.get(username='nuevo')
        self.assertEqual(usuario.rol, Usuario.TRABAJADOR)
        self.assertEqual(usuario.trabajador.objetivo, 'Certificación')
        self.assertFalse(hasattr(usuario, 'estudiante'))
        self.assertTrue(usuario.groups.filter(name='Trabajadores').exists())
        self.assertFalse(usuario.has_perm('FocoQuest.add_temario'))

    def test_no_se_puede_registrar_un_administrador(self):
        datos = dict(self.DATOS, rol=1)
        respuesta = self.client.post(reverse('registrar_usuario'), datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Usuario.objects.filter(username='nuevo').exists())

    def test_validaciones(self):
        # El objetivo depende del tipo de usuario.
        r = self.client.post(reverse('registrar_usuario'), dict(self.DATOS, rol=2, objetivo_trabajador='Productividad'))
        self.assertIn('objetivo_estudiante', r.context['formulario'].errors)
        # Edad mínima distinta según el rol (17 años: estudiante sí, trabajador no).
        import datetime
        nacimiento = datetime.date.today().replace(year=datetime.date.today().year - 17).isoformat()
        r = self.client.post(reverse('registrar_usuario'),
                             dict(self.DATOS, rol=3, objetivo_trabajador='Productividad', fecha_nacimiento=nacimiento))
        self.assertIn('fecha_nacimiento', r.context['formulario'].errors)
        r = self.client.post(reverse('registrar_usuario'),
                             dict(self.DATOS, rol=2, objetivo_estudiante='Opositor', fecha_nacimiento=nacimiento))
        self.assertEqual(r.status_code, 302)
        self.client.logout()
        # Email repetido y contraseñas distintas.
        r = self.client.post(reverse('registrar_usuario'),
                             dict(self.DATOS, username='otro', rol=2, objetivo_estudiante='Opositor',
                                  email='estudiante1@focoquest.test'))
        self.assertIn('email', r.context['formulario'].errors)
        r = self.client.post(reverse('registrar_usuario'),
                             dict(self.DATOS, username='otro2', rol=2, objetivo_estudiante='Opositor', password2='distinta'))
        self.assertIn('password2', r.context['formulario'].errors)


class CrudPorUsuarioTest(BaseTest):
    def setUp(self):
        # El fixture reparte 10 temarios al azar: elegimos dos estudiantes distintos que tengan temarios.
        con_temarios = Estudiante.objects.filter(temarios__isnull=False).distinct().order_by('pk')
        self.yo = con_temarios[0]
        self.otro = con_temarios[1]
        self.entrar(self.yo.user.username)

    def test_crear_temario_guarda_el_usuario_de_la_sesion(self):
        r = self.client.post(reverse('temario_crear'), {'nombre': 'Derecho civil', 'descripcion': '', 'color': '#3dbe9b',
                                                          'fecha_examen': '2099-01-01', 'horas_objetivo': '10', 'activa': 'on'})
        self.assertRedirects(r, reverse('temario_lista'))
        temario = Temario.objects.get(nombre='Derecho civil')
        self.assertEqual(temario.estudiante, self.yo)
        self.assertEqual(temario.creado_por, self.yo.user)

    def test_el_estudiante_no_puede_elegir_otro_estudiante(self):
        # Aunque envíe el campo a mano, se ignora: el temario es suyo.
        self.client.post(reverse('temario_crear'), {'nombre': 'Intruso', 'descripcion': '', 'color': '#3dbe9b',
                                                      'fecha_examen': '2099-01-01', 'horas_objetivo': '10',
                                                      'estudiante': self.otro.pk})
        self.assertEqual(Temario.objects.get(nombre='Intruso').estudiante, self.yo)

    def test_select_de_temario_solo_muestra_los_propios(self):
        formulario = self.client.get(reverse('sesion_crear')).context['formulario']
        propios = set(Temario.objects.filter(estudiante=self.yo).values_list('pk', flat=True))
        self.assertEqual(set(formulario.fields['temario'].queryset.values_list('pk', flat=True)), propios)

    def test_no_se_puede_crear_sesion_en_temario_ajeno(self):
        ajeno = Temario.objects.filter(estudiante=self.otro).first()
        r = self.client.post(reverse('sesion_crear'), {'temario': ajeno.pk, 'inicio': '2026-01-01T10:00',
                                                         'minutos_estudiados': 30, 'pomodoros_completados': 1,
                                                         'xp_ganada': 5, 'notas': ''})
        self.assertEqual(r.status_code, 200)
        self.assertIn('temario', r.context['formulario'].errors)

    def test_crear_sesion_guarda_creador(self):
        propio = Temario.objects.filter(estudiante=self.yo).first()
        self.client.post(reverse('sesion_crear'), {'temario': propio.pk, 'inicio': '2026-01-01T10:00',
                                                     'minutos_estudiados': 30, 'pomodoros_completados': 1,
                                                     'xp_ganada': 5, 'notas': 'nota-unica'})
        self.assertEqual(SesionEstudio.objects.get(notas='nota-unica').creado_por, self.yo.user)

    def test_lista_y_busqueda_filtran_por_usuario(self):
        propios = Temario.objects.filter(estudiante=self.yo).count()
        self.assertEqual(len(self.client.get(reverse('temario_lista')).context['objetos']), propios)
        r = self.client.get(reverse('temario_buscar'), {'activa': ''})  # sin criterios: error de validación
        self.assertEqual(r.status_code, 200)
        # Búsqueda por estado: solo entre los propios.
        for estado in ('0', '1'):
            r = self.client.get(reverse('temario_buscar'), {'activa': estado})
            for t in r.context['objetos']:
                self.assertEqual(t.estudiante, self.yo)
        self.assertNotIn('estudiante', r.context['formulario'].fields)

    def test_no_se_puede_editar_ni_eliminar_registro_ajeno(self):
        ajeno = Temario.objects.filter(estudiante=self.otro).first()
        self.assertEqual(self.client.get(reverse('temario_editar', args=[ajeno.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('temario_eliminar', args=[ajeno.pk])).status_code, 404)
        self.assertTrue(Temario.objects.filter(pk=ajeno.pk).exists())

    def test_editar_y_eliminar_propio(self):
        propio = Temario.objects.filter(estudiante=self.yo).first()
        self.assertEqual(self.client.get(reverse('temario_editar', args=[propio.pk])).status_code, 200)
        self.client.post(reverse('temario_eliminar', args=[propio.pk]))
        self.assertFalse(Temario.objects.filter(pk=propio.pk).exists())

    def test_botones_de_la_lista_segun_permisos(self):
        html = self.client.get(reverse('temario_lista')).content.decode()
        self.assertIn(reverse('temario_crear'), html)
        self.assertIn('Editar', html)


class FavoritosTest(BaseTest):
    def test_select_excluye_los_ya_favoritos_y_varia_por_usuario(self):
        self.entrar('trabajador1')
        trabajador = Usuario.objects.get(username='trabajador1').trabajador
        favoritos = set(trabajador.psicologos_favoritos.values_list('pk', flat=True))
        total = Psicologo.objects.count()
        opciones = set(self.client.get(reverse('mis_favoritos')).context['formulario']
                       .fields['psicologo'].queryset.values_list('pk', flat=True))
        self.assertEqual(len(opciones), total - len(favoritos))
        self.assertFalse(opciones & favoritos)
        nuevo = next(iter(opciones))
        self.client.post(reverse('mis_favoritos'), {'psicologo': nuevo})
        self.assertTrue(trabajador.psicologos_favoritos.filter(pk=nuevo).exists())
        self.client.post(reverse('favorito_quitar', args=[nuevo]))
        self.assertFalse(trabajador.psicologos_favoritos.filter(pk=nuevo).exists())

    def test_quitar_requiere_post(self):
        self.entrar('trabajador1')
        self.assertEqual(self.client.get(reverse('favorito_quitar', args=[1])).status_code, 405)

    def test_administrador_no_tiene_favoritos(self):
        self.entrar('admin')
        self.assertEqual(self.client.get(reverse('mis_favoritos')).status_code, 403)


class ReinicioContrasenaTest(BaseTest):
    def test_flujo_completo_de_reinicio(self):
        r = self.client.post(reverse('password_reset'), {'email': 'estudiante1@focoquest.test'})
        self.assertRedirects(r, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        enlace = re.search(r'http://testserver(/accounts/reset/\S+)', mail.outbox[0].body).group(1)
        r = self.client.get(enlace, follow=True)           # Django redirige al formulario con el token en la sesión
        self.assertEqual(r.status_code, 200)
        r = self.client.post(r.request['PATH_INFO'], {'new_password1': 'OtraClave#2026zz', 'new_password2': 'OtraClave#2026zz'})
        self.assertRedirects(r, reverse('password_reset_complete'))
        self.assertTrue(Usuario.objects.get(username='estudiante1').check_password('OtraClave#2026zz'))
