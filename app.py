from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
import json
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
socketio = SocketIO(app, cors_allowed_origins="*")

# 存储在线用户
online_users = {}
# 存储服务器配置
servers = []
# 加载服务器配置
def load_servers():
    global servers
    if os.path.exists('config.json'):
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
            servers = config.get('servers', [{'name': '本地服务器', 'url': 'http://localhost:5000'}])
    else:
        # 默认服务器配置
        servers = [{'name': '本地服务器', 'url': 'http://localhost:5000'}]
        # 创建默认配置文件
        with open('config.json', 'w', encoding='utf-8') as f:
            json.dump({'servers': servers}, f, ensure_ascii=False, indent=2)

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login')
def login():
    return render_template('login.html', servers=servers)

@app.route('/chat')
def chat():
    nickname = request.args.get('nickname')
    server = request.args.get('server')
    if not nickname or not server:
        return redirect(url_for('login'))
    return render_template('chat.html', nickname=nickname, server=server)

@app.route('/check_nickname', methods=['POST'])
def check_nickname():
    nickname = request.json.get('nickname')
    is_valid = nickname not in online_users
    return jsonify({'valid': is_valid})

@socketio.on('connect')
def handle_connect():
    print('Client connected')

@socketio.on('disconnect')
def handle_disconnect():
    sid = request.sid
    for nickname, user_sid in online_users.items():
        if user_sid == sid:
            del online_users[nickname]
            emit('user_left', {'nickname': nickname}, broadcast=True)
            emit('update_users', list(online_users.keys()), broadcast=True)
            break

@socketio.on('join')
def handle_join(data):
    nickname = data['nickname']
    online_users[nickname] = request.sid
    join_room('chat_room')
    emit('user_joined', {'nickname': nickname}, room='chat_room')
    emit('update_users', list(online_users.keys()), room='chat_room')

@socketio.on('leave')
def handle_leave(data):
    nickname = data['nickname']
    if nickname in online_users:
        del online_users[nickname]
    leave_room('chat_room')
    emit('user_left', {'nickname': nickname}, broadcast=True)
    emit('update_users', list(online_users.keys()), broadcast=True)

import urllib.parse

@socketio.on('send_message')
def handle_message(data):
    nickname = data['nickname']
    message = data['message']
    # 检查是否是@电影命令
    if message.startswith('@电影'):
        parts = message.split(' ', 1)
        if len(parts) > 1:
            movie_url = parts[1].strip()
            # 对电影URL进行编码
            encoded_url = urllib.parse.quote(movie_url)
            # 构建解析后的URL
            parsed_url = f"http://jx.playerjy.com/?url={encoded_url}"
            print(f"处理电影请求: {movie_url} -> {parsed_url}")  # 添加日志用于调试
            # 发送带有iframe的消息
            emit('new_message', {
                'nickname': nickname,
                'message': f'@电影 {movie_url}',
                'type': 'movie',
                'movie_url': parsed_url
            }, room='chat_room')
            return
        else:
            # 如果没有提供URL，发送提示消息
            emit('new_message', {
                'nickname': '系统',
                'message': '请使用@电影+空格+电影链接的格式',
                'type': 'text'
            }, room='chat_room')
            return
    # 检查是否是@川小农命令
    elif message.startswith('@川小农'):
        # 这里只是简单地回复一条消息，实际应用中应该连接到AI模型
        emit('new_message', {
            'nickname': '系统',
            'message': '川小农AI功能将在后期实现',
            'type': 'text'
        }, room='chat_room')
        return
    # 处理普通消息
    emit('new_message', {
        'nickname': nickname,
        'message': message,
        'type': 'text'
    }, room='chat_room')

if __name__ == '__main__':
    load_servers()
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)