from flask import Blueprint, request, jsonify, render_template, session, redirect, url_for
from functools import wraps

bp = Blueprint('auth', __name__)

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password', '')

        # 简单的 admin 认证，密码为空
        if username == 'admin' and password == '':
            session['logged_in'] = True
            session['username'] = 'admin'
            return jsonify({'success': True, 'message': '登录成功'})
        else:
            return jsonify({'success': False, 'message': '用户名或密码错误'})

    return render_template('login.html')

@bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True, 'message': '已退出登录'})

@bp.route('/status', methods=['GET'])
def status():
    return jsonify({
        'logged_in': 'logged_in' in session,
        'username': session.get('username', '')
    })
