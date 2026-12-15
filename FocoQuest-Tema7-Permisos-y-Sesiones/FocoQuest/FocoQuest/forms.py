from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group
from django.db import transaction
from django.forms import ModelForm
from django.utils import timezone
from datetime import date
from .models import (
    Usuario, Estudiante, Trabajador, Mascota, Psicologo,
    Temario, SesionEstudio, RegistroAnimo, MetodoEstudio, Tarjeta, Esquema,
)
from .utils import filtrar_por_usuario, perfil_estudiante, perfil_trabajador


# ---------------------------------------------------------------------------------------------------------------
# Formularios que reciben el request (Tema 7, "Sesión Usuario")
#
# Django no permite acceder al usuario logueado dentro de un formulario, así que sobrescribimos __init__ para que
# acepte el parámetro `request` (formulario = XForm(request.POST, request=request)). Con él:
#   1. Los select (ManyToOne) solo muestran los datos del usuario logueado  -> atributo `restricciones`.
#   2. Al guardar, el registro se asocia al usuario de la sesión            -> CreadoPorMixin.save().
# ---------------------------------------------------------------------------------------------------------------

class UsuarioRequestMixin:
    # {campo_select: ruta desde su modelo hasta el Estudiante dueño}. Ver utils.filtrar_por_usuario.
    restricciones = {}

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
        if self.request is not None:
            for campo, ruta in self.restricciones.items():
                if campo in self.fields:
                    queryset = self.fields[campo].queryset
                    self.fields[campo].queryset = filtrar_por_usuario(queryset, self.request.user, ruta)

    @property
    def estudiante(self):
        return perfil_estudiante(self.request.user) if self.request is not None else None


class CreadoPorMixin(UsuarioRequestMixin):
    """Para los ModelForm de crear/editar: guarda el usuario de la sesión como creador del registro."""

    def save(self, commit=True):
        objeto = super().save(commit=False)
        # Solo al crear (en la edición se conserva el creador original).
        if objeto.creado_por_id is None and self.request is not None and self.request.user.is_authenticated:
            objeto.creado_por = self.request.user
        if commit:
            objeto.save()
            self._save_m2m()
        return objeto



# Los formularios de cada CRUD se añaden en su rama correspondiente.

class TemarioModelForm(CreadoPorMixin, ModelForm):
    class Meta:
        model = Temario
        fields = ['nombre', 'descripcion', 'color', 'fecha_examen', 'horas_objetivo', 'activa', 'estudiante']
        labels = {
            'nombre': 'Nombre del temario', 'descripcion': 'Descripción', 'color': 'Color',
            'fecha_examen': 'Fecha del examen', 'horas_objetivo': 'Horas objetivo',
            'activa': 'Temario activo', 'estudiante': 'Estudiante',
        }
        widgets = {
            'nombre': forms.TextInput(attrs={'placeholder': 'Ej. Instalaciones eléctricas'}),
            'descripcion': forms.Textarea(attrs={'rows': 3}),
            'color': forms.TextInput(attrs={'type': 'color'}),
            'fecha_examen': forms.DateInput(attrs={'type': 'date'}),
            'horas_objetivo': forms.NumberInput(attrs={'min': '0', 'max': '300', 'step': '0.5'}),
            'activa': forms.CheckboxInput(),
            'estudiante': forms.Select(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Un estudiante solo crea temarios PARA SÍ MISMO: el campo no se muestra y se rellena desde la sesión.
        # El administrador (sin perfil de estudiante) sí elige el estudiante en el select.
        if self.estudiante is not None:
            del self.fields['estudiante']

    def save(self, commit=True):
        if self.estudiante is not None and self.instance.estudiante_id is None:
            self.instance.estudiante = self.estudiante
        return super().save(commit=commit)

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre', '').strip()
        if len(nombre) < 3:
            raise forms.ValidationError('El nombre debe tener al menos 3 caracteres.')
        return nombre

    def clean_horas_objetivo(self):
        horas = self.cleaned_data.get('horas_objetivo')
        if horas is not None and (horas < 0 or horas > 300):
            raise forms.ValidationError('Las horas objetivo deben estar entre 0 y 300.')
        return horas

    def clean(self):
        cleaned_data = super().clean()
        fecha = cleaned_data.get('fecha_examen')
        if fecha and fecha < date.today():
            self.add_error('fecha_examen', 'La fecha del examen no puede estar en el pasado.')
        return cleaned_data


class SesionEstudioModelForm(CreadoPorMixin, ModelForm):
    restricciones = {'temario': 'estudiante'}

    class Meta:
        model = SesionEstudio
        fields = ['temario', 'inicio', 'fin', 'minutos_estudiados', 'pomodoros_completados', 'xp_ganada', 'notas']
        labels = {
            'temario': 'Temario', 'inicio': 'Inicio', 'fin': 'Fin',
            'minutos_estudiados': 'Minutos estudiados', 'pomodoros_completados': 'Pomodoros completados',
            'xp_ganada': 'XP ganada', 'notas': 'Notas de la sesión',
        }
        widgets = {
            'temario': forms.Select(),
            'inicio': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}),
            'fin': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}),
            'minutos_estudiados': forms.NumberInput(attrs={'min': '1', 'max': '1440'}),
            'pomodoros_completados': forms.NumberInput(attrs={'min': '0', 'max': '48'}),
            'xp_ganada': forms.NumberInput(attrs={'min': '0', 'max': '10000'}),
            'notas': forms.Textarea(attrs={'rows': 3, 'placeholder': '¿Qué has estudiado hoy?'}),
        }

    def clean_minutos_estudiados(self):
        minutos = self.cleaned_data.get('minutos_estudiados')
        if minutos is not None and not 1 <= minutos <= 1440:
            raise forms.ValidationError('La duración debe estar entre 1 y 1440 minutos.')
        return minutos

    def clean_pomodoros_completados(self):
        pomodoros = self.cleaned_data.get('pomodoros_completados')
        if pomodoros is not None and not 0 <= pomodoros <= 48:
            raise forms.ValidationError('Los pomodoros deben estar entre 0 y 48.')
        return pomodoros

    def clean(self):
        cleaned_data = super().clean()
        inicio = cleaned_data.get('inicio')
        fin = cleaned_data.get('fin')
        if inicio and fin and fin < inicio:
            self.add_error('fin', 'La fecha y hora de fin no puede ser anterior al inicio.')
        return cleaned_data


class RegistroAnimoModelForm(CreadoPorMixin, ModelForm):
    restricciones = {'sesion': 'temario__estudiante'}

    class Meta:
        model = RegistroAnimo
        fields = ['sesion', 'estado', 'nivel_estres', 'horas_sueno', 'comentario']
        labels = {
            'sesion': 'Sesión de estudio', 'estado': '¿Cómo te has sentido?',
            'nivel_estres': 'Nivel de estrés (1 a 10)', 'horas_sueno': 'Horas de sueño',
            'comentario': 'Comentario',
        }
        widgets = {
            'sesion': forms.Select(),
            'estado': forms.RadioSelect(),
            'nivel_estres': forms.NumberInput(attrs={'min': '1', 'max': '10'}),
            'horas_sueno': forms.NumberInput(attrs={'min': '0', 'max': '24', 'step': '0.5'}),
            'comentario': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_nivel_estres(self):
        nivel = self.cleaned_data.get('nivel_estres')
        if nivel is not None and not 1 <= nivel <= 10:
            raise forms.ValidationError('El nivel de estrés debe estar entre 1 y 10.')
        return nivel

    def clean_horas_sueno(self):
        horas = self.cleaned_data.get('horas_sueno')
        if horas is not None and not 0 <= horas <= 24:
            raise forms.ValidationError('Las horas de sueño deben estar entre 0 y 24.')
        return horas

    def clean_sesion(self):
        sesion = self.cleaned_data.get('sesion')
        if sesion and RegistroAnimo.objects.filter(sesion=sesion).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Esta sesión ya tiene un registro de ánimo.')
        return sesion


class MetodoEstudioModelForm(CreadoPorMixin, ModelForm):
    restricciones = {'temario': 'estudiante'}

    class Meta:
        model = MetodoEstudio
        fields = ['temario', 'tipo', 'titulo']
        labels = {'temario': 'Temario', 'tipo': 'Tipo de método', 'titulo': 'Título'}
        widgets = {
            'temario': forms.Select(),
            'tipo': forms.Select(),
            'titulo': forms.TextInput(attrs={'placeholder': 'Ej. Repaso de conceptos básicos'}),
        }

    def clean_titulo(self):
        titulo = self.cleaned_data.get('titulo', '').strip()
        if len(titulo) < 3:
            raise forms.ValidationError('El título debe tener al menos 3 caracteres.')
        return titulo

    def clean(self):
        cleaned_data = super().clean()
        temario = cleaned_data.get('temario')
        tipo = cleaned_data.get('tipo')
        titulo = cleaned_data.get('titulo')
        if temario and tipo and titulo:
            repetido = MetodoEstudio.objects.filter(
                temario=temario, tipo=tipo, titulo__iexact=titulo
            ).exclude(pk=self.instance.pk).exists()
            if repetido:
                self.add_error('titulo', 'Ya existe un método con ese título, tipo y temario.')
        return cleaned_data


class TarjetaModelForm(CreadoPorMixin, ModelForm):
    restricciones = {'metodo': 'temario__estudiante'}

    class Meta:
        model = Tarjeta
        fields = ['metodo', 'anverso', 'reverso', 'caja', 'facilidad', 'intervalo_dias', 'proximo_repaso']
        labels = {
            'metodo': 'Método de estudio', 'anverso': 'Anverso (pregunta)', 'reverso': 'Reverso (respuesta)',
            'caja': 'Caja de repaso (1 a 5)', 'facilidad': 'Facilidad',
            'intervalo_dias': 'Intervalo en días', 'proximo_repaso': 'Próximo repaso',
        }
        widgets = {
            'metodo': forms.Select(),
            'anverso': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Escribe la pregunta o concepto'}),
            'reverso': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Escribe la respuesta'}),
            'caja': forms.NumberInput(attrs={'min': '1', 'max': '5'}),
            'facilidad': forms.NumberInput(attrs={'min': '1', 'max': '5', 'step': '0.1'}),
            'intervalo_dias': forms.NumberInput(attrs={'min': '1', 'max': '365'}),
            'proximo_repaso': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean_anverso(self):
        texto = self.cleaned_data.get('anverso', '').strip()
        if len(texto) < 5:
            raise forms.ValidationError('El anverso debe tener al menos 5 caracteres.')
        return texto

    def clean_reverso(self):
        texto = self.cleaned_data.get('reverso', '').strip()
        if len(texto) < 5:
            raise forms.ValidationError('El reverso debe tener al menos 5 caracteres.')
        return texto

    def clean_caja(self):
        caja = self.cleaned_data.get('caja')
        if caja is not None and not 1 <= caja <= 5:
            raise forms.ValidationError('La caja debe estar entre 1 y 5.')
        return caja

    def clean_metodo(self):
        metodo = self.cleaned_data.get('metodo')
        if metodo and Tarjeta.objects.filter(metodo=metodo).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Este método ya tiene una tarjeta asociada.')
        return metodo


class EsquemaModelForm(CreadoPorMixin, ModelForm):
    restricciones = {'metodo': 'temario__estudiante'}

    class Meta:
        model = Esquema
        fields = ['metodo', 'contenido', 'tipo_esquema', 'imagen_url', 'imagen']
        labels = {
            'metodo': 'Método de estudio', 'contenido': 'Contenido del esquema',
            'tipo_esquema': 'Tipo de esquema', 'imagen_url': 'URL de imagen (opcional)',
            'imagen': 'Subir imagen (opcional)',
        }
        widgets = {
            'metodo': forms.Select(),
            'contenido': forms.Textarea(attrs={'rows': 5, 'placeholder': 'Describe el contenido del esquema'}),
            'tipo_esquema': forms.Select(),
            'imagen_url': forms.URLInput(attrs={'placeholder': 'https://...'}),
            'imagen': forms.ClearableFileInput(attrs={'accept': 'image/png,image/jpeg,image/webp'}),
        }

    def clean_contenido(self):
        contenido = self.cleaned_data.get('contenido', '').strip()
        if len(contenido) < 20:
            raise forms.ValidationError('El contenido debe tener al menos 20 caracteres.')
        return contenido

    def clean_imagen(self):
        imagen = self.cleaned_data.get('imagen')
        if imagen:
            if imagen.size > 5 * 1024 * 1024:
                raise forms.ValidationError('La imagen no puede superar los 5 MB.')
            extension = imagen.name.rsplit('.', 1)[-1].lower() if '.' in imagen.name else ''
            if extension not in ['jpg', 'jpeg', 'png', 'webp']:
                raise forms.ValidationError('Solo se permiten imágenes JPG, JPEG, PNG o WEBP.')
        return imagen

    def clean_metodo(self):
        metodo = self.cleaned_data.get('metodo')
        if metodo and Esquema.objects.filter(metodo=metodo).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Este método ya tiene un esquema asociado.')
        return metodo


class BusquedaTemarioForm(UsuarioRequestMixin, forms.Form):
    texto = forms.CharField(label='Nombre o descripción', required=False, widget=forms.TextInput(attrs={'placeholder': 'Mínimo 2 caracteres'}))
    estudiante = forms.ModelChoiceField(label='Estudiante', queryset=Estudiante.objects.select_related('user').all(), required=False, empty_label='Cualquier estudiante', widget=forms.Select())
    activa = forms.ChoiceField(label='Estado', required=False, choices=[('', 'Cualquier estado'), ('1', 'Activos'), ('0', 'Inactivos')], widget=forms.RadioSelect())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Un estudiante solo busca entre SUS temarios: no tiene sentido elegir estudiante.
        if self.estudiante is not None:
            del self.fields['estudiante']

    def clean_texto(self):
        texto = self.cleaned_data.get('texto', '').strip()
        if texto and len(texto) < 2:
            raise forms.ValidationError('Escribe al menos 2 caracteres.')
        return texto

    def clean(self):
        cleaned = super().clean()
        if not any(v not in (None, '', []) for v in cleaned.values()):
            self.add_error('texto', 'Introduce al menos un criterio de búsqueda.')
        return cleaned


class BusquedaSesionEstudioForm(UsuarioRequestMixin, forms.Form):
    restricciones = {'temario': 'estudiante'}

    notas = forms.CharField(label='Texto de las notas', required=False, widget=forms.TextInput(attrs={'placeholder': 'Buscar en las notas'}))
    temario = forms.ModelChoiceField(label='Temario', queryset=Temario.objects.all(), required=False, empty_label='Cualquier temario', widget=forms.Select())
    minutos_desde = forms.IntegerField(label='Minutos estudiados desde', required=False, min_value=0, widget=forms.NumberInput(attrs={'min': '0'}))

    def clean_notas(self):
        texto = self.cleaned_data.get('notas', '').strip()
        if texto and len(texto) < 2:
            raise forms.ValidationError('Escribe al menos 2 caracteres.')
        return texto

    def clean(self):
        cleaned = super().clean()
        if not any(v not in (None, '', []) for v in cleaned.values()):
            self.add_error('notas', 'Introduce al menos un criterio de búsqueda.')
        return cleaned


class BusquedaRegistroAnimoForm(UsuarioRequestMixin, forms.Form):
    estado = forms.ChoiceField(label='Estado de ánimo', required=False, choices=[('', 'Cualquier estado')] + list(RegistroAnimo.ESTADOS), widget=forms.Select())
    nivel_estres_min = forms.IntegerField(label='Estrés mínimo', required=False, min_value=1, max_value=10, widget=forms.NumberInput(attrs={'min': '1', 'max': '10'}))
    horas_sueno_min = forms.DecimalField(label='Horas de sueño mínimas', required=False, min_value=0, max_value=24, widget=forms.NumberInput(attrs={'min': '0', 'max': '24', 'step': '0.5'}))

    def clean(self):
        cleaned = super().clean()
        if not any(v not in (None, '', []) for v in cleaned.values()):
            self.add_error('estado', 'Introduce al menos un criterio de búsqueda.')
        return cleaned


class BusquedaMetodoEstudioForm(UsuarioRequestMixin, forms.Form):
    restricciones = {'temario': 'estudiante'}

    titulo = forms.CharField(label='Título', required=False, widget=forms.TextInput(attrs={'placeholder': 'Mínimo 2 caracteres'}))
    tipo = forms.ChoiceField(label='Tipo', required=False, choices=[('', 'Cualquier tipo')] + list(MetodoEstudio.TIPOS), widget=forms.Select())
    temario = forms.ModelChoiceField(label='Temario', queryset=Temario.objects.all(), required=False, empty_label='Cualquier temario', widget=forms.Select())

    def clean_titulo(self):
        titulo = self.cleaned_data.get('titulo', '').strip()
        if titulo and len(titulo) < 2:
            raise forms.ValidationError('Escribe al menos 2 caracteres.')
        return titulo

    def clean(self):
        cleaned = super().clean()
        if not any(v not in (None, '', []) for v in cleaned.values()):
            self.add_error('titulo', 'Introduce al menos un criterio de búsqueda.')
        return cleaned


class BusquedaTarjetaForm(UsuarioRequestMixin, forms.Form):
    texto = forms.CharField(label='Texto del anverso o reverso', required=False, widget=forms.TextInput(attrs={'placeholder': 'Buscar texto'}))
    caja_min = forms.IntegerField(label='Caja mínima', required=False, min_value=1, max_value=5, widget=forms.NumberInput(attrs={'min': '1', 'max': '5'}))
    proximo_repaso_hasta = forms.DateField(label='Próximo repaso hasta', required=False, widget=forms.DateInput(attrs={'type': 'date'}))

    def clean_texto(self):
        texto = self.cleaned_data.get('texto', '').strip()
        if texto and len(texto) < 2:
            raise forms.ValidationError('Escribe al menos 2 caracteres.')
        return texto

    def clean(self):
        cleaned = super().clean()
        if not any(v not in (None, '', []) for v in cleaned.values()):
            self.add_error('texto', 'Introduce al menos un criterio de búsqueda.')
        return cleaned


class BusquedaEsquemaForm(UsuarioRequestMixin, forms.Form):
    restricciones = {'metodo': 'temario__estudiante'}

    texto = forms.CharField(label='Texto del contenido', required=False, widget=forms.TextInput(attrs={'placeholder': 'Buscar en el contenido'}))
    tipo_esquema = forms.ChoiceField(label='Tipo de esquema', required=False, choices=[('', 'Cualquier tipo')] + list(Esquema.TIPOS_ESQUEMA), widget=forms.Select())
    metodo = forms.ModelChoiceField(label='Método de estudio', queryset=MetodoEstudio.objects.all(), required=False, empty_label='Cualquier método', widget=forms.Select())

    def clean_texto(self):
        texto = self.cleaned_data.get('texto', '').strip()
        if texto and len(texto) < 2:
            raise forms.ValidationError('Escribe al menos 2 caracteres.')
        return texto

    def clean(self):
        cleaned = super().clean()
        if not any(v not in (None, '', []) for v in cleaned.values()):
            self.add_error('texto', 'Introduce al menos un criterio de búsqueda.')
        return cleaned



# ---------------------------------------------------------------------------------------------------------------
# Registro de usuarios (Estudiante y Trabajador; el administrador NO se registra: se crea con createsuperuser)
# ---------------------------------------------------------------------------------------------------------------

class RegistroForm(UserCreationForm):
    ROLES = (
        (Usuario.ESTUDIANTE, 'Estudiante'),
        (Usuario.TRABAJADOR, 'Trabajador'),
    )
    # Edad mínima según el tipo de usuario (validación que depende del rol).
    EDAD_MINIMA = {Usuario.ESTUDIANTE: 16, Usuario.TRABAJADOR: 18}
    GRUPOS = {Usuario.ESTUDIANTE: 'Estudiantes', Usuario.TRABAJADOR: 'Trabajadores'}

    rol = forms.TypedChoiceField(label='Tipo de usuario', choices=ROLES, coerce=int)
    first_name = forms.CharField(label='Nombre', max_length=60)
    last_name = forms.CharField(label='Apellidos', max_length=100)
    email = forms.EmailField(label='Correo electrónico')
    fecha_nacimiento = forms.DateField(label='Fecha de nacimiento', widget=forms.DateInput(attrs={'type': 'date'}))
    # Cada tipo de usuario tiene sus propios objetivos: se muestra solo el que corresponde al rol elegido.
    objetivo_estudiante = forms.ChoiceField(label='Objetivo del estudiante', choices=Estudiante.OBJETIVOS, required=False)
    objetivo_trabajador = forms.ChoiceField(label='Objetivo del trabajador', choices=Trabajador.OBJETIVOS, required=False)
    acepta_tratamiento_salud = forms.BooleanField(label='Acepto el tratamiento de mis datos de salud', required=False)

    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ('username', 'first_name', 'last_name', 'email')

    field_order = ['rol', 'username', 'first_name', 'last_name', 'email', 'fecha_nacimiento',
                   'objetivo_estudiante', 'objetivo_trabajador', 'acepta_tratamiento_salud', 'password1', 'password2']

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if Usuario.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Ya existe un usuario con ese correo electrónico.')
        return email

    def clean_first_name(self):
        nombre = self.cleaned_data['first_name'].strip()
        if len(nombre) < 2:
            raise forms.ValidationError('El nombre debe tener al menos 2 caracteres.')
        return nombre

    def clean(self):
        cleaned = super().clean()
        rol = cleaned.get('rol')
        nacimiento = cleaned.get('fecha_nacimiento')

        if nacimiento:
            hoy = date.today()
            if nacimiento >= hoy:
                self.add_error('fecha_nacimiento', 'La fecha de nacimiento debe estar en el pasado.')
            elif rol in self.EDAD_MINIMA:
                edad = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
                if edad < self.EDAD_MINIMA[rol]:
                    self.add_error('fecha_nacimiento',
                                   f'Para registrarte como {dict(self.ROLES)[rol].lower()} debes tener al menos '
                                   f'{self.EDAD_MINIMA[rol]} años.')

        # El objetivo obligatorio depende del tipo de usuario.
        if rol == Usuario.ESTUDIANTE and not cleaned.get('objetivo_estudiante'):
            self.add_error('objetivo_estudiante', 'Elige tu objetivo como estudiante.')
        if rol == Usuario.TRABAJADOR and not cleaned.get('objetivo_trabajador'):
            self.add_error('objetivo_trabajador', 'Elige tu objetivo como trabajador.')

        # Sin el fixture no existen los grupos de permisos y el usuario no podría hacer nada.
        if rol in self.GRUPOS and not Group.objects.filter(name=self.GRUPOS[rol]).exists():
            raise forms.ValidationError(
                'Faltan los grupos de permisos. Carga el fixture: python manage.py loaddata datos_iniciales')
        return cleaned

    @transaction.atomic
    def save(self, commit=True):
        """Crea el Usuario, su perfil según el rol y lo mete en el grupo de permisos correspondiente."""
        usuario = super().save(commit=False)
        rol = self.cleaned_data['rol']
        usuario.rol = rol
        usuario.email = self.cleaned_data['email']
        usuario.save()

        if rol == Usuario.ESTUDIANTE:
            # Un estudiante empieza en el nivel 1 con 0 XP, su objetivo y una mascota (huevo).
            estudiante = Estudiante.objects.create(
                user=usuario, objetivo=self.cleaned_data['objetivo_estudiante'],
                fecha_nacimiento=self.cleaned_data['fecha_nacimiento'],
                acepta_tratamiento_salud=self.cleaned_data['acepta_tratamiento_salud'],
                nivel=1, xp=0,
            )
            Mascota.objects.create(estudiante=estudiante)
        else:
            # Un trabajador no tiene nivel, XP ni mascota: solo su objetivo profesional.
            Trabajador.objects.create(
                user=usuario, objetivo=self.cleaned_data['objetivo_trabajador'],
                fecha_nacimiento=self.cleaned_data['fecha_nacimiento'],
                acepta_tratamiento_salud=self.cleaned_data['acepta_tratamiento_salud'],
            )
        usuario.groups.add(Group.objects.get(name=self.GRUPOS[rol]))
        return usuario


# ---------------------------------------------------------------------------------------------------------------
# Psicólogos favoritos: el select cambia según el usuario logueado (solo salen los que aún no son favoritos suyos)
# ---------------------------------------------------------------------------------------------------------------

class FavoritoForm(UsuarioRequestMixin, forms.Form):
    psicologo = forms.ModelChoiceField(label='Psicólogo', queryset=Psicologo.objects.none(),
                                       empty_label='Elige un psicólogo', widget=forms.Select())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        usuario = self.request.user
        perfil = perfil_estudiante(usuario) or perfil_trabajador(usuario)
        favoritos = perfil.psicologos_favoritos.values('pk') if perfil else []
        # ManyToMany filtrado por el usuario: se excluyen los psicólogos que ya tiene como favoritos.
        self.fields['psicologo'].queryset = Psicologo.objects.exclude(pk__in=favoritos).order_by('nombre_completo')
