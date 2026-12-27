# Activos Fijos - Sistema de Inventario de Activos Fijos

Sistema web para la gestion e inventario de activos fijos de una organizacion. Permite registrar, buscar, filtrar y gestionar activos con codigos unicos, generacion de codigos de barras, etiquetas imprimibles, historial de movimientos y reportes en CSV/PDF.

## Caracteristicas

### Gestion de Activos
- Alta, baja, edicion y consulta de activos
- Codigo unico auto-generado (FA-XXXXXXXX)
- Codigos MSP y Nacional opcionales
- Estados: Activo, En Mantenimiento, Dado de Baja, Robado/Perdida
- Asignacion a categorias y ubicaciones
- Campo de color personalizado
- Paginacion configurable (25/50/100 por pagina)
- Busqueda en tiempo real por codigo, MSP, nacional o descripcion
- Filtros por categoria, ubicacion y estado

### Codigos de Barras y Etiquetas
- Generacion automatica de codigos de barras Code128
- Etiquetas imprimibles con codigo, descripcion, categoria y ubicacion
- Descarga de imagenes PNG

### Historial de Movimientos
- Registro automatico al cambiar la ubicacion de un activo
- Vista del historial completo con filtros por activo
- Registro de usuario que realiza el movimiento y notas

### Importacion y Exportacion
- Importacion masiva desde archivos CSV (con plantilla de descarga)
- Exportacion a CSV
- Exportacion a PDF con formato profesional (landscape A4)
- Auto-creacion de categorias y ubicaciones durante la importacion

### Gestion de Categorias y Ubicaciones
- CRUD completo para categorias y ubicaciones
- Proteccion contra eliminacion si tienen activos asignados

### Gestion de Usuarios
- Dos roles: Administrador y Usuario
- Creacion, edicion y eliminacion de usuarios (solo admin)
- Cambio de contrasena con validacion
- Proteccion contra auto-eliminacion

### Respaldos y Restauracion
- Descarga de la base de datos actual
- Guardado de respaldos en el servidor con timestamp
- Descarga y eliminacion de respaldos guardados
- Restauracion desde archivo .db (crea respaldo automatico previo)
- Visualizacion de todos los respaldos con fecha y tamano

### Notificaciones y Confirmaciones
- Toasts SweetAlert2 para mensajes flash (success, danger, warning, info)
- Dialogos de confirmacion SweetAlert2 para acciones de eliminacion
- Posicion superior derecha, auto-ocultar a 3 segundos

### Interfaz de Usuario
- Diseno responsive con Tailwind CSS v3
- Barra de navegacion inferior y controles tactiles en telefonos
- Instalable como aplicacion (PWA); requiere HTTPS, salvo en `localhost`
- Aviso sin conexion: consultar y guardar datos requiere red
- Navegacion intuitiva con barra lateral
- Favicon personalizado (icono de edificio)

## Tecnologias

| Componente | Tecnologia |
|------------|------------|
| Backend | Python 3.12, Flask 3.1.1 |
| ORM | Flask-SQLAlchemy (SQLAlchemy) |
| Base de datos | SQLite |
| Autenticacion | Flask-Login |
| Formularios | Flask-WTF (CSRF habilitado) |
| Frontend | Jinja2, Tailwind CSS v3 |
| Notificaciones | SweetAlert2 |
| Codigos de barras | python-barcode |
| Generacion de imagenes | Pillow, CairoSVG |
| Reportes PDF | ReportLab |
| Contenedores | Docker, Docker Compose |

## Inicio Rapido (Docker Compose)

### Prerequisitos
- Docker instalado
- Docker Compose instalado

### Pasos

1. **Clonar el repositorio**
```bash
git clone <url-del-repositorio>
cd fixedassests
```

2. **Crear el archivo `.env`**
```bash
cat > .env << EOF
SECRET_KEY=$(openssl rand -hex 32)
DATABASE_URL=sqlite:////app/instance/fixedassets.db
EOF
```

3. **Construir y ejecutar**
```bash
docker compose up -d --build
```

4. **Acceder al sistema**
```
http://localhost:5000
```

5. **Detener el servicio**
```bash
docker compose down
```

### Credenciales por Defecto

| Usuario | Contrasena | Rol |
|---------|------------|-----|
| `admin` | `admin123` | Administrador |
| `user` | `user123` | Usuario |

> **IMPORTANTE:** Cambie las contrasenas despues del primer inicio de sesion.

## Desarrollo Local

### Prerequisitos
- Python 3.12+
- Node.js 20+ (para compilar Tailwind CSS)

### Configuracion

1. **Entorno virtual de Python**
```bash
cd fixedassests
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

2. **Instalar dependencias de Python**
```bash
pip install -r requirements.txt
```

3. **Instalar dependencias de Node.js**
```bash
npm install
```

4. **Compilar CSS de Tailwind**
```bash
# Produccion (minificado)
npm run build

# Desarrollo (watch mode)
npm run dev
```

5. **Crear archivo `.env`**
```bash
SECRET_KEY=tu-clave-secreta-aqui
```

6. **Inicializar la base de datos con datos de ejemplo**
```bash
python seed.py
```

7. **Ejecutar la aplicacion**
```bash
python run.py
```

La aplicacion estara disponible en `http://localhost:5000`.

## Estructura del Proyecto

```
fixedassests/
├── app/
│   ├── __init__.py              # Fabrica de la aplicacion Flask
│   ├── models.py                # Modelos: User, Category, Location, Asset, AssetMovement
│   ├── routes/
│   │   ├── auth.py              # Autenticacion y gestion de usuarios
│   │   ├── assets.py            # CRUD de activos, exportacion, importacion
│   │   ├── categories.py        # CRUD de categorias
│   │   ├── locations.py         # CRUD de ubicaciones
│   │   └── admin.py             # Respaldos y restauracion
│   ├── utils/
│   │   ├── barcode.py           # Generacion de codigos de barras y etiquetas
│   │   ├── decorators.py        # Decorador @admin_required
│   │   ├── export.py            # Exportacion CSV y PDF
│   │   └── importer.py          # Importacion desde CSV
│   ├── static/
│   │   ├── css/
│   │   │   ├── input.css        # Fuente de Tailwind CSS
│   │   │   └── output.css       # CSS compilado (generado)
│   │   └── favicon.svg          # Icono de la aplicacion
│   └── templates/
│       ├── base.html            # Plantilla base con navegacion
│       ├── admin/
│       │   └── backup_restore.html
│       ├── assets/
│       │   ├── detail.html
│       │   ├── form.html
│       │   ├── import.html
│       │   ├── list.html        # Con paginacion
│       │   └── movements.html
│       ├── auth/
│       │   ├── login.html
│       │   ├── profile.html
│       │   ├── user_form.html
│       │   └── users.html
│       ├── categories/
│       │   ├── form.html
│       │   └── list.html
│       └── locations/
│           ├── form.html
│           └── list.html
├── instance/                    # Base de datos y respaldos (gitignored)
├── config.py                    # Configuracion de la aplicacion
├── run.py                       # Punto de entrada
├── seed.py                      # Datos iniciales de ejemplo
├── requirements.txt             # Dependencias de Python
├── package.json                 # Dependencias de Node.js (Tailwind)
├── tailwind.config.js           # Configuracion de Tailwind CSS
├── postcss.config.js            # Configuracion de PostCSS
├── Dockerfile                   # Multi-stage build (Node + Python)
├── docker-compose.yml           # Orquestacion con Docker
├── .env                         # Variables de entorno (gitignored)
└── .gitignore
```

## Variables de Entorno

| Variable | Descripcion | Valor por defecto |
|----------|-------------|-------------------|
| `SECRET_KEY` | Clave secreta para sesiones Flask | `dev-secret-key-change-in-production` |
| `DATABASE_URL` | URL de conexion a la base de datos | `instance/fixedassets.db` (use una ruta absoluta si la cambia) |

## API de Rutas

### Autenticacion
| Ruta | Metodo | Descripcion |
|------|--------|-------------|
| `/login` | GET, POST | Iniciar sesion |
| `/logout` | GET | Cerrar sesion |
| `/profile` | GET, POST | Cambiar contrasena |

### Activos
| Ruta | Metodo | Descripcion |
|------|--------|-------------|
| `/` | GET | Listar activos con busqueda, filtros y paginacion |
| `/create` | GET, POST | Crear activo |
| `/<id>` | GET | Ver detalle del activo |
| `/<id>/edit` | GET, POST | Editar activo |
| `/<id>/delete` | POST | Eliminar activo (admin) |
| `/<id>/barcode` | GET | Descargar codigo de barras PNG |
| `/<id>/print-label` | GET | Descargar etiqueta PNG |
| `/export/csv` | GET | Exportar a CSV |
| `/export/pdf` | GET | Exportar a PDF |
| `/movements` | GET | Historial de movimientos |
| `/import` | GET, POST | Importar desde CSV (admin) |
| `/import/template` | GET | Descargar plantilla CSV (admin) |

### Categorias y Ubicaciones
| Ruta | Metodo | Descripcion |
|------|--------|-------------|
| `/categories` | GET | Listar categorias (admin) |
| `/categories/create` | GET, POST | Crear categoria (admin) |
| `/categories/<id>/edit` | GET, POST | Editar categoria (admin) |
| `/categories/<id>/delete` | POST | Eliminar categoria (admin) |
| `/locations` | GET | Listar ubicaciones (admin) |
| `/locations/create` | GET, POST | Crear ubicacion (admin) |
| `/locations/<id>/edit` | GET, POST | Editar ubicacion (admin) |
| `/locations/<id>/delete` | POST | Eliminar ubicacion (admin) |

### Administracion
| Ruta | Metodo | Descripcion |
|------|--------|-------------|
| `/admin/` | GET | Pagina de respaldos (admin) |
| `/admin/backup` | GET | Descargar base de datos actual (admin) |
| `/admin/backup/save` | GET | Guardar respaldo en servidor (admin) |
| `/admin/backup/download/<archivo>` | GET | Descargar respaldo guardado (admin) |
| `/admin/backup/delete/<archivo>` | POST | Eliminar respaldo guardado (admin) |
| `/admin/restore` | POST | Restaurar desde archivo (admin) |

## Docker Compose (con imagen pre-compilada)

Si solo desea ejecutar la imagen desde Docker Hub sin clonar el repositorio, cree un archivo `docker-compose.yml` con el siguiente contenido:

```yaml
services:
  web:
    image: soportedpss1/fixedassests:latest
    ports:
      - "5000:5000"
    volumes:
      - ./instance:/app/instance
      - ./instance/images:/app/app/static/images
    environment:
      - SECRET_KEY=${SECRET_KEY:-super-secret-key-change-me}
      - DATABASE_URL=sqlite:////app/instance/fixedassets.db
    restart: unless-stopped
```

### Pasos rapidos

1. **Crear el archivo `docker-compose.yml`**
```bash
cat > docker-compose.yml << 'EOF'
services:
  web:
    image: soportedpss1/fixedassests:latest
    ports:
      - "5000:5000"
    volumes:
      - ./instance:/app/instance
      - ./instance/images:/app/app/static/images
    environment:
      - SECRET_KEY=${SECRET_KEY:-super-secret-key-change-me}
      - DATABASE_URL=sqlite:////app/instance/fixedassets.db
    restart: unless-stopped
EOF
```

2. **Crear archivo `.env`**
```bash
echo "SECRET_KEY=$(openssl rand -hex 32)" > .env
```

3. **Ejecutar**
```bash
docker compose up -d
```

4. **Acceder**
```
http://localhost:5000
```

### Credenciales por Defecto

| Usuario | Contrasena | Rol |
|---------|------------|-----|
| `admin` | `admin123` | Administrador |
| `user` | `user123` | Usuario |

> **IMPORTANTE:** Cambie las contrasenas despues del primer inicio de sesion.
