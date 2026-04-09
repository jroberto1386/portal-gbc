# Portal GBC — GBC Business Consulting SC

Portal web interno para gestión de herramientas contables por cliente.

## Stack
- **Backend**: Python 3.11 / Flask 3.0
- **Auth**: Flask-Login + bcrypt
- **BD**: PostgreSQL (Render Free) / SQLite (local)
- **ORM**: SQLAlchemy
- **Forms**: Flask-WTF
- **Deploy**: Render Free Tier (gunicorn)

---

## Levantar en local

```bash
# 1. Clonar repo
git clone https://github.com/jroberto1386/portal-gbc.git
cd portal-gbc

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Variables de entorno (opcional en local — usa SQLite por default)
export SECRET_KEY="dev-secret-key"
# Si quieres apuntar a PostgreSQL local:
# export DATABASE_URL="postgresql://user:pass@localhost/portal_gbc"

# 5. Inicializar BD y crear admin
python seed.py

# 6. Correr
flask run
# → http://localhost:5000
```

**Credenciales iniciales:**
- Email: `roberto@gbcconsulting.mx`
- Contraseña: `GBC2025!`  ← **Cambiar en producción**

---

## Deploy en Render

### Opción A — Blueprint automático (recomendado)
1. Push del repo a GitHub: `github.com/jroberto1386/portal-gbc`
2. En Render dashboard → **New** → **Blueprint**
3. Conectar repo → Render lee `render.yaml` y crea el web service + PostgreSQL automáticamente
4. Una vez desplegado, abrir **Shell** en el web service y ejecutar:
   ```bash
   python seed.py
   ```

### Opción B — Manual
1. **New PostgreSQL** → Free → nombre: `portal-gbc-db`
2. **New Web Service** → conectar repo
   - Runtime: Python 3
   - Build: `pip install -r requirements.txt`
   - Start: `gunicorn app:app --workers 2 --threads 2 --timeout 60`
3. **Environment Variables**:
   | Variable | Valor |
   |---|---|
   | `SECRET_KEY` | (generar valor aleatorio) |
   | `DATABASE_URL` | (connection string de la BD) |
4. Deploy → Shell → `python seed.py`

---

## Estructura del proyecto

```
portal-gbc/
├── app.py              # Flask app + rutas
├── models.py           # SQLAlchemy models (User, Company, App, UserCompany)
├── forms.py            # WTForms
├── seed.py             # Inicializa BD y crea admin
├── requirements.txt
├── Procfile
├── render.yaml         # Blueprint Render
├── static/
│   └── css/
│       └── main.css    # Estilos GBC (#1B4F7A, #3B9BD4)
└── templates/
    ├── base.html       # Layout con sidebar
    ├── login.html
    ├── dashboard.html
    ├── admin/
    │   ├── users.html
    │   ├── user_form.html
    │   ├── user_companies.html
    │   ├── companies.html
    │   ├── company_form.html
    │   ├── company_apps.html
    │   └── app_form.html
    └── errors/
        ├── 403.html
        └── 404.html
```

---

## Modelo de datos

```
User ──< UserCompany >── Company ──< App
```

- **User**: email, password_hash, role (admin|user), is_active
- **Company**: nombre, RFC, is_active
- **App**: nombre, descripción, URL externa, ícono Feather, is_active
- **UserCompany**: tabla puente usuario↔empresa

---

## Íconos disponibles (Feather Icons)
Algunos sugeridos para apps contables:
`file-text`, `grid`, `bar-chart-2`, `database`, `dollar-sign`,
`clipboard`, `package`, `layers`, `activity`, `pie-chart`

Ver catálogo completo: https://feathericons.com

---

## Próximas fases sugeridas
- [ ] Fase 2: Perfil de usuario (cambio de contraseña self-service)
- [ ] Fase 3: Log de actividad (auditoría de accesos)
- [ ] Fase 4: Soporte multi-idioma
- [ ] Fase 5: Notificaciones por email (nueva app disponible)
