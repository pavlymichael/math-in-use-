import os
from flask import Flask, redirect, url_for, session, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from authlib.integrations.flask_client import OAuth

app = Flask(__name__)
app.secret_key = "SECRET_KEY_HERE"  # يفضل تغييره لمفتاح سري عشوائي وقوي
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///math_in_use.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
oauth = OAuth(app)

google = oauth.register(
    name='google',
    client_id='project-0ec3be05-3cf6-490b-b5c',
    client_secret='830668436173',
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'},
)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    role = db.Column(db.String(20), default='student')  # student أو teacher


class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    date = db.Column(db.String(20))
    status = db.Column(db.String(20))  # Present / Absent


class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    file_path = db.Column(db.String(200))



@app.route('/')
def home():
    user = session.get('user')
    return f"<h1>Math In Use</h1><p>مرحباً بك. تسجيل الدخول كـ: {user['name'] if user else 'زائر'}</p>"


@app.route('/login')
def login():
    # تأكد من إضافة رابط الـ Redirect URL في صفحة المطورين بجوجل وهو: http://127.0.0.1:5000/auth
    redirect_uri = url_for('auth', _external=True)
    return google.authorize_redirect(redirect_uri)


@app.route('/auth')
def auth():
    token = google.authorize_access_token()
    user_info = token.get('userinfo')

    if not user_info:
        return "فشل في جلب بيانات المستخدم من جوجل", 400

    user = User.query.filter_by(email=user_info['email']).first()
    if not user:
        user = User(name=user_info['name'], email=user_info['email'], role='student')
        db.session.add(user)
        db.session.commit()

    session['user'] = {'name': user.name, 'email': user.email, 'role': user.role, 'id': user.id}
    return redirect('/')


@app.route('/upload_video', methods=['POST'])
def upload_video():
    if 'video' not in request.files:
        return "لم يتم اختيار ملف", 400
    file = request.files['video']
    title = request.form.get('title')

    if file and title:
        path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(path)
        new_video = Video(title=title, file_path=path)
        db.session.add(new_video)
        db.session.commit()
        return "تم رفع الفيديو بنجاح!"
    return "تأكد من إدخال عنوان الفيديو واختيار الملف الصحيح", 400


@app.route('/take_attendance', methods=['POST'])
def take_attendance():
    data = request.json
    if not data or not all(k in data for k in ('student_id', 'date', 'status')):
        return jsonify({"error": "البيانات المرسلة ناقصة"}), 400

    attendance = Attendance(student_id=data['student_id'], date=data['date'], status=data['status'])
    db.session.add(attendance)
    db.session.commit()
    return jsonify({"message": "تم تسجيل الحضور بنجاح"})


@app.route('/assignments')
def assignments():
    exams = [
        {"title": "امتحان الجبر الأول", "link": "https://forms.gle/XXXXXX"},
        {"title": "واجب التفاضل وحساب المثلثات", "link": "https://forms.gle/YYYYYY"}
    ]
    return jsonify(exams)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)