from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from forms import RegistrationForm, LoginForm, EntryForm, CommentForm, ProfileForm
from werkzeug.utils import secure_filename
import os
import random
from models import db, User, Entry, Comment

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL') or 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Dosya yükleme ayarları
app.config['UPLOAD_FOLDER'] = os.path.join(app.static_folder, 'img', 'profiles')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/popular')
def popular():
    return render_template('popular.html')

@app.route('/')
def index():
    entries = Entry.query.order_by(Entry.date_posted.desc()).all()
    total_comments = Comment.query.count()
    total_users = User.query.count()
    active_users = User.query.join(Entry).group_by(User).order_by(db.func.count(Entry.id).desc()).limit(5).all()
    return render_template('index.html', 
                         entries=entries,
                         total_comments=total_comments,
                         total_users=total_users,
                         active_users=active_users)
@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Kayıt başarılı! Giriş yapabilirsiniz.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            flash('Giriş başarılı!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('E-posta veya şifre yanlış.', 'danger')
    return render_template('login.html', form=form)
@app.route('/dashboard')
@login_required
def dashboard():
    entries = Entry.query.filter_by(author=current_user).all()
    return render_template('dashboard.html', entries=entries)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.username = form.username.data
        current_user.email = form.email.data
        current_user.bio = form.bio.data
        db.session.commit()
        flash('Profiliniz başarıyla güncellendi!', 'success')
        return redirect(url_for('profile'))
    return render_template('profile.html', form=form)
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))
@app.route('/entry/new', methods=['GET', 'POST'])
@login_required
def new_entry():
    form = EntryForm()
    if request.args.get('category'):
        form.category.data = request.args.get('category')
    if form.validate_on_submit():
        entry = Entry(
            title=form.title.data,
            content=form.content.data,
            category=form.category.data,
            author=current_user
        )
        db.session.add(entry)
        db.session.commit()
        flash('Entry başarıyla eklendi!', 'success')
        return redirect(url_for('entry_detail', entry_id=entry.id))
    return render_template('entry_form.html', form=form)
@app.route('/entry/<int:entry_id>')
def entry_detail(entry_id):
    entry = Entry.query.get_or_404(entry_id)
    return render_template('entry_detail.html', entry=entry)

@app.route('/categories')
def categories():
    categories = ['Genel', 'Teknoloji', 'Spor', 'Eğlence', 'Bilim', 'Sanat', 'Müzik']
    selected_category = request.args.get('category', 'all')
    
    if selected_category != 'all':
        entries = Entry.query.filter_by(category=selected_category).order_by(Entry.date_posted.desc()).all()
    else:
        entries = Entry.query.order_by(Entry.date_posted.desc()).all()
    
    return render_template('categories.html', 
                         categories=categories, 
                         entries=entries, 
                         selected_category=selected_category)

@app.route('/category/<string:category_name>')
def category(category_name):
    categories = ['Genel', 'Teknoloji', 'Spor', 'Eğlence', 'Bilim', 'Sanat', 'Müzik']
    
    if category_name in categories:
        entries = Entry.query.filter_by(category=category_name).order_by(Entry.date_posted.desc()).all()
    else:
        flash('Böyle bir kategori bulunmamaktadır.', 'warning')
        return redirect(url_for('categories'))
    
    return render_template('categories.html', 
                         categories=categories, 
                         entries=entries, 
                         selected_category=category_name)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')
        # Burada iletişim formu işlemleri yapılabilir (e-posta gönderme vb.)
        flash('Mesajınız başarıyla gönderildi!', 'success')
        return redirect(url_for('contact'))
    return render_template('contact.html')

@app.route('/faq')
def faq():
    return render_template('faq.html')

@app.route('/entry/<int:entry_id>/comment', methods=['POST'])
@login_required
def add_comment(entry_id):
    entry = Entry.query.get_or_404(entry_id)
    content = request.form.get('comment')
    if content:
        comment = Comment(content=content, author=current_user, entry=entry)
        db.session.add(comment)
        db.session.commit()
        flash('Yorumunuz başarıyla eklendi!', 'success')
    return redirect(url_for('entry_detail', entry_id=entry_id))

@app.route('/entry/<int:entry_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_entry(entry_id):
    entry = Entry.query.get_or_404(entry_id)
    if entry.author != current_user:
        flash('Bu gönderiyi düzenleme yetkiniz yok.', 'danger')
        return redirect(url_for('dashboard'))
    form = EntryForm(obj=entry)
    if form.validate_on_submit():
        entry.title = form.title.data
        entry.content = form.content.data
        entry.category = form.category.data if hasattr(entry, 'category') else None
        db.session.commit()
        flash('Gönderi başarıyla güncellendi!', 'success')
        return redirect(url_for('dashboard'))
    form.title.data = entry.title
    form.content.data = entry.content
    if hasattr(entry, 'category'):
        form.category.data = entry.category
    return render_template('entry_form.html', form=form, entry=entry)

@app.route('/entry/<int:entry_id>/delete', methods=['GET', 'POST'])
@login_required
def delete_entry(entry_id):
    entry = Entry.query.get_or_404(entry_id)
    if entry.author != current_user:
        flash('Bu gönderiyi silme yetkiniz yok.', 'danger')
        return redirect(url_for('dashboard'))
    
    # İlişkili yorumları sil
    Comment.query.filter_by(entry_id=entry.id).delete()
    
    # Entry'yi sil
    db.session.delete(entry)
    db.session.commit()
    flash('Gönderi başarıyla silindi!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/comment/<int:comment_id>/delete')
@login_required
def delete_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    if comment.author != current_user:
        flash('Bu yorumu silme yetkiniz yok.', 'danger')
        return redirect(url_for('entry_detail', entry_id=comment.entry_id))
    
    entry_id = comment.entry_id
    db.session.delete(comment)
    db.session.commit()
    flash('Yorum başarıyla silindi!', 'success')
    return redirect(url_for('entry_detail', entry_id=entry_id))

@app.route('/entry/<int:entry_id>/like', methods=['POST'])
@login_required
def like_entry(entry_id):
    entry = Entry.query.get_or_404(entry_id)
    if entry.likes.filter_by(user_id=current_user.id).first():
        entry.likes.remove(current_user)
        db.session.commit()
        return jsonify({'success': True, 'likes': len(entry.likes.all())})
    else:
        entry.likes.append(current_user)
        db.session.commit()
        return jsonify({'success': True, 'likes': len(entry.likes.all())})

def init_db():
    with app.app_context():
        # Mevcut tabloları sil
        db.drop_all()
        # Yeni tabloları oluştur
        db.create_all()
        
        # Örnek kullanıcılar oluştur
        admin = User(username='admin', email='admin@example.com')
        admin.set_password('admin123')
        db.session.add(admin)

        tech_user = User(username='tech_guru', email='tech@example.com')
        tech_user.set_password('tech123')
        db.session.add(tech_user)

        sports_user = User(username='sports_fan', email='sports@example.com')
        sports_user.set_password('sports123')
        db.session.add(sports_user)

        users = [admin, tech_user, sports_user]
        
        # Kategoriler ve örnek içerikler
        categories = {
            'Genel': [
                ('Forum Kuralları', 'Lütfen paylaşımlarınızda saygılı olun ve kurallara uyun.'),
                ('Hoş Geldiniz', 'Forumumuza hoş geldiniz! Burada çeşitli konularda tartışabilirsiniz.')
            ],
            'Teknoloji': [
                ('Yapay Zeka Gelişmeleri', 'Yapay zeka teknolojileri her geçen gün gelişiyor.'),
                ('Programlama Dilleri', 'Modern programlama dillerinin avantaj ve dezavantajları.')
            ],
            'Spor': [
                ('Futbol Taktikleri', 'Modern futbolda taktik ve strateji analizi.'),
                ('Basketbol', 'NBA ve Euroleague maç analizleri.')
            ],
            'Eğlence': [
                ('Video Oyunları', 'En son çıkan oyunlar ve oyun incelemeleri.'),
                ('Film ve Diziler', 'Popüler yapımlar hakkında tartışmalar.')
            ],
            'Bilim': [
                ('Uzay Keşifleri', 'Güncel uzay araştırmaları ve keşifler.'),
                ('Bilimsel Gelişmeler', 'Önemli bilimsel buluşlar ve gelişmeler.')
            ],
            'Sanat': [
                ('Modern Sanat', 'Çağdaş sanat akımları ve sanatçılar.'),
                ('Resim Teknikleri', 'Farklı resim tekniklerinin incelenmesi.')
            ],
            'Müzik': [
                ('Klasik Müzik', 'Klasik müzik eserleri ve besteciler.'),
                ('Modern Müzik', 'Güncel müzik trendleri ve sanatçılar.')
            ]
        }
        
        # Her kategori için entryleri oluştur
        for category_name, entries in categories.items():
            for title, content in entries:
                # Rastgele bir kullanıcı seç
                user = random.choice(users)
                # Entry oluştur
                entry = Entry(title=title, content=content, author=user)
                # Kategoriyi ayarla
                entry.category = category_name
                db.session.add(entry)
                
                # Her entry için rastgele yorumlar ekle
                for commenter in users:
                    if commenter != user:  # Entry sahibi dışındaki kullanıcılardan yorum
                        comment = Comment(
                            content=f'Bu konuda ben de düşüncelerimi paylaşmak istiyorum. {category_name} gerçekten önemli bir alan.',
                            author=commenter,
                            entry=entry
                        )
                        db.session.add(comment)
        
        # Değişiklikleri kaydet
        db.session.commit()

if __name__ == '__main__':
    init_db()  # Veritabanını başlat
    app.run(debug=True)