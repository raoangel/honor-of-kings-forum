"""数据库初始化和操作模块"""
import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'forum.db')

def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """初始化数据库"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 创建用户表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            win_count INTEGER DEFAULT 0,
            lose_count INTEGER DEFAULT 0,
            rating INTEGER DEFAULT 1000,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 创建帖子表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            game_result TEXT,
            kills INTEGER DEFAULT 0,
            deaths INTEGER DEFAULT 0,
            assists INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # 创建好友表（强制好友机制）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS friends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            friend_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (friend_id) REFERENCES users (id),
            UNIQUE(user_id, friend_id)
        )
    ''')

    # 创建系统消息表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # 创建管理员默认账号
    cursor.execute("SELECT id FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ('admin', 'admin123', 'admin')
        )

    conn.commit()
    conn.close()
    print("数据库初始化完成")

def get_user_by_id(user_id):
    """根据ID获取用户"""
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(user) if user else None

def get_user_by_username(username):
    """根据用户名获取用户"""
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return dict(user) if user else None

def create_user(username, password, role='user'):
    """创建新用户"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, password, role)
        )
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        return user_id
    except sqlite3.IntegrityError:
        conn.close()
        return None

def verify_user(username, password):
    """验证用户登录"""
    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ? AND password = ?",
        (username, password)
    ).fetchone()
    conn.close()
    return dict(user) if user else None

def get_posts(limit=50):
    """获取帖子列表"""
    conn = get_db_connection()
    posts = conn.execute('''
        SELECT posts.*, users.username, users.win_count, users.lose_count, users.rating
        FROM posts
        JOIN users ON posts.user_id = users.id
        ORDER BY posts.created_at DESC
        LIMIT ?
    ''', (limit,)).fetchall()
    conn.close()
    return [dict(post) for post in posts]

def create_post(user_id, title, content, game_result=None, kills=0, deaths=0, assists=0):
    """创建帖子"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO posts (user_id, title, content, game_result, kills, deaths, assists)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, title, content, game_result, kills, deaths, assists))

    # 更新用户战绩
    if game_result:
        if game_result == '胜利':
            cursor.execute(
                "UPDATE users SET win_count = win_count + 1, rating = rating + 20 WHERE id = ?",
                (user_id,)
            )
        else:
            cursor.execute(
                "UPDATE users SET lose_count = lose_count + 1, rating = rating - 10 WHERE id = ?",
                (user_id,)
            )

    conn.commit()
    post_id = cursor.lastrowid
    conn.close()
    return post_id

def get_user_posts(user_id):
    """获取用户的所有帖子"""
    conn = get_db_connection()
    posts = conn.execute('''
        SELECT posts.*, users.username
        FROM posts
        JOIN users ON posts.user_id = users.id
        WHERE posts.user_id = ?
        ORDER BY posts.created_at DESC
    ''', (user_id,)).fetchall()
    conn.close()
    return [dict(post) for post in posts]

def add_friend(user_id, friend_id):
    """添加好友（强制机制，不能拒绝）"""
    if user_id == friend_id:
        return False
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO friends (user_id, friend_id) VALUES (?, ?)",
            (user_id, friend_id)
        )
        # 双向好友关系
        conn.execute(
            "INSERT INTO friends (user_id, friend_id) VALUES (?, ?)",
            (friend_id, user_id)
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def get_friends(user_id):
    """获取用户好友列表"""
    conn = get_db_connection()
    friends = conn.execute('''
        SELECT users.* FROM users
        JOIN friends ON users.id = friends.friend_id
        WHERE friends.user_id = ?
    ''', (user_id,)).fetchall()
    conn.close()
    return [dict(friend) for friend in friends]

def get_all_users():
    """获取所有用户（管理员用）"""
    conn = get_db_connection()
    users = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(user) for user in users]

def delete_user(user_id):
    """删除用户（管理员用）"""
    conn = get_db_connection()
    conn.execute("DELETE FROM posts WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM friends WHERE user_id = ? OR friend_id = ?", (user_id, user_id))
    conn.execute("DELETE FROM messages WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

def delete_post(post_id):
    """删除帖子"""
    conn = get_db_connection()
    conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()

def get_top_players(limit=10):
    """获取排行榜（厉害的玩家）"""
    conn = get_db_connection()
    players = conn.execute('''
        SELECT * FROM users
        WHERE role = 'user'
        ORDER BY rating DESC, (win_count * 1.0 / (win_count + lose_count + 1)) DESC
        LIMIT ?
    ''', (limit,)).fetchall()
    conn.close()
    return [dict(player) for player in players]

def recommend_good_players(user_id, limit=5):
    """为战绩差的用户推荐厉害的玩家"""
    user = get_user_by_id(user_id)
    if not user:
        return []

    win_rate = user['win_count'] / (user['win_count'] + user['lose_count'] + 1) if user['win_count'] + user['lose_count'] > 0 else 0.5

    # 如果胜率低于50%，推荐厉害的玩家
    if win_rate < 0.5:
        conn = get_db_connection()
        recommended = conn.execute('''
            SELECT * FROM users
            WHERE role = 'user'
            AND id != ?
            AND id NOT IN (SELECT friend_id FROM friends WHERE user_id = ?)
            ORDER BY rating DESC
            LIMIT ?
        ''', (user_id, user_id, limit)).fetchall()
        conn.close()
        return [dict(player) for player in recommended]

    return []

def create_recommendation_message(user_id, recommended_players):
    """为用户创建推荐消息"""
    if not recommended_players:
        return

    player_names = ', '.join([p['username'] for p in recommended_players])
    message = f"系统推荐：你近期战绩不佳，以下是大神玩家可以带你上分：{player_names}"

    conn = get_db_connection()
    conn.execute(
        "INSERT INTO messages (user_id, message) VALUES (?, ?)",
        (user_id, message)
    )
    conn.commit()
    conn.close()

def get_messages(user_id):
    """获取用户消息"""
    conn = get_db_connection()
    messages = conn.execute('''
        SELECT * FROM messages
        WHERE user_id = ?
        ORDER BY created_at DESC
    ''', (user_id,)).fetchall()
    conn.close()
    return [dict(msg) for msg in messages]

def get_all_posts():
    """获取所有帖子（管理员用）"""
    conn = get_db_connection()
    posts = conn.execute('''
        SELECT posts.*, users.username, users.role as user_role
        FROM posts
        JOIN users ON posts.user_id = users.id
        ORDER BY posts.created_at DESC
    ''').fetchall()
    conn.close()
    return [dict(post) for post in posts]

if __name__ == "__main__":
    init_db()
