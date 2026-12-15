# FocoQuest · URLs, vistas y QuerySets

## Flujo de ramas de Git

* `master`: rama principal. Solo recibe la fusión de la rama de la tarea cuando está todo terminado.
* `URLS`: rama de esta tarea.
* `URL1` … `URL10`: una rama por cada URL. Cada una se crea desde `URLS` y se fusiona de nuevo en `URLS`
  (`git merge --no-ff`).
* Al terminar, `URLS` se fusiona en `master`.

## Páginas de error personalizadas

Definidas en `mysite/urls.py` (`handler400`, `handler403`, `handler404`, `handler500`) con sus vistas en
`FocoQuest/views.py` y sus plantillas en `FocoQuest/templates/FocoQuest/errores/`.

| Error | Plantilla | Cómo provocarlo (enlaces también en el index) |
|---|---|---|
| 400 Petición incorrecta | `errores/400.html` | `/probar-error/400/` (la vista lanza `BadRequest`) |
| 403 Acceso prohibido | `errores/403.html` | `/probar-error/403/` (la vista lanza `PermissionDenied`) |
| 404 Página no encontrada | `errores/404.html` | cualquier URL inexistente, p. ej. `/esta-pagina-no-existe/` |
| 500 Error del servidor | `errores/500.html` | `/probar-error/500/` (la vista lanza una excepción) |

## Explicación de lo investigado
* **`Q` y el operador `|` (filtro con OR)**: `filter(a=1, b=2)` combina las condiciones con AND. Para un OR se
  envuelve cada condición en un objeto `Q` (`from django.db.models import Q`) y se unen con `|`:
  `filter(Q(a=1) | Q(b=2))`. Se usa en la URL 4.
* **`aggregate()`**: calcula un único valor sobre todas las filas de un queryset usando funciones de
  agregación (`Count`, `Avg`, `Min`, `Max`, `Sum`, de `django.db.models`). Devuelve un **diccionario**
  (`{'total': 7, 'precio_medio': ...}`), no un queryset. En SQL equivale a `SELECT COUNT(..), AVG(..) ... FROM ...`.
  Se usa en la URL 5.

## URLs de la aplicación

### URL 1 · `estudiante/<int:id_estudiante>/temarios/`

* **Nombre de la URL:** `temarios_estudiante` · **Ejemplo:** `/estudiante/1/temarios/`
* **Vista:** `temarios_estudiante` en `FocoQuest/views.py` · **Plantilla:** `FocoQuest/templates/FocoQuest/estudiante/temarios.html`
* **Qué hace:** Muestra todos los temarios de un estudiante (por su id) con los datos completos del estudiante, de su usuario y de su mascota.
* **Requisitos que cumple:**
  * Parámetro **entero** (`<int:id_estudiante>`)
  * Relación **ManyToOne** (Temario → Estudiante)
  * Relación **OneToOne** (Estudiante → User y Estudiante → Mascota, esta última inversa)
  * `order_by`
  * Consulta optimizada con `select_related` (1 sola consulta)
* **Consultas a la base de datos por petición:** 1
* **QuerySet:**

```python
Temario.objects.select_related("estudiante__user", "estudiante__mascota").filter(estudiante=id_estudiante).order_by("fecha_examen")
```

* **SQL equivalente:**

```sql
SELECT t.*, e.*, u.*, m.*
FROM FocoQuest_temario t
  INNER JOIN FocoQuest_estudiante e ON t.estudiante_id = e.id
  INNER JOIN auth_user u ON e.user_id = u.id
  LEFT OUTER JOIN FocoQuest_mascota m ON m.estudiante_id = e.id
WHERE t.estudiante_id = :id_estudiante
ORDER BY t.fecha_examen ASC;
```

### URL 2 · `psicologos/especialidad/<str:nombre_especialidad>/`

* **Nombre de la URL:** `psicologos_especialidad` · **Ejemplo:** `/psicologos/especialidad/Ansiedad/`
* **Vista:** `psicologos_especialidad` en `FocoQuest/views.py` · **Plantilla:** `FocoQuest/templates/FocoQuest/psicologo/por_especialidad.html`
* **Qué hace:** Lista los psicólogos que tienen una especialidad (texto recibido por la URL) con toda su información, todas sus especialidades y quién los tiene como favoritos.
* **Requisitos que cumple:**
  * Parámetro **string** (`<str:nombre_especialidad>`)
  * Relación **ManyToMany** (Psicólogo ↔ Especialidad)
  * Uso de **relación reversa** (`seguidores_estudiantes`, `seguidores_trabajadores`, M2M inversas por `related_name`)
  * Relación **OneToOne** (Psicólogo → User, opcional)
  * `order_by`
  * Consulta optimizada: `select_related` + `prefetch_related` (6 consultas fijas, sin importar cuántos psicólogos haya)
* **Consultas a la base de datos por petición:** 6
* **QuerySet:**

```python
Psicologo.objects.select_related("user").prefetch_related("especialidades", "seguidores_estudiantes__user", "seguidores_trabajadores__user").filter(especialidades__nombre__icontains=nombre_especialidad).distinct().order_by("nombre_completo")
```

* **SQL equivalente:**

```sql
SELECT DISTINCT p.*, u.*
FROM FocoQuest_psicologo p
  INNER JOIN FocoQuest_psicologo_especialidades pe ON p.id = pe.psicologo_id
  INNER JOIN FocoQuest_especialidad esp ON pe.especialidad_id = esp.id
  LEFT OUTER JOIN auth_user u ON p.user_id = u.id
WHERE esp.nombre LIKE '%:nombre_especialidad%'
ORDER BY p.nombre_completo ASC;
-- + 5 consultas de prefetch_related (especialidades, estudiantes seguidores, sus usuarios,
--   trabajadores seguidores y sus usuarios), todas con WHERE ... IN (...)
```

### URL 3 · `psicologos/<str:modalidad>/<int:precio_maximo>/`

* **Nombre de la URL:** `psicologos_modalidad_precio` · **Ejemplo:** `/psicologos/Online/50/`
* **Vista:** `psicologos_modalidad_precio` en `FocoQuest/views.py` · **Plantilla:** `FocoQuest/templates/FocoQuest/psicologo/por_modalidad_precio.html`
* **Qué hace:** Muestra los psicólogos de una modalidad cuyo precio por sesión no supera un máximo, del más barato al más caro.
* **Requisitos que cumple:**
  * **Dos parámetros** en la URL (`<str:modalidad>` y `<int:precio_maximo>`)
  * Parámetro **entero** y parámetro **string**
  * **Filtro con AND** (`filter(modalidad=..., precio_sesion__lte=...)`)
  * Relación **ManyToMany** (Psicólogo ↔ Especialidad) y **OneToOne** (Psicólogo → User)
  * `order_by`
  * Consulta optimizada: `select_related` + `prefetch_related` (2 consultas)
* **Consultas a la base de datos por petición:** 2
* **QuerySet:**

```python
Psicologo.objects.select_related("user").prefetch_related("especialidades").filter(modalidad=modalidad, precio_sesion__lte=precio_maximo).order_by("precio_sesion")
```

* **SQL equivalente:**

```sql
SELECT p.*, u.*
FROM FocoQuest_psicologo p
  LEFT OUTER JOIN auth_user u ON p.user_id = u.id
WHERE p.modalidad = :modalidad AND p.precio_sesion <= :precio_maximo
ORDER BY p.precio_sesion ASC;
-- + 1 consulta de prefetch_related para las especialidades (WHERE pe.psicologo_id IN (...))
```

### URL 4 · `estudiantes/destacados/`

* **Nombre de la URL:** `estudiantes_destacados` · **Ejemplo:** `/estudiantes/destacados/`
* **Vista:** `estudiantes_destacados` en `FocoQuest/views.py` · **Plantilla:** `FocoQuest/templates/FocoQuest/estudiante/destacados.html`
* **Qué hace:** Lista los estudiantes de nivel alto o con racha larga, con su usuario, su mascota y todos sus logros (con el progreso de cada uno).
* **Requisitos que cumple:**
  * **Filtro con OR** (objetos `Q` unidos con `|`)
  * Relación **ManyToMany con tabla intermedia** (Estudiante ↔ Logro a través de ObtencionLogro)
  * Relación **OneToOne** (Estudiante → User, Estudiante → Mascota)
  * `order_by`
  * Consulta optimizada: `select_related` + `prefetch_related` (3 consultas)
* **Consultas a la base de datos por petición:** 3
* **QuerySet:**

```python
Estudiante.objects.select_related("user", "mascota").prefetch_related("obtenciones__logro").filter(Q(nivel__gte=8) | Q(racha_actual__gte=10)).order_by("-nivel")
```

* **SQL equivalente:**

```sql
SELECT e.*, u.*, m.*
FROM FocoQuest_estudiante e
  INNER JOIN auth_user u ON e.user_id = u.id
  LEFT OUTER JOIN FocoQuest_mascota m ON m.estudiante_id = e.id
WHERE (e.nivel >= 8 OR e.racha_actual >= 10)
ORDER BY e.nivel DESC;
-- + 2 consultas de prefetch_related: obtenciones (WHERE estudiante_id IN (...)) y logros (WHERE id IN (...))
```

### URL 5 · `psicologos/estadisticas/`

* **Nombre de la URL:** `psicologos_estadisticas` · **Ejemplo:** `/psicologos/estadisticas/`
* **Vista:** `psicologos_estadisticas` en `FocoQuest/views.py` · **Plantilla:** `FocoQuest/templates/FocoQuest/psicologo/estadisticas.html`
* **Qué hace:** Calcula con `aggregate` el nº de psicólogos con precio, el precio medio, mínimo y máximo, cuenta los que no tienen precio y lista los psicólogos con todo su detalle.
* **Requisitos que cumple:**
  * **Filtro con `aggregate`** (`Count`, `Avg`, `Min`, `Max`)
  * **Filtro con None** (`precio_sesion=None` y `precio_sesion__isnull=False`)
  * Relación **ManyToMany** (Psicólogo ↔ Especialidad) y **OneToOne** (Psicólogo → User)
  * `order_by`
  * Consulta optimizada: `select_related` + `prefetch_related` (4 consultas en total)
* **Consultas a la base de datos por petición:** 4
* **QuerySet:**

```python
Psicologo.objects.filter(precio_sesion__isnull=False).aggregate(total=Count("id"), precio_medio=Avg("precio_sesion"), precio_minimo=Min("precio_sesion"), precio_maximo=Max("precio_sesion"))
```

* **SQL equivalente:**

```sql
SELECT COUNT(p.id) AS total, AVG(p.precio_sesion) AS precio_medio,
       MIN(p.precio_sesion) AS precio_minimo, MAX(p.precio_sesion) AS precio_maximo
FROM FocoQuest_psicologo p
WHERE p.precio_sesion IS NOT NULL;
-- Además: SELECT COUNT(*) FROM FocoQuest_psicologo WHERE precio_sesion IS NULL;
-- y el listado (select_related + prefetch_related, ORDER BY precio_sesion ASC)
```

### URL 6 · `estudiantes/ranking/`

* **Nombre de la URL:** `ranking_estudiantes` · **Ejemplo:** `/estudiantes/ranking/`
* **Vista:** `ranking_estudiantes` en `FocoQuest/views.py` · **Plantilla:** `FocoQuest/templates/FocoQuest/estudiante/ranking.html`
* **Qué hace:** Muestra el top 3 de estudiantes por XP con su usuario, su mascota y todos sus temarios.
* **Requisitos que cumple:**
  * **Limit** (`[:3]` → `LIMIT 3`)
  * `order_by` descendente (`-xp`)
  * Relación **OneToOne** (Estudiante → User y Mascota)
  * Relación **ManyToOne** inversa (Estudiante → Temarios)
  * Consulta optimizada: `select_related` + `prefetch_related` (2 consultas)
* **Consultas a la base de datos por petición:** 2
* **QuerySet:**

```python
Estudiante.objects.select_related("user", "mascota").prefetch_related("temarios").order_by("-xp")[:3]
```

* **SQL equivalente:**

```sql
SELECT e.*, u.*, m.*
FROM FocoQuest_estudiante e
  INNER JOIN auth_user u ON e.user_id = u.id
  LEFT OUTER JOIN FocoQuest_mascota m ON m.estudiante_id = e.id
ORDER BY e.xp DESC
LIMIT 3;
-- + SELECT t.* FROM FocoQuest_temario t WHERE t.estudiante_id IN (ids de los 3 estudiantes);
```

### URL 7 · `^estudiantes/examen/(?P<anio>[0-9]{4})/$  (re_path)`

* **Nombre de la URL:** `estudiantes_examen_anio` · **Ejemplo:** `/estudiantes/examen/2027/`
* **Vista:** `estudiantes_examen_anio` en `FocoQuest/views.py` · **Plantilla:** `FocoQuest/templates/FocoQuest/estudiante/examenes_anio.html`
* **Qué hace:** Muestra los estudiantes que tienen algún temario con examen en el año indicado, con su usuario, su mascota y todos sus temarios.
* **Requisitos que cumple:**
  * **URL con `re_path`** (expresión regular de 4 dígitos)
  * **Relación reversa** (`temarios__fecha_examen__year` desde Estudiante)
  * Relación **ManyToOne** inversa (Estudiante → Temarios) y **OneToOne** (User y Mascota)
  * `order_by` por un campo de la tabla relacionada (`user__username`)
  * Consulta optimizada: `select_related` + `prefetch_related` + `distinct` (2 consultas)
* **Consultas a la base de datos por petición:** 2
* **QuerySet:**

```python
Estudiante.objects.select_related("user", "mascota").prefetch_related("temarios").filter(temarios__fecha_examen__year=anio).distinct().order_by("user__username")
```

* **SQL equivalente:**

```sql
SELECT DISTINCT e.*, u.*, m.*
FROM FocoQuest_estudiante e
  INNER JOIN FocoQuest_temario t ON e.id = t.estudiante_id
  INNER JOIN auth_user u ON e.user_id = u.id
  LEFT OUTER JOIN FocoQuest_mascota m ON m.estudiante_id = e.id
WHERE t.fecha_examen BETWEEN :anio-01-01 AND :anio-12-31
ORDER BY u.username ASC;
-- + SELECT t.* FROM FocoQuest_temario t WHERE t.estudiante_id IN (...);
```

### URL 8 · `estudiantes/sin-logros/`

* **Nombre de la URL:** `estudiantes_sin_logros` · **Ejemplo:** `/estudiantes/sin-logros/`
* **Vista:** `estudiantes_sin_logros` en `FocoQuest/views.py` · **Plantilla:** `FocoQuest/templates/FocoQuest/estudiante/sin_logros.html`
* **Qué hace:** Lista los estudiantes sin ningún logro, con su usuario, su mascota y sus psicólogos favoritos (con usuario y especialidades).
* **Requisitos que cumple:**
  * **Filtro con None en una tabla intermedia** (`filter(obtenciones=None)` sobre ObtencionLogro)
  * Relación **ManyToMany** (Estudiante ↔ Psicólogo favoritos; Psicólogo ↔ Especialidad)
  * Relación **OneToOne** (User, Mascota y User del psicólogo)
  * `order_by` por campo de tabla relacionada
  * Consulta optimizada: `select_related` + `prefetch_related` (4 consultas)
* **Consultas a la base de datos por petición:** 4
* **QuerySet:**

```python
Estudiante.objects.select_related("user", "mascota").prefetch_related("psicologos_favoritos__user", "psicologos_favoritos__especialidades").filter(obtenciones=None).order_by("user__username")
```

* **SQL equivalente:**

```sql
SELECT e.*, u.*, m.*
FROM FocoQuest_estudiante e
  LEFT OUTER JOIN FocoQuest_obtencionlogro o ON e.id = o.estudiante_id
  INNER JOIN auth_user u ON e.user_id = u.id
  LEFT OUTER JOIN FocoQuest_mascota m ON m.estudiante_id = e.id
WHERE o.id IS NULL
ORDER BY u.username ASC;
-- + 3 consultas de prefetch_related (psicólogos favoritos, sus usuarios y sus especialidades)
```

### URL 9 · `logro/<int:id_logro>/estudiantes/`

* **Nombre de la URL:** `estudiantes_logro` · **Ejemplo:** `/logro/2/estudiantes/`
* **Vista:** `estudiantes_logro` en `FocoQuest/views.py` · **Plantilla:** `FocoQuest/templates/FocoQuest/logro/estudiantes.html`
* **Qué hace:** Muestra quién ha obtenido un logro (por su id) con el progreso de cada estudiante y todos los datos del logro, del estudiante, de su usuario y de su mascota.
* **Requisitos que cumple:**
  * Parámetro **entero** (`<int:id_logro>`)
  * **Tabla intermedia** del ManyToMany (ObtencionLogro) consultada con dos relaciones **ManyToOne**
  * Relación **OneToOne** (Estudiante → User y Mascota)
  * `order_by` descendente
  * Consulta optimizada con `select_related` (1 sola consulta)
* **Consultas a la base de datos por petición:** 1
* **QuerySet:**

```python
ObtencionLogro.objects.select_related("estudiante__user", "estudiante__mascota", "logro").filter(logro=id_logro).order_by("-progreso")
```

* **SQL equivalente:**

```sql
SELECT o.*, l.*, e.*, u.*, m.*
FROM FocoQuest_obtencionlogro o
  INNER JOIN FocoQuest_estudiante e ON o.estudiante_id = e.id
  INNER JOIN auth_user u ON e.user_id = u.id
  LEFT OUTER JOIN FocoQuest_mascota m ON m.estudiante_id = e.id
  INNER JOIN FocoQuest_logro l ON o.logro_id = l.id
WHERE o.logro_id = :id_logro
ORDER BY o.progreso DESC;
```

### URL 10 · `trabajadores/favoritos/`

* **Nombre de la URL:** `trabajadores_favoritos` · **Ejemplo:** `/trabajadores/favoritos/`
* **Vista:** `trabajadores_favoritos` en `FocoQuest/views.py` · **Plantilla:** `FocoQuest/templates/FocoQuest/trabajador/favoritos.html`
* **Qué hace:** Lista los trabajadores con su usuario y sus psicólogos favoritos (con el usuario y las especialidades de cada psicólogo).
* **Requisitos que cumple:**
  * Relación **ManyToMany** (Trabajador ↔ Psicólogo favoritos; Psicólogo ↔ Especialidad)
  * Relación **OneToOne** (Trabajador → User y Psicólogo → User)
  * `order_by` por campo de tabla relacionada (`user__last_name`)
  * Consulta optimizada: `select_related` + `prefetch_related` (4 consultas)
* **Consultas a la base de datos por petición:** 4
* **QuerySet:**

```python
Trabajador.objects.select_related("user").prefetch_related("psicologos_favoritos__user", "psicologos_favoritos__especialidades").order_by("user__last_name")
```

* **SQL equivalente:**

```sql
SELECT t.*, u.*
FROM FocoQuest_trabajador t
  INNER JOIN auth_user u ON t.user_id = u.id
ORDER BY u.last_name ASC;
-- + 3 consultas de prefetch_related (psicólogos favoritos, sus usuarios y sus especialidades)
```

## Resumen del cumplimiento de requisitos

| Requisito de la tarea | Dónde se cumple |
|---|---|
| 10 URLs con vistas, QuerySet y plantillas | URLs 1 a 10 (sección 7) |
| Una rama por URL fusionada en la rama de la tarea | Ramas `URL1`…`URL10` fusionadas en `URLS` (sección 4) |
| Datos entre tablas **ManyToMany**, **OneToOne** y **ManyToOne** | ManyToMany: URLs 2, 3, 4, 5, 8, 10 · OneToOne: todas (User, Mascota) · ManyToOne: URLs 1, 6, 7, 9 |
| Comentario en cada vista explicando lo que hace | Todas las vistas de `FocoQuest/views.py` |
| Todas las URLs detalladas en el README con sus requisitos | Sección 7 |
| Página de error personalizada para los 4 tipos de error | Sección 5 (400, 403, 404, 500) |
| URLs que funcionan y muestran resultados | Todos los enlaces del index devuelven datos del fixture |
| Mostrar siempre toda la información de los modelos relacionados | Las plantillas muestran todos los campos de cada modelo relacionado (salvo la contraseña del `User`, por seguridad) |
| Queries optimizadas | `select_related` y `prefetch_related` en todas; nº de consultas fijo por URL (indicado en cada sección) |
| SQL comentado en cada QuerySet | Comentario `# SELECT ...` dentro de cada vista y bloque SQL en el README |
| `re_path` | URL 7 |
| Dos parámetros | URL 3 (`<str:modalidad>/<int:precio_maximo>`) |
| Parámetro entero | URLs 1, 3 y 9 |
| Parámetro string | URLs 2 y 3 |
| Filtro con **AND** | URL 3 |
| Filtro con **OR** | URL 4 (`Q(...) \| Q(...)`) |
| **aggregate** | URL 5 (`Count`, `Avg`, `Min`, `Max`) |
| **Relación reversa** | URL 2 (`seguidores_estudiantes`, `seguidores_trabajadores`) y URL 7 (`temarios__fecha_examen__year`) |
| **order_by** | Todas las URLs de listado |
| **Limit** | URL 6 (`[:3]`) |
| Filtro con **None** en tabla intermedia | URL 8 (`filter(obtenciones=None)` sobre ObtencionLogro); URL 5 usa además `precio_sesion=None` |
| Index con acceso a todas las URLs | `/` (`FocoQuest/templates/FocoQuest/index.html`) |
| Archivos que no se suben a Git | `.gitignore`|
| Fixture con datos de prueba | `FocoQuest/fixtures/datos_iniciales.json`|
| Proyecto en modo producción | `DEBUG = False`|
| Se puede descargar de Git, cargar el fixture y probar las URLs |



## Templates (herencia, parciales, CSS, JS y logotipo)

```
FocoQuest/templates/
├── estructura/
│   ├── base.html      ← plantilla padre (incluye menu.html y pie.html)
│   ├── menu.html      ← menú de navegación superior con los links
│   └── pie.html       ← pie de página
├── parciales/         ← contenido de cada {% for %} (se incluye con {% include %})
└── FocoQuest/
    ├── index.html
    ├── estudiante/    temarios, destacados, ranking, examenes_anio, sin_logros
    ├── psicologo/     por_especialidad, por_modalidad_precio, estadisticas
    ├── logro/         estudiantes
    ├── trabajador/    favoritos
    └── errores/       400, 403, 404, 500
FocoQuest/static/FocoQuest/
├── css/estilos.css
├── js/script.js       ← botón "Subir"
└── img/logo.png       ← logotipo del proyecto
```

## Cómo se ha hecho cada punto

- **Menú de navegación:** `estructura/menu.html`, con un link a cada URL usando `{% url %}`.
- **Pie de página:** `estructura/pie.html`.
- **Plantilla base:** `estructura/base.html` incluye las dos anteriores y define los bloques `contenido` y `cabecera`. Además hay un bloque `titulo` para el `<title>`.
- **CSS y JavaScript:** se cargan en `base.html` con `{% load static %}` y `{% static 'FocoQuest/css/estilos.css' %}` / `{% static 'FocoQuest/js/script.js' %}`.
- **Logotipo:** `<img src="{% static 'FocoQuest/img/logo.png' %}">` dentro de la cabecera de `base.html`.
- **Herencia:** las 15 páginas (`index`, las 10 URLs y las 4 páginas de error) empiezan con `{% extends 'estructura/base.html' %}`.
- **Parciales de los `for`:** cada bucle de lista incluye un parcial (`{% include 'parciales/...' %}`). Por ejemplo, `estudiante/ranking.html` usa `estudiante_ranking.html`, y dentro este usa `temario.html` en su propio bucle.
- **Fechas:** `date:"d/m/Y"` para fechas y `date:"d/m/Y H:i"` para fecha y hora. Las horas usan `time:"H:i"`. Si no hay fecha se muestra `-` o `nunca` con `default`.

## Template tags usados (más de 5)

| Tag | Dónde |
|---|---|
| `if / elif / else` | `parciales/estudiante.html`, `parciales/psicologo.html`, `parciales/mascota_datos.html`, `parciales/obtencion.html`… |
| `for ... empty` | todas las páginas de lista (en el parcial) y los bucles anidados: `psicologo.html` (especialidades), `psicologo_especialidad.html` (seguidores), `estudiante_ranking.html` (temarios)… |
| `extends` y `block` | todas las páginas (`titulo`, `cabecera`, `contenido`) |
| `include` | `base.html` (menú y pie) y todas las listas (parciales). También con `with`, por ejemplo `include 'parciales/usuario_datos.html' with usuario=psicologo.user` |
| `url` | `menu.html` e `index.html` |
| `static` y `load` | `base.html` |
| `with` | `parciales/estudiante_destacado.html` (`{% with logros=estudiante.obtenciones.all %}`) |
| `firstof` | `parciales/trabajador_favoritos.html` (nombre o, si no hay, el nombre de usuario) |
| `now` | `estructura/pie.html` |
| `comment` | `FocoQuest/index.html` |
| `forloop.counter` | en los parciales de lista (números y fila par/impar) |

## Operadores usados en los `if` (más de 5)

| Operador | Dónde |
|---|---|
| `==` | `psicologo.html` (`modalidad == "Online"`), `obtencion.html` y `obtencion_estudiante.html` (`progreso == 100`) |
| `!=` | `psicologo.html` (`modalidad != "Presencial"`) |
| `>=` | `estudiante.html` (`nivel >= 8`, `racha_actual >= 10`) |
| `>` | `estudiante.html` (`racha_actual > racha_maxima`) |
| `<` | `psicologo.html` (`precio_sesion < 50`) |
| `<=` | `mascota_datos.html` (`energia <= 30`) |
| `and` | `estudiante.html` (`nivel >= 8 and racha_actual >= 10`), `psicologo.html` (`precio_sesion and precio_sesion < 50`) |
| `or` | `usuario_datos.html` (`is_staff or is_superuser`) |
| `not` | `psicologo.html` (`not psicologo.telefono`) |
| `not in` | `mascota_datos.html` (`etapa not in "Adulta Resplandeciente"`) |

## Template filters usados (más de 10)

| Filtro | Dónde |
|---|---|
| `date` | fechas en `estudiante.html`, `psicologo.html`, `temario.html`, `obtencion.html`, `usuario_datos.html`… |
| `time` | `estudiante.html` (hora de recordatorio) |
| `default` | casi todos los parciales (`"-"`, `"nunca"`, `"sin precio"`) |
| `yesno` | `usuario_datos.html`, `mascota_datos.html`, `estudiante.html`, `especialidad.html`… |
| `floatformat` | `psicologo.html`, `temario.html`, `estadisticas.html` |
| `upper` | `mascota_datos.html` (color) |
| `lower` | `usuario_datos.html` y `psicologo.html` (email) |
| `title` | `psicologo.html`, `psicologo_card.html` (nombre) |
| `capfirst` | `especialidad.html` |
| `truncatechars` | `estudiante.html`, `trabajador.html`, `psicologo.html`, `temario.html` |
| `pluralize` | `estudiante.html` (días), `estudiante/temarios.html` (temarios) |
| `length` | `psicologo.html`, `estudiante_destacado.html`, `estudiante/temarios.html` |
| `divisibleby` | todos los parciales de tarjeta (clase `par` / `impar`) |
| `timesince` | `psicologo.html` (hace cuánto se dio de alta) |
| `urlize` | `psicologo.html` y `usuario_datos.html` (email y web como enlaces) |

## Archivos estáticos con `DEBUG = False`

> Nota: esta sección es de la entrega anterior. En la entrega CRUD el proyecto está con `DEBUG = True` (ver «Instalación y ejecución» más abajo), porque así Django sirve también las imágenes subidas.

Como el proyecto está en modo producción, `runserver` no sirve los archivos estáticos (CSS, JS y logo). Para probarlo en local:

```
python manage.py runserver --insecure
```

En un servidor real hay que ejecutar `python manage.py collectstatic` y configurar la carpeta `static` en el hosting (por ejemplo, PythonAnywhere).

## Entrega CRUD · seis modelos

Esta entrega añade a FocoQuest un **CRUD completo (Crear, Leer con búsqueda avanzada, Actualizar y Eliminar) de 6 modelos**: `Temario`, `SesionEstudio`, `RegistroAnimo`, `MetodoEstudio`, `Tarjeta` y `Esquema`. Se accede desde el índice (`/`) y desde el menú superior.

### Enlaces para comprobar el proyecto

Repositorio: https://github.com/Mlopsan29/FocoQuest-URLS

| Rama | Contenido | Enlace |
|---|---|---|
| `Create` | CRUD · Crear | https://github.com/Mlopsan29/FocoQuest-URLS/tree/Create |
| `Read` | Crear + Leer (búsqueda avanzada) | https://github.com/Mlopsan29/FocoQuest-URLS/tree/Read |
| `Update` | Crear + Leer + Actualizar | https://github.com/Mlopsan29/FocoQuest-URLS/tree/Update |
| `Delete` | Crear + Leer + Actualizar + Eliminar (**versión completa**) | https://github.com/Mlopsan29/FocoQuest-URLS/tree/Delete |
| `CRUD` | Rama que reúne el resultado final de las cuatro | https://github.com/Mlopsan29/FocoQuest-URLS/tree/CRUD |

Cada rama tiene su proyecto en una carpeta propia (`FocoQuest-Rama-CREATE`, `FocoQuest-Rama-READ`, `FocoQuest-Rama-UPDATE` y `FocoQuest-Rama-DELETE`). Son instantáneas completas y ejecutables: cada una contiene las operaciones de las anteriores más la suya. La versión que se debe probar es la de la rama `Delete`.

### Instalación y ejecución

Desde la carpeta que contiene `manage.py` (en la rama `Delete`: `FocoQuest-Rama-DELETE`):

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata FocoQuest/fixtures/datos_iniciales.json
python manage.py runserver
```

Abrir `http://127.0.0.1:8000/`. Sin el `loaddata` la aplicación arranca sin datos.

`requirements.txt` incluye **Pillow**, necesario para subir imágenes. Con `DEBUG = True` (configuración actual) Django sirve los archivos estáticos y las imágenes subidas (`/media/`) sin pasos adicionales. Las imágenes subidas se guardan en `media/`, carpeta que está en `.gitignore`.

### URLs del CRUD

Todas las URLs siguen el mismo patrón por modelo (`<modelo>` = `temarios`, `sesiones`, `animos`, `metodos`, `tarjetas`, `esquemas`):

| Operación | URL | Nombre de la URL (ejemplo con Temario) |
|---|---|---|
| Listado | `/crud/<modelo>/` | `temario_lista` |
| **Crear** | `/crud/<modelo>/crear/` | `temario_crear` |
| **Leer** (búsqueda avanzada) | `/crud/<modelo>/buscar/` | `temario_buscar` |
| **Actualizar** | `/crud/<modelo>/<int:pk>/editar/` | `temario_editar` |
| **Eliminar** | `/crud/<modelo>/<int:pk>/eliminar/` | `temario_eliminar` |

Ejemplos: `/crud/temarios/`, `/crud/sesiones/crear/`, `/crud/esquemas/buscar/`, `/crud/tarjetas/3/editar/`, `/crud/metodos/5/eliminar/`.

Cómo está implementado: los formularios de crear y actualizar son `ModelForm` (`FocoQuest/forms.py`) y se procesan con las funciones genéricas `_crud_crear` y `_crud_editar` de `FocoQuest/views.py`. La búsqueda avanzada usa formularios `Form` normales enviados por `GET` (`_crud_buscar`). Eliminar muestra una página de confirmación y borra al recibir un `POST` (`_crud_eliminar`). Las plantillas están en `FocoQuest/templates/crud/` (`lista.html`, `formulario.html`, `busqueda.html`, `eliminar.html`). El resultado de cada operación se comunica con mensajes (`django.contrib.messages`).

Los formularios llevan `novalidate`, de modo que las validaciones se hacen en el servidor y los errores se muestran siempre bajo cada campo.

### Validaciones de cada formulario

Todos los formularios de crear y actualizar tienen **al menos dos campos validados** y muestran el mensaje de error bajo el campo afectado (más un aviso general: «Revisa los errores que aparecen en el formulario.»). El formulario de eliminar no tiene validaciones: solo pide confirmación.

**Crear y actualizar** (`TemarioModelForm`, `SesionEstudioModelForm`, `RegistroAnimoModelForm`, `MetodoEstudioModelForm`, `TarjetaModelForm`, `EsquemaModelForm`):

| Modelo | Campo | Validación |
|---|---|---|
| Temario | `nombre` | Mínimo 3 caracteres (se eliminan los espacios sobrantes). |
| Temario | `horas_objetivo` | Entre 0 y 300. |
| Temario | `fecha_examen` | No puede estar en el pasado. |
| Sesión | `minutos_estudiados` | Entre 1 y 1440. |
| Sesión | `pomodoros_completados` | Entre 0 y 48. |
| Sesión | `fin` | No puede ser anterior a `inicio`. |
| Ánimo | `nivel_estres` | Entre 1 y 10. |
| Ánimo | `horas_sueno` | Entre 0 y 24. |
| Ánimo | `sesion` | Una sesión solo puede tener un registro de ánimo (relación uno a uno). |
| Método | `titulo` | Mínimo 3 caracteres. |
| Método | `titulo` + `tipo` + `temario` | No puede repetirse la misma combinación (sin distinguir mayúsculas). |
| Tarjeta | `anverso` | Mínimo 5 caracteres. |
| Tarjeta | `reverso` | Mínimo 5 caracteres. |
| Tarjeta | `caja` | Entre 1 y 5. |
| Tarjeta | `metodo` | Un método solo puede tener una tarjeta. |
| Esquema | `contenido` | Mínimo 20 caracteres. |
| Esquema | `imagen` | Máximo 5 MB; solo JPG, JPEG, PNG o WEBP (Django comprueba además que sea una imagen real). |
| Esquema | `imagen_url` | Debe ser una URL válida. |
| Esquema | `metodo` | Un método solo puede tener un esquema. |

Además se aplican las validaciones automáticas de Django según el modelo: campos obligatorios, longitudes máximas, fechas y números con formato correcto.

**Búsqueda avanzada** (cada búsqueda usa **tres campos**, que se combinan con AND; solo se aplican los rellenados):

| Modelo | Campos de búsqueda | Validaciones |
|---|---|---|
| Temario | texto (nombre o descripción), estudiante, estado (activo/inactivo) | Texto: mínimo 2 caracteres. |
| Sesión | texto de las notas, temario, minutos estudiados desde | Notas: mínimo 2 caracteres. Minutos: no negativos. |
| Ánimo | estado de ánimo, estrés mínimo, horas de sueño mínimas | Estrés entre 1 y 10. Sueño entre 0 y 24. |
| Método | título, tipo, temario | Título: mínimo 2 caracteres. |
| Tarjeta | texto (anverso o reverso), caja mínima, próximo repaso hasta | Texto: mínimo 2 caracteres. Caja entre 1 y 5. Fecha válida. |
| Esquema | texto del contenido, tipo de esquema, método de estudio | Texto: mínimo 2 caracteres. |

En todas las búsquedas es obligatorio rellenar al menos un criterio («Introduce al menos un criterio de búsqueda.»).

### Widgets de los formularios

Los formularios usan los siguientes widgets de Django (`FocoQuest/forms.py`):

| Widget | Dónde se usa |
|---|---|
| `TextInput` | Temario (nombre), Método (título) y los campos de texto de las búsquedas. También como selector de color (`type="color"`) en Temario. |
| `Textarea` | Temario (descripción), Sesión (notas), Ánimo (comentario), Tarjeta (anverso y reverso), Esquema (contenido). |
| `NumberInput` | Horas, minutos, pomodoros, XP, estrés, sueño, caja, facilidad, intervalo, y los campos numéricos de las búsquedas. |
| `Select` | Claves foráneas (estudiante, temario, sesión, método) y tipos (método, esquema). |
| `DateInput` (`type="date"`) | Temario (fecha del examen), Tarjeta (próximo repaso) y búsqueda de Tarjeta. |
| `DateTimeInput` (`type="datetime-local"`) | Sesión (inicio y fin). |
| `CheckboxInput` | Temario (activo). |
| `RadioSelect` | Ánimo (estado de ánimo) y búsqueda de Temario (estado). |
| `URLInput` | Esquema (URL de imagen). |
| `ClearableFileInput` | Esquema (subida de imagen). |

Widget más característico de cada formulario de modelo:

| Modelo | Widget |
|---|---|
| Temario | `CheckboxInput` (y selector de color) |
| Sesión | `DateTimeInput` |
| Ánimo | `RadioSelect` |
| Método | `Select` (tipo de método) y `TextInput` (título) |
| Tarjeta | `DateInput` |
| Esquema | `ClearableFileInput` y `URLInput` |

### Imágenes y archivos (punto extra)

El modelo `Esquema` tiene el campo `imagen` (`ImageField`, `upload_to='esquemas/'`) además de `imagen_url`. Al crear o actualizar un esquema se puede subir una imagen (JPG, PNG o WEBP, máximo 5 MB). La imagen se ve en el **listado** y en los **resultados de la búsqueda avanzada** y, al pulsar sobre ella, se abre a tamaño completo en otra pestaña. Si el esquema solo tiene `imagen_url`, se muestra un enlace «Ver imagen enlazada». Configuración en `mysite/settings.py` (`MEDIA_URL`, `MEDIA_ROOT`) y en `mysite/urls.py` (servicio de `/media/` en desarrollo).

### Cómo probar el CRUD

1. Entrar en el índice y abrir cualquiera de los seis enlaces de «CRUD de seis modelos».
2. **Crear:** pulsar «+ Crear nuevo». Enviar datos inválidos para ver los errores y después datos correctos para ver el mensaje de éxito.
3. **Leer:** pulsar «Búsqueda avanzada», rellenar los tres campos y buscar. Probar también un solo carácter o todo vacío para ver las validaciones.
4. **Actualizar:** pulsar «Editar» en un registro, cambiar los datos y guardar.
5. **Eliminar:** pulsar «Eliminar», confirmar en la página y aceptar el aviso del navegador.

Nota sobre los datos de prueba: en el fixture todos los métodos ya tienen tarjeta y esquema, y todas las sesiones ya tienen registro de ánimo. Como esas relaciones son únicas, para crear una **tarjeta**, un **esquema** o un **registro de ánimo** correctos hay que crear antes un método nuevo (para tarjeta y esquema) o una sesión nueva (para ánimo). Si se elige uno que ya está usado, el formulario muestra el error de validación correspondiente.


---

# Sesiones, autenticación y permisos (Tema 7)

## Puesta en marcha (IMPORTANTE: cargar el fixture)

El fixture `FocoQuest/fixtures/datos_iniciales.json` incluye **los permisos, los grupos de permisos (`Estudiantes` y `Trabajadores`) y los usuarios**. Sin cargarlo, los usuarios registrados no tendrían permisos y la aplicación no funcionaría (el registro avisa con un error si faltan los grupos).

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata datos_iniciales
python manage.py runserver
```

> Si ya tenías una base de datos de la tarea anterior, bórrala (`db.sqlite3`) antes de migrar: el modelo de usuario ha cambiado (`AUTH_USER_MODEL`) y las migraciones se han regenerado desde cero.

Usuarios del fixture (todos con la contraseña **`FocoQuest2026!`**):

| Usuario | Tipo | Grupo |
|---|---|---|
| `admin`, `admin2` | Administrador (superusuario, entra también en `/admin/`) | — (tiene todos los permisos) |
| `estudiante1` … `estudiante10` | Estudiante | `Estudiantes` |
| `trabajador1` … `trabajador10` | Trabajador | `Trabajadores` |

## Tipos de usuario y a qué funcionalidad accede cada uno

El modelo `Usuario` (`FocoQuest/models.py`) hereda de `AbstractUser` y añade el campo `rol` (administrador, estudiante o trabajador). Cada rol tiene su propio perfil enlazado con un `OneToOne` (`Estudiante`, `Trabajador`, `Administrador`). Lo que puede hacer cada usuario **no depende del campo `rol`, sino de los permisos de su grupo**.

| Funcionalidad | Estudiante (`Estudiantes`) | Trabajador (`Trabajadores`) | Administrador |
|---|:---:|:---:|:---:|
| Registrarse (con login automático) | ✅ | ✅ | ❌ (se crea con `createsuperuser` o en `/admin/`) |
| Iniciar / cerrar sesión, reiniciar contraseña | ✅ | ✅ | ✅ |
| URL 1 · Temarios de un estudiante | ✅ solo los **suyos** | ❌ | ✅ |
| URL 2, 3 y 5 · Psicólogos (especialidad, modalidad y precio, estadísticas) | ✅ | ✅ | ✅ |
| URL 4, 6, 7 y 8 · Estudiantes (destacados, ranking, exámenes, sin logros) | ✅ | ❌ | ✅ |
| URL 9 · Estudiantes con un logro | ✅ | ❌ | ✅ |
| URL 10 · Trabajadores y sus psicólogos favoritos | ❌ | ✅ solo **él mismo** | ✅ todos |
| CRUD de Temarios, Sesiones, Ánimo, Métodos, Tarjetas y Esquemas (crear, buscar, editar, eliminar) | ✅ solo sobre sus **propios** registros | ❌ | ✅ todos |
| Mis psicólogos favoritos (añadir y quitar) | ✅ | ✅ | ❌ (no tiene perfil) |
| Panel `/admin/` | ❌ | ❌ | ✅ |

Permisos de cada grupo (se cargan con el fixture):

* **Estudiantes:** `add/change/delete/view` de `temario`, `sesionestudio`, `registroanimo`, `metodoestudio`, `tarjeta` y `esquema`; y `view` de `estudiante`, `mascota`, `logro`, `obtencionlogro`, `psicologo` y `especialidad`.
* **Trabajadores:** `view` de `psicologo`, `especialidad` y `trabajador`.

Páginas **públicas**: índice, login, registro, reinicio de contraseña y las páginas de prueba de errores 400/403/500. Todas las demás vistas exigen estar logueado y tener el permiso concreto.

## Cómo se ha resuelto cada punto

| Requisito | Dónde y cómo |
|---|---|
| **Dos tipos de usuario (sin contar admin)** | `Usuario.rol` + perfiles `Estudiante` y `Trabajador` (`models.py`); grupos `Estudiantes` y `Trabajadores` en el fixture. |
| **Permisos y login en cada vista** | Decorador `@acceso('FocoQuest.<permiso>')` (`utils.py`) = `@login_required` + `@permission_required(..., raise_exception=True)`. Anónimo → redirige al login; logueado sin permiso → página 403 personalizada. Además cada registro se filtra por propietario (`filtrar_por_usuario`). |
| **Permisos y login en cada template** | `{% if user.is_authenticated %}` y `{% if perms.FocoQuest.view_x %}` en el menú, el índice, las 10 plantillas de consultas, las de CRUD (`permiso in perms`, botones Crear/Editar/Eliminar) y el parcial `parciales/sin_permiso.html`. |
| **4+ variables en la sesión, en la cabecera y borradas al salir** | `signals.py`: al iniciar sesión (`user_logged_in`) guarda `usuario_nombre`, `usuario_rol`, `usuario_grupo`, `usuario_resumen` y `fecha_login`; se muestran en `estructura/sesion.html` (`{{ request.session.usuario_nombre }}`…) incluido en `base.html`, es decir, en **todas** las páginas. Al cerrar sesión (`user_logged_out`) se borran. |
| **Registro de los tipos de usuario con validaciones** | `RegistroForm` (`forms.py`) y vista `registrar_usuario`. Validaciones: correo único, fecha de nacimiento en el pasado, **edad mínima según el tipo** (estudiante 16, trabajador 18), objetivo obligatorio y distinto según el tipo, contraseñas (validadores de Django). **Valores distintos por tipo:** el estudiante se crea con nivel 1, 0 XP y una mascota (huevo) en el grupo `Estudiantes`; el trabajador solo con su objetivo profesional en el grupo `Trabajadores`. Tras registrarse se hace login automático. |
| **Login y logout** | `path('accounts/', include('django.contrib.auth.urls'))` en `mysite/urls.py`, plantilla `registration/login.html` y botón «Desconectarse» (formulario POST con `csrf_token`) en el menú. `LOGIN_REDIRECT_URL` y `LOGOUT_REDIRECT_URL` apuntan al índice. |
| **Select ManyToOne / ManyToMany que varía según el usuario** | ManyToOne: en los formularios de crear/editar/buscar, los select de `temario`, `sesion` y `metodo` solo ofrecen los del estudiante logueado (`UsuarioRequestMixin.restricciones`, formularios que reciben `request`). ManyToMany: en «Mis favoritos» el select de psicólogos excluye los que ya son favoritos del usuario (`FavoritoForm`). |
| **El usuario que crea el registro, desde la sesión** | Los seis modelos del CRUD heredan de `CreadoPorUsuario` (campo `creado_por`). `CreadoPorMixin.save()` lo rellena con `request.user`. En `Temario`, el `estudiante` se toma de `request.user.estudiante` (el campo ni se muestra al estudiante; el administrador sí elige). |
| **Búsqueda filtrada por el usuario logueado** | `_crud_buscar` aplica `_propios(request, queryset)` antes de los filtros: el estudiante solo busca entre sus registros (y en la búsqueda de temarios desaparece el select de estudiante). |
| **Reinicio de contraseña** | URLs `accounts/password_reset/`, `.../done/`, `.../reset/<uid>/<token>/` y `.../reset/done/` de Django, con plantillas propias en `templates/registration/`. Enlace «¿Has olvidado tu contraseña?» en el login. |

## Reinicio de contraseña sin enviar emails (cómo obtener el enlace)

En local no hay servidor de correo. En `mysite/settings.py` se usa el **backend de consola** (`MAILERS` → `django.core.mail.backends.console.EmailBackend`; en Django 6.1 sustituye a `EMAIL_BACKEND`), que en lugar de enviar el email lo **imprime en la terminal donde corre `runserver`**:

1. Ir a `/accounts/login/` → «¿Has olvidado tu contraseña?» (o `/accounts/password_reset/`).
2. Escribir el correo de un usuario, por ejemplo `estudiante1@focoquest.test`.
3. En la terminal aparece el email completo con un enlace tipo `http://127.0.0.1:8000/accounts/reset/MQ/cx1abc-.../`. Ojo: Django codifica el correo y puede partir el enlace en dos líneas con un `=` al final de la primera; al copiarlo hay que unir las dos líneas y **quitar ese `=`**.
4. Abrir ese enlace en el navegador, elegir la nueva contraseña y volver a iniciar sesión.

(Solo reciben el email los usuarios activos con ese correo; el enlace caduca y solo sirve una vez.)

## Pruebas automáticas

`FocoQuest/tests.py` (30 pruebas) carga el fixture y comprueba: grupos y permisos, acceso de anónimos/estudiantes/trabajadores/administrador, variables de sesión (creación y borrado al salir), registro y sus validaciones, CRUD limitado al propietario, usuario creador, selects filtrados, favoritos y el flujo completo de reinicio de contraseña.

```bash
python manage.py test FocoQuest
```

