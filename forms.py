from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField, PasswordField, BooleanField, SelectField
from wtforms.validators import DataRequired, Length, Email, EqualTo

class RegistrationForm(FlaskForm):
    username = StringField('Kullanıcı Adı', validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('E-posta', validators=[DataRequired(), Email()])
    password = PasswordField('Şifre', validators=[DataRequired()])
    confirm_password = PasswordField('Şifreyi Onayla', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Kayıt Ol')

class LoginForm(FlaskForm):
    email = StringField('E-posta', validators=[DataRequired(), Email()])
    password = PasswordField('Şifre', validators=[DataRequired()])
    remember = BooleanField('Beni Hatırla')
    submit = SubmitField('Giriş Yap')

class EntryForm(FlaskForm):
    title = StringField('Başlık', validators=[DataRequired(), Length(min=1, max=100)])
    content = TextAreaField('İçerik', validators=[DataRequired()])
    category = SelectField('Kategori', choices=[('Genel', 'Genel'), ('Teknoloji', 'Teknoloji'), ('Spor', 'Spor'), ('Eğlence', 'Eğlence'), ('Bilim', 'Bilim'), ('Sanat', 'Sanat'), ('Müzik', 'Müzik')], validators=[DataRequired()])
    submit = SubmitField('Gönder')

class CommentForm(FlaskForm):
    content = TextAreaField('Yorum', validators=[DataRequired()])
    submit = SubmitField('Yorum Yap')

class ProfileForm(FlaskForm):
    username = StringField('Kullanıcı Adı', validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('E-posta', validators=[DataRequired(), Email()])
    bio = TextAreaField('Hakkımda')
    submit = SubmitField('Güncelle')