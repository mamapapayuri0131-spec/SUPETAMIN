import os
from flask import Flask, render_template, request, jsonify, make_response
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///supetamin.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ★ ユーザー管理テーブル（メールアドレス/連絡先を保存できるように復活！）
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    contact = db.Column(db.String(120), nullable=True) # メールアドレスまたは電話番号
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(50), nullable=False)
    is_verified = db.Column(db.Boolean, default=False)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

with app.app_context():
    db.create_all()
    # 公式アカウント「スペタ」の自動生成
    if not User.query.filter_by(username="スペタ").first():
        db.session.add(User(contact="official@supetamin.com", username="スペタ", password="supetamin2026", is_verified=True))
        db.session.commit()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/posts', methods=['GET', 'POST'])
def api_posts():
    current_user = request.cookies.get('supetamin_user')
    if request.method == 'POST':
        if not current_user:
            return jsonify({"error": "ログインが必要です"}), 401
        data = request.get_json()
        content = data.get('content')
        if content:
            db.session.add(Post(username=current_user, content=content))
            db.session.commit()
            return jsonify({"success": True})
    
    posts = Post.query.order_by(Post.created_at.desc()).all()
    users = {u.username: u.is_verified for u in User.query.all()}
    return jsonify({
        "current_user": current_user,
        "posts": [{"username": p.username, "content": p.content, "created_at": p.created_at.strftime('%Y-%m-%d %H:%M'), "is_verified": users.get(p.username, False)} for p in posts]
    })

# ★【メールアドレス対応】アカウント作成API
@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password')
    contact = data.get('contact', '').strip() # HTMLから届いたメアドを取得
    
    if User.query.filter_by(username=username).first():
        return jsonify({"error": "その名前はすでに使われています"}), 400
    if username and password:
        # データベースにメールアドレスも一緒に保存！
        db.session.add(User(contact=contact, username=username, password=password))
        db.session.commit()
        res = make_response(jsonify({"success": True}))
        res.set_cookie('supetamin_user', username, max_age=60*60*24*30)
        return res
    return jsonify({"error": "入力が正しくありません"}), 400

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password')
    
    # ユーザー名、または登録したメールアドレスのどちらでもログインできるように連動！
    user = User.query.filter((User.username == username) | (User.contact == username)).filter(User.password == password).first()
    if user:
        res = make_response(jsonify({"success": True}))
        res.set_cookie('supetamin_user', user.username, max_age=60*60*24*30)
        return res
    return jsonify({"error": "名前またはパスワードが違います"}), 400

@app.route('/api/logout')
def api_logout():
    res = make_response(jsonify({"success": True}))
    res.delete_cookie('supetamin_user')
    return res

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
