"""南信大王者交流论坛 - Flask应用"""
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from database import (
    init_db, verify_user, create_user, get_user_by_id,
    get_posts, create_post, get_user_posts, get_friends,
    add_friend, get_all_users, delete_user, delete_post,
    get_top_players, recommend_good_players, create_recommendation_message,
    get_messages, get_all_posts, get_user_by_username
)
import os

app = Flask(__name__)
app.secret_key = 'nuist_honor_of_kings_forum_secret_key_2024'
app.template_folder = 'templates'
app.static_folder = 'static'

# 初始化数据库
init_db()

def login_required(f):
    """登录装饰器"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """管理员装饰器"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = get_user_by_id(session['user_id'])
        if user['role'] != 'admin':
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    """首页"""
    posts = get_posts(50)
    current_user = None
    if 'user_id' in session:
        current_user = get_user_by_id(session['user_id'])

    top_players = get_top_players(10)

    return render_template('index.html',
                         posts=posts,
                         current_user=current_user,
                         top_players=top_players)

@app.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = verify_user(username, password)
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']

            # 检查是否需要推荐玩家
            recommended = recommend_good_players(user['id'], 5)
            if recommended:
                create_recommendation_message(user['id'], recommended)

            return redirect(url_for('index'))
        else:
            return render_template('login.html', error='用户名或密码错误')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """注册页面"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password:
            return render_template('register.html', error='两次密码输入不一致')

        if get_user_by_username(username):
            return render_template('register.html', error='用户名已存在')

        user_id = create_user(username, password)
        if user_id:
            session['user_id'] = user_id
            session['username'] = username
            session['role'] = 'user'
            return redirect(url_for('index'))
        else:
            return render_template('register.html', error='注册失败')

    return render_template('register.html')

@app.route('/logout')
def logout():
    """退出登录"""
    session.clear()
    return redirect(url_for('index'))

@app.route('/user/<int:user_id>')
def user_profile(user_id):
    """用户页面"""
    user = get_user_by_id(user_id)
    if not user:
        return redirect(url_for('index'))

    posts = get_user_posts(user_id)
    friends = get_friends(user_id)
    messages = get_messages(user_id) if 'user_id' in session and session['user_id'] == user_id else []
    current_user = get_user_by_id(session['user_id']) if 'user_id' in session else None

    # 检查是否已推荐过
    recommended_players = []
    if current_user and current_user['id'] == user_id:
        recommended_players = recommend_good_players(user_id, 5)

    return render_template('user.html',
                         profile_user=user,
                         posts=posts,
                         friends=friends,
                         messages=messages,
                         current_user=current_user,
                         recommended_players=recommended_players)

@app.route('/post', methods=['POST'])
@login_required
def post():
    """发布帖子"""
    title = request.form.get('title')
    content = request.form.get('content')
    game_result = request.form.get('game_result')
    kills = request.form.get('kills', 0)
    deaths = request.form.get('deaths', 0)
    assists = request.form.get('assists', 0)

    if not title or not content:
        return redirect(url_for('index'))

    post_id = create_post(
        session['user_id'],
        title,
        content,
        game_result if game_result != 'none' else None,
        int(kills),
        int(deaths),
        int(assists)
    )

    # 发布战绩后再次检查是否需要推荐
    recommended = recommend_good_players(session['user_id'], 5)
    if recommended:
        create_recommendation_message(session['user_id'], recommended)

    return redirect(url_for('index'))

@app.route('/add_friend/<int:friend_id>', methods=['POST'])
@login_required
def add_friend_route(friend_id):
    """添加好友（强制机制）"""
    success = add_friend(session['user_id'], friend_id)
    if success:
        return jsonify({'success': True, 'message': '已成为好友！'})
    else:
        return jsonify({'success': False, 'message': '添加失败或已是好友'})

@app.route('/admin')
@admin_required
def admin():
    """管理员页面"""
    users = get_all_users()
    posts = get_all_posts()
    current_user = get_user_by_id(session['user_id'])

    return render_template('admin.html',
                         users=users,
                         posts=posts,
                         current_user=current_user)

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    """删除用户"""
    if user_id == session['user_id']:
        return jsonify({'success': False, 'message': '不能删除自己'})

    delete_user(user_id)
    return jsonify({'success': True, 'message': '用户已删除'})

@app.route('/admin/delete_post/<int:post_id>', methods=['POST'])
@admin_required
def admin_delete_post(post_id):
    """删除帖子"""
    delete_post(post_id)
    return jsonify({'success': True, 'message': '帖子已删除'})

@app.route('/api/rankings')
def api_rankings():
    """获取排行榜API"""
    players = get_top_players(20)
    return jsonify(players)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
