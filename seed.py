"""
seed.py — Inicializa la base de datos y crea:
  · Tablas (create_all)
  · Usuario admin: Roberto Ojeda
  · Empresa de ejemplo: Yinshan Medical
  · App de ejemplo vinculada

Uso:
  python seed.py
"""
from app import app
from models import db, User, Company, App, UserCompany

with app.app_context():
    db.create_all()

    # ── Admin: Roberto ──────────────────────────────
    if not User.query.filter_by(email='roberto@gbcconsulting.mx').first():
        roberto = User(
            name='Roberto Ojeda',
            email='roberto@gbcconsulting.mx',
            role='admin',
            is_active=True
        )
        roberto.set_password('GBC2025!')   # ← Cambiar después del primer login
        db.session.add(roberto)
        print('✅ Admin Roberto creado')
    else:
        roberto = User.query.filter_by(email='roberto@gbcconsulting.mx').first()
        print('ℹ️  Admin Roberto ya existe')

    # ── Empresa ejemplo ─────────────────────────────
    if not Company.query.filter_by(rfc='YIN080808FT6').first():
        yinshan = Company(
            name='Yinshan Medical S.A. de C.V.',
            rfc='YIN080808FT6',
            is_active=True
        )
        db.session.add(yinshan)
        db.session.flush()

        app_prov = App(
            company_id=yinshan.id,
            name='Pólizas Provisión Ingresos',
            description='Genera pólizas de provisión de ingresos desde XMLs CFDI 4.0',
            url='https://prov-yinshan-ingresos.onrender.com',
            icon='file-text',
            is_active=True
        )
        db.session.add(app_prov)
        print('✅ Empresa Yinshan Medical + App creadas')
    else:
        yinshan = Company.query.filter_by(rfc='YIN080808FT6').first()
        print('ℹ️  Yinshan ya existe')

    db.session.flush()

    # ── Acceso de Roberto a Yinshan ─────────────────
    if not UserCompany.query.filter_by(user_id=roberto.id, company_id=yinshan.id).first():
        db.session.add(UserCompany(user_id=roberto.id, company_id=yinshan.id))
        print('✅ Acceso Roberto → Yinshan asignado')

    db.session.commit()
    print('\n🎉 Seed completado. Login: roberto@gbcconsulting.mx / GBC2025!')
    print('   ⚠️  Cambia la contraseña desde el panel de admin en producción.')
