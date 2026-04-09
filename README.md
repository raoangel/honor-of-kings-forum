# 南信大王者交流论坛

一个基于 Python Flask 的王者荣耀游戏交流论坛系统。

## 功能特性

### 1. 首页
- 社区动态帖子列表
- 发布战绩功能（支持记录击杀/死亡/助攻）
- 荣耀排行榜（显示段位积分和胜率）
- 论坛规则说明

### 2. 用户页面
- 用户信息展示（头像、积分、战绩、胜率）
- 好友列表
- 发布记录
- 系统消息通知

### 3. 管理员页面
- 用户管理（查看、删除用户）
- 帖子管理（查看、删除帖子）
- 论坛统计数据

### 4. 核心功能
- **发布战绩**: 记录游戏结果，自动更新用户积分（胜利+20分，失败-10分）
- **自动推荐**: 当用户胜率低于50%时，系统自动推荐高段位大神玩家
- **强制好友**: 好友申请自动通过，不可拒绝（增进玩家交流）

## 技术栈

- **后端**: Python Flask + SQLite
- **前端**: 原生 HTML5 + CSS3 + JavaScript（单页应用）

## 快速开始

### 安装依赖

```bash
cd honor_of_kings_forum
pip install flask werkzeug
```

### 运行应用

```bash
python app.py
```

访问 http://localhost:5000

### 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123 |

## 项目结构

```
honor_of_kings_forum/
├── app.py              # Flask应用主文件
├── database.py         # 数据库操作模块
├── requirements.txt    # Python依赖
├── templates/          # HTML模板
│   ├── base.html
│   ├── index.html
│   ├── user.html
│   ├── admin.html
│   ├── login.html
│   └── register.html
└── static/
    └── css/
        └── style.css
```

## 部署

- **在线访问**: https://2vxr6ebzic56.space.minimaxi.com
- **GitHub仓库**: https://github.com/raoangel/honor-of-kings-forum

## License

MIT License
