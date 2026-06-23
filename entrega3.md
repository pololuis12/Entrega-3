# Entrega 3 — Integración Completa: Docker, Jenkins, Travis CI y Codeship

## Repositorio

El proyecto se encuentra disponible en el siguiente repositorio:
**https://github.com/pololuis12/Entrega-3**

---

## 1. Objetivo General

Integrar el sistema de reservas de salas desarrollado en la Entrega 2 con tres plataformas adicionales de integración y despliegue continuo (Jenkins, Travis CI y Codeship), consolidando así un ciclo completo de CI/CD que valida automáticamente la correcta construcción, despliegue y funcionamiento de la aplicación ante cualquier cambio en el código fuente.

---

## 2. Arquitectura de CI/CD

La plataforma cuenta con **cuatro pipelines de CI/CD activos** que operan de forma independiente sobre el mismo código base:

```
Repositorio GitHub (rama main)
           │
           ├──▶ GitHub Actions (.github/workflows/ci.yml)
           │     └── Pruebas HTTP en ubuntu-latest
           │
           ├──▶ Jenkins (Jenkinsfile)
           │     └── Pipeline declarativo: build → deploy → test → teardown
           │
           ├──▶ Travis CI (.travis.yml)
           │     └── Entorno minimal con Docker service
           │
           └──▶ Codeship Pro (codeship-services.yml + codeship-steps.yml)
                 └── Verificación de importaciones, modelos y lógica de negocio
```

### Archivos de configuración por plataforma

| Plataforma | Archivo(s) | Tipo de prueba |
|------------|-----------|----------------|
| GitHub Actions | `.github/workflows/ci.yml` | HTTP 200/302 |
| Jenkins | `Jenkinsfile` | HTTP 200/302 en 3 endpoints |
| Travis CI | `.travis.yml` | HTTP 200/302 con docker service |
| Codeship Pro | `codeship-services.yml` + `codeship-steps.yml` | Importaciones, modelos, lógica de traslape |

---

## 3. Descripción de Cada Integración

### 3.1 GitHub Actions

Pipeline disparado automáticamente ante cada `push` o `pull request` a `main`. Ejecuta los contenedores Docker mediante `docker compose up -d --build`, espera hasta 90 segundos a que el servicio esté disponible y verifica tres endpoints: `GET /login` (200), `GET /dashboard` sin sesión (302) y `GET /salas` sin sesión (302). En caso de fallo, vuelca los logs de Docker automáticamente.

### 3.2 Jenkins

Pipeline declarativo con cinco etapas secuenciales:

1. **Checkout** — clona el repositorio desde SCM.
2. **Build** — construye las imágenes con `docker compose build --no-cache`.
3. **Deploy** — levanta los contenedores con `docker compose up -d`.
4. **Esperar disponibilidad** — bucle de reintentos (máx. 90s) con `curl` hasta que `/login` responde.
5. **Tests HTTP** — valida los tres endpoints críticos (`/login`, `/dashboard`, `/salas`).

El bloque `post` garantiza que los contenedores se detengan siempre (`docker compose down -v`), incluso en caso de fallo, y vuelca los logs si alguna etapa falla.

### 3.3 Travis CI

Configuración minimalista que aprovecha el servicio Docker nativo de Travis CI. Utiliza `language: minimal` para evitar la instalación de runtimes innecesarios. Las fases del ciclo son:

- `install`: construye y levanta los contenedores.
- `before_script`: espera activa de hasta 90 segundos.
- `script`: tres verificaciones HTTP independientes.
- `after_script`: `docker compose down -v` para liberar recursos.

### 3.4 Codeship Pro

Codeship Pro utiliza dos archivos de configuración Docker-nativos:

- **`codeship-services.yml`**: define los servicios `web` (Flask) y `db` (PostgreSQL), equivalente a un `docker-compose.yml` para el entorno CI.
- **`codeship-steps.yml`**: define cuatro pasos ejecutados dentro del contenedor `web`:
  1. Verificación de dependencias (`pip check`).
  2. Verificación de importaciones y arranque de la aplicación.
  3. Verificación de la creación de tablas en base de datos.
  4. Verificación de la lógica de negocio anti-traslape.

---

## 4. Historial de Cambios

### Entrega 1 → Entrega 2

| Dimensión | Entrega 1 | Entrega 2 |
|-----------|-----------|-----------|
| Aplicación | Flask con 1 ruta, contador de visitas | Sistema de reservas con auth, CRUD completo y roles |
| Base de datos | Redis (en memoria, volátil) | PostgreSQL 15 (persistente, con volumen Docker) |
| Autenticación | Sin autenticación | Flask-Login con roles `admin` / `usuario` |
| Arquitectura del código | Monolítico (1 archivo) | Factory pattern + Blueprints por dominio |
| Healthcheck | No configurado | `pg_isready` con condición `service_healthy` |
| Pipeline CI | `docker compose ps` únicamente | Espera activa + verificaciones HTTP reales |
| Seguridad | `debug=True` en producción | Sin debug, passwords hasheados con Werkzeug |
| Versión de action | `checkout@v3` | `checkout@v4` |

### Entrega 2 → Entrega 3

| Dimensión | Entrega 2 | Entrega 3 |
|-----------|-----------|-----------|
| Plataformas CI/CD | GitHub Actions únicamente | GitHub Actions + Jenkins + Travis CI + Codeship Pro |
| Cobertura de pruebas CI | 2 endpoints HTTP | 3 endpoints HTTP + pruebas de lógica de negocio |
| Decorador `admin_required` | Duplicado en `salas.py` y `admin.py` | Centralizado en `routes/utils.py` |
| `datetime.utcnow()` | Deprecado (Python 3.12+) | Reemplazado por `datetime.now(timezone.utc)` |
| Validación de `id_sala` | `int()` sin verificar existencia | Validación de tipo + consulta de existencia en BD |

---

## 5. Guía de Solución de Problemas

### 5.1 La aplicación no arranca (contenedor `web` en estado `Exit`)

**Síntoma:** `docker compose ps` muestra el contenedor `web` con estado `Exit 1` o `Restarting`.

**Causa más común:** El contenedor `web` intentó conectarse a PostgreSQL antes de que estuviera listo.

**Solución:**
```bash
# Ver los logs del contenedor web
docker compose logs web

# Verificar que el healthcheck del contenedor db pasa
docker compose ps db
# Debe mostrar: (healthy)

# Si el healthcheck falla, reiniciar solo la base de datos
docker compose restart db

# Esperar que pase a healthy y volver a levantar web
docker compose up -d web
```

**Prevención:** El `docker-compose.yml` ya incluye `depends_on: db: condition: service_healthy`. Si el problema persiste, aumentar `retries` en el healthcheck de `db`.

---

### 5.2 Error `FATAL: database "reservas" does not exist`

**Síntoma:** Los logs del contenedor `web` muestran el error al intentar conectarse.

**Causa:** El volumen `postgres_data` contiene datos de una ejecución anterior con configuración diferente, o la base de datos no se creó correctamente.

**Solución:**
```bash
# Detener contenedores y eliminar el volumen
docker compose down -v

# Volver a levantar (recrea el volumen desde cero)
docker compose up -d --build
```

---

### 5.3 El pipeline de Jenkins falla en la etapa "Esperar disponibilidad"

**Síntoma:** El bucle de reintentos agota los 30 intentos (90 segundos) sin recibir respuesta.

**Causas posibles:**
- El agente Jenkins no tiene acceso a `localhost:5000` (entornos con red aislada).
- La imagen tarda más de 90 segundos en construirse en ese agente.

**Solución:**
```groovy
// En el Jenkinsfile, aumentar los intentos si la construcción es lenta
for i in $(seq 1 60); do   // 180 segundos
```

Para redes aisladas, usar el nombre del servicio Docker en lugar de `localhost`:
```bash
# Obtener la IP del contenedor web
docker inspect entrega3-web-1 --format '{{.NetworkSettings.Networks.entrega3_default.IPAddress}}'
```

---

### 5.4 Travis CI: `docker compose: command not found`

**Síntoma:** El paso `install` falla con error de comando no encontrado.

**Causa:** Algunas imágenes de Travis CI tienen `docker-compose` (v1) pero no `docker compose` (v2 plugin).

**Solución:** Agregar en `.travis.yml`:
```yaml
before_install:
  - sudo apt-get update -qq
  - sudo apt-get install -y docker-compose-plugin
```

---

### 5.5 Codeship: el paso `verificar-modelos` falla por timeout de conexión a BD

**Síntoma:** El paso que llama a `db.create_all()` lanza `OperationalError: could not connect to server`.

**Causa:** El contenedor `db` aún no está listo cuando se ejecuta el paso.

**Solución:** Agregar un paso previo de espera en `codeship-steps.yml`:
```yaml
- name: esperar-bd
  service: web
  command: >
    sh -c "until pg_isready -h db -U postgres; do sleep 2; done; echo 'BD lista'"
```

---

### 5.6 Conflictos de horario al crear reservas

**Síntoma:** El sistema rechaza una reserva aunque visualmente no hay conflicto.

**Causa:** La condición de traslape cubre el caso de reservas contiguas si los rangos son `[inicio, fin]` en lugar de `[inicio, fin)`.

**Verificación:** La lógica implementada usa la condición estricta:
```python
Reserva.fecha_inicio < fecha_fin  # La reserva existente empieza ANTES de que la nueva termine
Reserva.fecha_fin   > fecha_inicio  # La reserva existente termina DESPUÉS de que la nueva empiece
```

Esto permite reservas contiguas (ej: 10:00–11:00 y 11:00–12:00 son válidas). Si el sistema rechaza estas, verificar que `fecha_inicio` y `fecha_fin` tengan el formato correcto `YYYY-MM-DDTHH:MM`.

---

## 6. Responsabilidades

| Área | Responsable | Alcance |
|------|-------------|---------|
| Desarrollo de la aplicación | Luis Polo | Código Python/Flask, modelos, rutas, templates |
| Configuración Docker | Luis Polo | Dockerfile, docker-compose.yml, healthchecks |
| Pipeline GitHub Actions | Luis Polo | `.github/workflows/ci.yml` |
| Pipeline Jenkins | Luis Polo | `Jenkinsfile` (declarativo) |
| Pipeline Travis CI | Luis Polo | `.travis.yml` |
| Pipeline Codeship Pro | Luis Polo | `codeship-services.yml`, `codeship-steps.yml` |
| Documentación técnica | Luis Polo | `entrega3.md`, historial de cambios, troubleshooting |

**Criterios de responsabilidad aplicados:**

- **Propietario del pipeline:** quien define y mantiene el archivo de configuración de CI/CD es responsable de que el pipeline esté verde ante cada `push` a `main`.
- **Propietario del código:** quien introduce un cambio en el código fuente es responsable de verificar que los cuatro pipelines pasen antes de hacer merge.
- **Gestión de secretos:** las credenciales de producción (SECRET_KEY, contraseñas de BD) nunca deben estar hardcodeadas; deben inyectarse como variables de entorno desde el panel de configuración de cada plataforma CI/CD.

---

## 7. Opiniones sobre las Herramientas

### 7.1 GitHub Actions

**Opinión positiva.** Es la plataforma más integrada con el repositorio: no requiere infraestructura propia, la configuración vive en el mismo repositorio y el feedback llega directamente en cada pull request. El soporte nativo para Docker y la disponibilidad de runners `ubuntu-latest` gratuitos la hacen ideal como plataforma principal de CI para proyectos de este tamaño. La única limitación es el límite de minutos gratuitos en repositorios privados.

### 7.2 Jenkins

**Opinión mixta.** Jenkins ofrece la mayor flexibilidad y personalización de las cuatro plataformas: es posible configurar agentes con hardware específico, integrar con sistemas internos y construir pipelines de gran complejidad. Sin embargo, requiere mantener infraestructura propia (un servidor Jenkins con Docker instalado), lo que introduce una carga operativa significativa. El `Jenkinsfile` declarativo resulta limpio y legible, pero la curva de aprendizaje de la administración del servidor es elevada para proyectos pequeños. Es más adecuado para entornos empresariales con equipos de DevOps dedicados.

### 7.3 Travis CI

**Opinión positiva con reservas.** Travis CI fue pionero en la integración continua basada en archivos `.yml` en el repositorio y su configuración es extremadamente sencilla. La integración con GitHub es directa y el entorno `minimal` con servicio Docker funciona bien para pipelines de contenedores. La reserva principal es que desde 2021 eliminó el tier gratuito para repositorios de código abierto, lo que limita su adopción en proyectos académicos o personales. Para uso en producción con presupuesto, sigue siendo una opción sólida.

### 7.4 Codeship Pro

**Opinión positiva para equipos.** Codeship Pro con su enfoque Docker-nativo (`codeship-services.yml` + `codeship-steps.yml`) resulta en una configuración muy cercana a `docker-compose`, lo que facilita la comprensión para equipos ya familiarizados con contenedores. La separación entre servicios y pasos es conceptualmente clara. Sin embargo, el modelo de precios orientado a equipos y la menor comunidad en comparación con GitHub Actions o Jenkins hacen que su adopción individual sea difícil de justificar. Es más adecuado para startups o empresas medianas que buscan una plataforma CI/CD gestionada con soporte Docker de primera clase.

### 7.5 Comparativa general

| Criterio | GitHub Actions | Jenkins | Travis CI | Codeship Pro |
|----------|----------------|---------|-----------|--------------|
| Facilidad de configuración | Alta | Baja | Alta | Media |
| Infraestructura propia | No | Sí | No | No |
| Costo para proyectos pequeños | Gratuito | Gratuito (autohosted) | De pago | De pago |
| Flexibilidad | Alta | Muy alta | Media | Alta |
| Integración con GitHub | Nativa | Plugin | Nativa | Nativa |
| Soporte Docker | Nativo | Con plugin | Nativo | Nativo (core) |
| Curva de aprendizaje | Baja | Alta | Baja | Media |

---

## 8. Despliegue en Producción (Render)

### URL de producción

```
https://reservas-salas.onrender.com
```

> La URL exacta la asigna Render al crear el servicio. Si el nombre `reservas-salas` ya está tomado, Render añade un sufijo único (ej. `reservas-salas-ab12`). Verificar la URL final en el dashboard de Render → servicio → pestaña **Settings** → **URL**.

### Credenciales de acceso demo

| Rol | Email | Contraseña |
|-----|-------|-----------|
| Administrador | admin@reservas.com | admin123 |
| Usuario regular | usuario@reservas.com | usuario123 |

---

### Paso 1 — Subir el código a GitHub

```bash
cd Entrega3
git init
git add .
git commit -m "feat: Entrega 3 - integración completa CI/CD + producción Render"
git branch -M main
git remote add origin https://github.com/pololuis12/Entrega-3.git
git push -u origin main
```

---

### Paso 2 — Desplegar en Render con un clic (Blueprint)

1. Ir a **https://render.com** e iniciar sesión con GitHub.
2. En el dashboard, hacer clic en **New → Blueprint**.
3. Seleccionar el repositorio `pololuis12/Entrega-3`.
4. Render detectará automáticamente el archivo `render.yaml` y creará:
   - Un **Web Service** (`reservas-salas`) usando el `Dockerfile`
   - Una **Base de datos PostgreSQL** (`reservas-db`) en el mismo plan gratuito
5. Hacer clic en **Apply** para confirmar el despliegue.
6. Esperar ~3 minutos mientras Render construye la imagen y arranca los contenedores.
7. La URL de producción aparecerá en la parte superior del servicio:
   ```
   https://reservas-salas.onrender.com
   ```

---

### Paso 3 — Obtener el Deploy Hook de Render

Para que los pipelines CI/CD disparen el redeploy automático:

1. En Render, ir al servicio `reservas-salas` → **Settings** → sección **Deploy Hook**.
2. Copiar la URL del hook (formato: `https://api.render.com/deploy/srv-XXXX?key=YYYY`).

---

### Paso 4 — Configurar el secreto `RENDER_DEPLOY_HOOK` en cada plataforma

#### GitHub Actions
1. Ir al repositorio en GitHub → **Settings → Secrets and variables → Actions**.
2. Crear secreto `RENDER_DEPLOY_HOOK` con la URL copiada.
3. Desde este momento, cada `push` a `main` ejecuta los tests y, si pasan, dispara el deploy en Render.

#### Travis CI
1. Ir a **travis-ci.com** → el repositorio → **More options → Settings**.
2. En **Environment Variables**, agregar `RENDER_DEPLOY_HOOK` con la URL (marcar como **secret**).
3. Activar el repositorio si aún no está activo.

#### Codeship
1. Ir a **app.codeship.com** → el proyecto → **Project Settings → Environment**.
2. Agregar la variable `RENDER_DEPLOY_HOOK` con la URL del hook.
3. El paso `deploy-render` en `codeship-steps.yml` se ejecuta solo en la rama `main`.

#### Jenkins
1. Abrir Jenkins → **Manage Jenkins → Credentials → System → Global credentials**.
2. Agregar una credencial de tipo **Secret text** con ID `RENDER_DEPLOY_HOOK` y el valor de la URL.
3. El `Jenkinsfile` la inyecta automáticamente en el stage **Deploy a Render**.

---

### Paso 5 — Levantar Jenkins localmente (opcional)

El directorio `jenkins-setup/` contiene un `docker-compose.yml` listo para usar:

```bash
cd jenkins-setup
docker compose up -d

# Acceder a Jenkins
# http://localhost:8080

# Obtener la contraseña inicial de administrador
docker compose exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Una vez en Jenkins:
1. Instalar los plugins sugeridos + **Docker Pipeline**.
2. Crear un nuevo pipeline de tipo **Pipeline from SCM**.
3. Configurar el repositorio `https://github.com/pololuis12/Entrega-3.git`, rama `main`.
4. Jenkins detectará el `Jenkinsfile` automáticamente.
5. Agregar la credencial `RENDER_DEPLOY_HOOK` como se indicó en el Paso 4.

---

### Flujo completo de CI/CD en producción

```
Developer hace git push a main
            │
            ├──▶ GitHub Actions  ──── Tests ──── Deploy Hook ──▶ Render ──▶ https://reservas-salas.onrender.com
            │
            ├──▶ Travis CI       ──── Tests ──── Deploy Hook ──▶ Render ──▶ (mismo servicio)
            │
            ├──▶ Jenkins         ──── Tests ──── Deploy Hook ──▶ Render ──▶ (mismo servicio)
            │
            └──▶ Codeship Pro    ──── Tests ──── Deploy Hook ──▶ Render ──▶ (mismo servicio)
```

Todos los pipelines apuntan al mismo Deploy Hook. Render gestiona las solicitudes concurrentes y ejecuta un único redeploy de la imagen más reciente.

---

### Resumen de archivos de producción

| Archivo | Propósito |
|---------|-----------|
| `wsgi.py` | Punto de entrada WSGI para Gunicorn |
| `Dockerfile` | Usa Gunicorn (`--bind 0.0.0.0:${PORT:-5000} --workers 2`) |
| `render.yaml` | Blueprint de Render: crea web service + PostgreSQL automáticamente |
| `Jenkinsfile` | Pipeline Jenkins con stage de deploy a Render |
| `.travis.yml` | Pipeline Travis CI con provider `script` para deploy |
| `codeship-steps.yml` | Pasos Codeship con step de deploy en rama `main` |
| `.github/workflows/ci.yml` | Job `deploy` separado, solo ejecuta en `push` a `main` |
| `jenkins-setup/docker-compose.yml` | Jenkins local con acceso al socket Docker |

---

## 9. Instrucciones de Despliegue Local

```bash
# Clonar el repositorio
git clone https://github.com/pololuis12/Entrega-3.git
cd Entrega-3

# Construir y levantar los contenedores
docker compose up --build -d

# Acceder a la aplicación
# http://localhost:5000

# Detener la aplicación
docker compose down -v
```

---

## 10. Conclusión

La Entrega 3 integra la plataforma de reservas de salas con cuatro sistemas de CI/CD — GitHub Actions, Jenkins, Travis CI y Codeship Pro — y la despliega en producción en Render mediante un pipeline totalmente automatizado. Cada push a `main` dispara los cuatro pipelines en paralelo; una vez que los tests pasan, el Deploy Hook de Render redespliega la versión más reciente automáticamente, garantizando que la URL de producción siempre refleje el estado validado del código. Se documenta el historial completo de cambios entre las tres entregas, una guía de solución de problemas, las responsabilidades de cada componente y una evaluación comparativa de las herramientas utilizadas.
