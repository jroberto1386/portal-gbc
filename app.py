from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Company, App, UserCompany
from forms import LoginForm, UserForm, CompanyForm, AppForm
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-prod')

# ── Configuración de base de datos ──
_db_url = os.environ.get('DATABASE_URL', 'sqlite:///portal_gbc.db')
# Render entrega 'postgres://' — SQLAlchemy 2.x requiere 'postgresql://'
if _db_url.startswith('postgres://'):
    _db_url = _db_url.replace('postgres://', 'postgresql://', 1)
# Render PostgreSQL Free requiere SSL
if _db_url.startswith('postgresql://'):
    _db_url = _db_url + ('&' if '?' in _db_url else '?') + 'sslmode=require'
app.config['SQLALCHEMY_DATABASE_URI'] = _db_url
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'connect_args': {'sslmode': 'require'} if _db_url.startswith('postgresql://') else {},
    'pool_pre_ping': True,       # testea la conexión antes de usarla
    'pool_recycle': 280,         # recicla conexiones cada 280s (Render las mata a los 300s)
    'pool_size': 3,
    'max_overflow': 2,
    'pool_timeout': 20,
}
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Inicia sesión para continuar.'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Auto-crear tablas si no existen (útil en Render Free al primer boot)
with app.app_context():
    db.create_all()

# ──────────────────────────────────────────
# AUTH
# ──────────────────────────────────────────
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        try:
            user = User.query.filter_by(email=form.email.data.lower().strip()).first()
            if user and user.check_password(form.password.data) and user.is_active:
                login_user(user, remember=form.remember.data)
                next_page = request.args.get('next')
                return redirect(next_page or url_for('dashboard'))
            flash('Credenciales incorrectas o usuario inactivo.', 'danger')
        except Exception as e:
            flash(f'Error BD: {str(e)} — Ejecuta seed.py primero.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ──────────────────────────────────────────
# DASHBOARD
# ──────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        companies = Company.query.filter_by(is_active=True).order_by(Company.name).all()
    else:
        companies = [uc.company for uc in current_user.company_access if uc.company.is_active]
        companies.sort(key=lambda c: c.name)
    return render_template('dashboard.html', companies=companies)

# ──────────────────────────────────────────
# ADMIN — USUARIOS
# ──────────────────────────────────────────
@app.route('/admin/users')
@login_required
def admin_users():
    if current_user.role != 'admin':
        abort(403)
    users = User.query.order_by(User.name).all()
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/new', methods=['GET', 'POST'])
@login_required
def admin_users_new():
    if current_user.role != 'admin':
        abort(403)
    form = UserForm()
    if form.validate_on_submit():
        user = User(
            name=form.name.data.strip(),
            email=form.email.data.lower().strip(),
            role=form.role.data,
            is_active=form.is_active.data
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash(f'Usuario {user.name} creado correctamente.', 'success')
        return redirect(url_for('admin_users'))
    return render_template('admin/user_form.html', form=form, title='Nuevo usuario')

@app.route('/admin/users/<int:uid>/edit', methods=['GET', 'POST'])
@login_required
def admin_users_edit(uid):
    if current_user.role != 'admin':
        abort(403)
    user = User.query.get_or_404(uid)
    form = UserForm(obj=user)
    if form.validate_on_submit():
        user.name = form.name.data.strip()
        user.email = form.email.data.lower().strip()
        user.role = form.role.data
        user.is_active = form.is_active.data
        if form.password.data:
            user.set_password(form.password.data)
        db.session.commit()
        flash(f'Usuario {user.name} actualizado.', 'success')
        return redirect(url_for('admin_users'))
    form.password.data = ''
    return render_template('admin/user_form.html', form=form, title='Editar usuario', user=user)

@app.route('/admin/users/<int:uid>/companies', methods=['GET', 'POST'])
@login_required
def admin_user_companies(uid):
    if current_user.role != 'admin':
        abort(403)
    user = User.query.get_or_404(uid)
    all_companies = Company.query.order_by(Company.name).all()
    assigned_ids = {uc.company_id for uc in user.company_access}
    if request.method == 'POST':
        selected = set(map(int, request.form.getlist('company_ids')))
        # Agregar nuevos
        for cid in selected - assigned_ids:
            db.session.add(UserCompany(user_id=uid, company_id=cid))
        # Quitar eliminados
        for uc in user.company_access:
            if uc.company_id not in selected:
                db.session.delete(uc)
        db.session.commit()
        flash('Acceso a empresas actualizado.', 'success')
        return redirect(url_for('admin_users'))
    return render_template('admin/user_companies.html', user=user,
                           all_companies=all_companies, assigned_ids=assigned_ids)

# ──────────────────────────────────────────
# ADMIN — EMPRESAS
# ──────────────────────────────────────────
@app.route('/admin/companies')
@login_required
def admin_companies():
    if current_user.role != 'admin':
        abort(403)
    companies = Company.query.order_by(Company.name).all()
    return render_template('admin/companies.html', companies=companies)

@app.route('/admin/companies/new', methods=['GET', 'POST'])
@login_required
def admin_companies_new():
    if current_user.role != 'admin':
        abort(403)
    form = CompanyForm()
    if form.validate_on_submit():
        company = Company(
            name=form.name.data.strip(),
            rfc=form.rfc.data.upper().strip(),
            is_active=form.is_active.data
        )
        db.session.add(company)
        db.session.commit()
        flash(f'Empresa {company.name} creada.', 'success')
        return redirect(url_for('admin_companies'))
    return render_template('admin/company_form.html', form=form, title='Nueva empresa')

@app.route('/admin/companies/<int:cid>/edit', methods=['GET', 'POST'])
@login_required
def admin_companies_edit(cid):
    if current_user.role != 'admin':
        abort(403)
    company = Company.query.get_or_404(cid)
    form = CompanyForm(obj=company)
    if form.validate_on_submit():
        company.name = form.name.data.strip()
        company.rfc = form.rfc.data.upper().strip()
        company.is_active = form.is_active.data
        db.session.commit()
        flash(f'Empresa {company.name} actualizada.', 'success')
        return redirect(url_for('admin_companies'))
    return render_template('admin/company_form.html', form=form, title='Editar empresa', company=company)

# ──────────────────────────────────────────
# ADMIN — APPS
# ──────────────────────────────────────────
@app.route('/admin/companies/<int:cid>/apps', methods=['GET', 'POST'])
@login_required
def admin_company_apps(cid):
    if current_user.role != 'admin':
        abort(403)
    company = Company.query.get_or_404(cid)
    return render_template('admin/company_apps.html', company=company)

@app.route('/admin/companies/<int:cid>/apps/new', methods=['GET', 'POST'])
@login_required
def admin_apps_new(cid):
    if current_user.role != 'admin':
        abort(403)
    company = Company.query.get_or_404(cid)
    form = AppForm()
    if form.validate_on_submit():
        app_obj = App(
            company_id=cid,
            name=form.name.data.strip(),
            description=form.description.data.strip(),
            url=form.url.data.strip(),
            icon=form.icon.data.strip() or 'grid',
            is_active=form.is_active.data
        )
        db.session.add(app_obj)
        db.session.commit()
        flash(f'App "{app_obj.name}" agregada.', 'success')
        return redirect(url_for('admin_company_apps', cid=cid))
    return render_template('admin/app_form.html', form=form, company=company, title='Nueva app')

@app.route('/admin/apps/<int:aid>/edit', methods=['GET', 'POST'])
@login_required
def admin_apps_edit(aid):
    if current_user.role != 'admin':
        abort(403)
    app_obj = App.query.get_or_404(aid)
    form = AppForm(obj=app_obj)
    if form.validate_on_submit():
        app_obj.name = form.name.data.strip()
        app_obj.description = form.description.data.strip()
        app_obj.url = form.url.data.strip()
        app_obj.icon = form.icon.data.strip() or 'grid'
        app_obj.is_active = form.is_active.data
        db.session.commit()
        flash(f'App "{app_obj.name}" actualizada.', 'success')
        return redirect(url_for('admin_company_apps', cid=app_obj.company_id))
    return render_template('admin/app_form.html', form=form, company=app_obj.company,
                           title='Editar app', app_obj=app_obj)

@app.route('/admin/apps/<int:aid>/delete', methods=['POST'])
@login_required
def admin_apps_delete(aid):
    if current_user.role != 'admin':
        abort(403)
    app_obj = App.query.get_or_404(aid)
    cid = app_obj.company_id
    db.session.delete(app_obj)
    db.session.commit()
    flash('App eliminada.', 'success')
    return redirect(url_for('admin_company_apps', cid=cid))


# ──────────────────────────────────────────
# SETUP INICIAL (solo si no hay usuarios)
# ──────────────────────────────────────────
@app.route('/setup', methods=['GET', 'POST'])
def setup():
    try:
        db.create_all()
        if User.query.count() > 0:
            flash('Sistema ya inicializado. Inicia sesión.', 'info')
            return redirect(url_for('login'))
    except Exception as e:
        return '<pre>Error: ' + str(e) + '</pre>', 500

    if request.method == 'POST':
        admin = User(name='Roberto Ojeda', email='roberto@gbcconsulting.mx',
                     role='admin', is_active=True)
        admin.set_password('GBC2025!')
        db.session.add(admin)
        yinshan = Company(name='Yinshan Medical S.A. de C.V.',
                          rfc='YIN080808FT6', is_active=True)
        db.session.add(yinshan)
        db.session.flush()
        db.session.add(App(
            company_id=yinshan.id,
            name='Pólizas Provisión Ingresos',
            description='Genera pólizas desde XMLs CFDI 4.0',
            url='https://prov-yinshan-ingresos.onrender.com',
            icon='file-text', is_active=True
        ))
        db.session.add(UserCompany(user_id=admin.id, company_id=yinshan.id))
        db.session.commit()
        flash('Setup completado. Login: roberto@gbcconsulting.mx / GBC2025!', 'success')
        return redirect(url_for('login'))

    from flask_wtf.csrf import generate_csrf
    csrf_token = generate_csrf()
    return (
        "<!DOCTYPE html><html lang=es><head><meta charset=UTF-8>"
        "<title>Setup</title><style>"
        "body{font-family:sans-serif;display:flex;align-items:center;justify-content:center;"
        "min-height:100vh;background:#1B4F7A;margin:0}"
        ".box{background:#fff;padding:40px;border-radius:12px;max-width:420px;width:100%;"
        "text-align:center;box-shadow:0 10px 40px rgba(0,0,0,.25)}"
        "h2{color:#1B4F7A}p{color:#6B7280;font-size:13.5px;line-height:1.6}"
        ".c{background:#EBF5FB;border-radius:8px;padding:14px 16px;margin-bottom:20px;"
        "font-size:13px;color:#1B4F7A;text-align:left}"
        "button{background:#3B9BD4;color:#fff;border:none;padding:13px;border-radius:8px;"
        "font-size:14px;font-weight:600;cursor:pointer;width:100%}"
        "button:hover{background:#2271A8}"
        "</style></head><body><div class=box>"
        "<h2>Setup Portal GBC</h2>"
        "<p>Primera ejecución. Se creará el admin inicial.</p>"
        "<div class=c><b>Email:</b> roberto@gbcconsulting.mx<br><b>Pass:</b> GBC2025!</div>"
        "<form method=POST>"
        "<input type=hidden name=csrf_token value='" + csrf_token + "'>"
        "<button type=submit>Inicializar sistema</button>"
        "</form></div></body></html>"
    )

# ──────────────────────────────────────────
# ERROR HANDLERS
# ──────────────────────────────────────────
@app.errorhandler(403)
def forbidden(e):
    return render_template('errors/403.html'), 403

@app.errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404

if __name__ == '__main__':
    app.run(debug=True)
