from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional, URL

class LoginForm(FlaskForm):
    email = StringField('Correo electrónico', validators=[DataRequired(), Email()])
    password = PasswordField('Contraseña', validators=[DataRequired()])
    remember = BooleanField('Mantener sesión')

class UserForm(FlaskForm):
    name = StringField('Nombre completo', validators=[DataRequired(), Length(2, 120)])
    email = StringField('Correo electrónico', validators=[DataRequired(), Email()])
    password = PasswordField('Contraseña', validators=[Optional(), Length(6, 100)])
    role = SelectField('Rol', choices=[('user', 'Usuario'), ('admin', 'Administrador')])
    is_active = BooleanField('Activo', default=True)

class CompanyForm(FlaskForm):
    name = StringField('Razón social', validators=[DataRequired(), Length(2, 200)])
    rfc = StringField('RFC', validators=[DataRequired(), Length(12, 13)])
    is_active = BooleanField('Activa', default=True)

class AppForm(FlaskForm):
    name = StringField('Nombre de la app', validators=[DataRequired(), Length(2, 120)])
    description = TextAreaField('Descripción', validators=[Optional(), Length(max=300)])
    url = StringField('URL', validators=[DataRequired(), URL()])
    icon = StringField('Ícono (Feather)', validators=[Optional(), Length(max=50)])
    is_active = BooleanField('Activa', default=True)
