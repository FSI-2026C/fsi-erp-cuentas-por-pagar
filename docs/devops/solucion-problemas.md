# Guía de solución de problemas del entorno local

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Tarea:** [T-07 (#8)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/8)

Recopilación de incidencias frecuentes al configurar y ejecutar el proyecto en desarrollo local sobre Windows y sus acciones correctivas verificadas.

---

## 1. Backend (Django, DRF y PostgreSQL)

### 1.1 Entorno virtual (`backend/.venv`) inexistente o dependencias faltantes

**Síntoma:** `ModuleNotFoundError: No module named 'django'` (o `'rest_framework'`, `'psycopg2'`, `'dotenv'`) o error al ubicar `backend\.venv\Scripts\python.exe`.

**Causa:** Se está invocando el intérprete global de Python en lugar del entorno virtual del backend, o no se instalaron las dependencias de `backend/requirements.txt`.

**Solución:**

```powershell
py -3.12 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Para ejecutar comandos de Django o pruebas sin activar el entorno manualmente, invocar siempre `.\backend\.venv\Scripts\python.exe` (o `..\backend\.venv\Scripts\python.exe` dentro de `backend/`).

---

### 1.2 Archivo `backend/.env` ausente o variables obligatorias sin definir

**Síntoma:** `KeyError: 'SECRET_KEY'`, `KeyError: 'DB_NAME'`, `KeyError: 'DB_USER'` o `KeyError: 'DB_PASSWORD'` al iniciar Django o ejecutar `manage.py`.

**Causa:** `backend/config/settings.py` carga `backend/.env` mediante `load_dotenv` y exige `SECRET_KEY`, `DB_NAME`, `DB_USER` y `DB_PASSWORD` desde `os.environ`.

**Solución:**

1. Copiar `backend/.env.example` hacia `backend/.env`.
2. Asignar una clave local en `SECRET_KEY` y las credenciales reales de PostgreSQL en `DB_NAME=cxp_erp_fsi`, `DB_USER` y `DB_PASSWORD`.
3. Verificar que `backend/.env` no figure para commit (`git status` debe ignorarlo conforme a `.gitignore`).

---

### 1.3 Fallo de conexión a PostgreSQL o estado `503` en `/api/salud/`

**Síntoma:** `django.db.utils.OperationalError` al ejecutar `migrate`, o respuesta HTTP `503` con código `BASE_DATOS_NO_DISPONIBLE` en `GET /api/salud/`.

**Causas frecuentes:**
- El servicio de PostgreSQL está detenido en Windows.
- El puerto configurado en `DB_PORT` (por defecto `5432`) no coincide con la instancia activa.
- La base de datos `cxp_erp_fsi` no fue creada o el usuario indicado en `DB_USER` no tiene permisos sobre ella.

**Solución:**
1. Confirmar que el servicio PostgreSQL esté en ejecución (`pg_isready -h localhost -p 5432`).
2. Comprobar que exista la base `cxp_erp_fsi` con codificación UTF-8:
   ```sql
   CREATE DATABASE cxp_erp_fsi WITH ENCODING 'UTF8';
   ```
3. Revisar `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` y `DB_PASSWORD` en `backend/.env`.

---

### 1.4 Errores de tablas inexistentes o migraciones pendientes

**Síntoma:** `django.db.utils.ProgrammingError: relation "f1t_obligacion" does not exist` o advertencias al validar el esquema.

**Causa:** Las migraciones de `cuentas_por_pagar` no se han aplicado sobre la base de datos local, o se intentó inicializar la base ejecutando únicamente la referencia `database/01_estructura.sql` en lugar de `migrate`.

**Solución:**

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py showmigrations
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

> [!NOTE]
> La estructura de tablas y restricciones se gestiona exclusivamente desde `backend/cuentas_por_pagar/models.py` mediante migraciones de Django (`migrate`).

---

### 1.5 Catálogos vacíos al registrar obligaciones o consultar `/api/catalogos/`

**Síntoma:** Los endpoints `GET /api/catalogos/tipos-comprobante/`, `/api/catalogos/monedas/`, `/api/catalogos/medios-pago/` o `/api/catalogos/bancos/` devuelven listas vacías, o el alta de una obligación rechaza el tipo de comprobante (`"01"`) o la moneda (`"PEN"` / `"USD"`).

**Causa:** La base de datos fue migrada pero aún no se ejecutó el comando de carga inicial de catálogos base.

**Solución:**

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py cargar_catalogos
```

El comando es idempotente y carga las filas ausentes en `f1z_tipo_comprobante`, `f1z_moneda`, `f1z_medio_pago` y `f1z_banco`. Para incluir también los dos proveedores de demostración, añadir `--con-proveedores-demo`.

---

### 1.6 Error de configuración al ejecutar `pytest` desde la raíz del repositorio

**Síntoma:** `django.core.exceptions.ImproperlyConfigured` o `pytest` no detecta `DJANGO_SETTINGS_MODULE`.

**Causa:** El archivo `backend/pytest.ini` define `DJANGO_SETTINGS_MODULE = config.settings` tomando `backend/` como directorio raíz.

**Solución:** Ejecutar `pytest` desde `backend/`:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 2. Frontend (React, Vite y TypeScript)

### 2.1 Carpeta `frontend/node_modules` ausente o desincronizada

**Síntoma:** `'vite' is not recognized as an internal or external command` o fallos de resolución de paquetes al ejecutar `npm run dev`, `tsc --noEmit` o `npm test`.

**Causa:** No se han instalado las dependencias de `frontend/package-lock.json` o la versión instalada de Node.js es inferior a la requerida (`22+`).

**Solución:**

```powershell
cd frontend
node -v
npm ci
```

---

### 2.2 Error de red (`ERROR_RED`) por `VITE_API_URL` incorrecta o servidor apagado

**Síntoma:** La interfaz muestra `"No se pudo conectar con el servidor."` (`ApiError` con código `ERROR_RED` y estado `0`).

**Causa:** `frontend/src/api/http.ts` resuelve la base mediante `import.meta.env.VITE_API_URL ?? "http://localhost:8000/api"`. Puede ocurrir que el backend Django no esté ejecutándose en el puerto `8000`, que `frontend/.env` apunte a otro puerto/ruta, o que se haya editado `frontend/.env` sin reiniciar Vite.

**Solución:**
1. Confirmar que el backend esté activo (`http://localhost:8000/api/salud/`).
2. Verificar `frontend/.env` (plantilla en `frontend/.env.example`: `VITE_API_URL=http://localhost:8000/api`).
3. Reiniciar `npm run dev` después de cualquier cambio en `frontend/.env`, ya que Vite lee las variables `VITE_*` al iniciar.

---

### 2.3 Alcance del proxy `/api` en `frontend/vite.config.ts`

**Síntoma:** Las peticiones a `/api/...` funcionan en `npm run dev` cuando se usa ruta relativa, pero fallan al usar `npm run preview` o al servir `frontend/dist/`.

**Causa:** `frontend/vite.config.ts` define `server: { proxy: { "/api": "http://localhost:8000" } }`. Este proxy aplica únicamente al servidor de desarrollo de Vite cuando el frontend solicita rutas relativas (`/api/...`, es decir, `VITE_API_URL=/api`). No se aplica cuando `VITE_API_URL` apunta directamente a `http://localhost:8000/api` ni en compilaciones estáticas (`vite preview` o `dist/`).

**Solución:**
- Para desarrollo con peticiones directas al backend en puerto `8000`, conservar `VITE_API_URL=http://localhost:8000/api`.
- Si se utiliza `VITE_API_URL=/api` durante el desarrollo, ejecutar siempre con `npm run dev`; en `vite preview`, configurar explícitamente `VITE_API_URL` y habilitar su origen en CORS.

---

### 2.4 Bloqueo por CORS o cabecera `Idempotency-Key` rechazada

**Síntoma:** El navegador bloquea la respuesta de la API con error de política CORS en consola (por ejemplo, al abrir Vite en `http://localhost:5174` o `vite preview` en `http://localhost:4173`), o falla el *preflight* `OPTIONS` en `POST /api/obligaciones/`.

**Causa:** `backend/config/settings.py` restringe los orígenes mediante `CORS_ALLOWED_ORIGINS` (por defecto `http://localhost:5173,http://127.0.0.1:5173`) y autoriza `CORS_ALLOW_HEADERS = (*default_headers, "idempotency-key")`.

**Solución:**
1. Abrir el frontend en `http://localhost:5173` o añadir el puerto alternativo a `CORS_ALLOWED_ORIGINS` en `backend/.env` separado por comas.
2. Reiniciar el servidor Django para aplicar los cambios de `backend/.env`.
