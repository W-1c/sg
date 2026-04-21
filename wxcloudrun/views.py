# -*- coding: utf-8 -*-
import hashlib
import random
import string
import base64
import time
from io import BytesIO
from functools import wraps
from flask import request, g, session
from PIL import Image, ImageDraw, ImageFont

from wxcloudrun import app, db
from wxcloudrun.response import BaseResponse
from wxcloudrun.dao import UserDAO, NFCTagDAO, PlayHistoryDAO, TokenDAO
from wxcloudrun.model import User

# ========== 验证码存储（简单方案，生产环境建议用Redis） ==========
captcha_store = {}

def generate_captcha_text(length=4):
    """生成随机验证码"""
    characters = string.ascii_uppercase + string.digits
    # 排除容易混淆的字符
    characters = characters.replace('0', '').replace('O', '').replace('I', '').replace('1', '')
    return ''.join(random.choices(characters, k=length))

def create_captcha_image(text):
    """生成验证码图片并返回base64"""
    width, height = 120, 40
    image = Image.new('RGB', (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(image)
    
    # 干扰线
    for _ in range(3):
        x1 = random.randint(0, width)
        y1 = random.randint(0, height)
        x2 = random.randint(0, width)
        y2 = random.randint(0, height)
        draw.line([(x1, y1), (x2, y2)], fill=(100, 100, 100), width=1)
    
    # 干扰点
    for _ in range(50):
        x = random.randint(0, width)
        y = random.randint(0, height)
        draw.point((x, y), fill=(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))
    
    # 绘制文字
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
    except:
        font = ImageFont.load_default()
    
    for i, char in enumerate(text):
        x = 10 + i * 25
        y = random.randint(5, 15)
        draw.text((x, y), char, fill=(random.randint(0, 100), random.randint(0, 100), random.randint(0, 100)), font=font)
    
    # 转base64
    buffer = BytesIO()
    image.save(buffer, format='PNG')
    img_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    return f"data:image/png;base64,{img_base64}"

def verify_captcha(session_id, user_input):
    """验证验证码"""
    if not session_id or not user_input:
        return False
    stored = captcha_store.get(session_id)
    if not stored:
        return False
    if stored['expires_at'] < int(time.time()):
        del captcha_store[session_id]
        return False
    is_valid = stored['code'].upper() == user_input.upper()
    if is_valid:
        del captcha_store[session_id]
    return is_valid

def hash_password(password):
    """密码加密"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, hashed):
    """验证密码"""
    return hash_password(password) == hashed

# ========== 认证装饰器 ==========
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '')
        if token.startswith('Bearer '):
            token = token[7:]
        
        if not token:
            return BaseResponse.error('请先登录', 401)
        
        user = TokenDAO.get_user_by_token(token)
        if not user:
            return BaseResponse.error('登录已过期，请重新登录', 401)
        
        g.current_user = user
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if not g.current_user.is_admin:
            return BaseResponse.error('需要管理员权限', 403)
        return f(*args, **kwargs)
    return decorated

# ========== 初始化默认数据 ==========
def init_default_data():
    """初始化默认管理员和NFC标签"""
    # 创建管理员账号
    admin = UserDAO.get_user_by_phone(app.config['ADMIN_PHONE'])
    if not admin:
        UserDAO.create_user(
            phone=app.config['ADMIN_PHONE'],
            password_hash=hash_password(app.config['ADMIN_PASSWORD']),
            nickname='管理员'
        )
        # 设置为管理员
        admin = UserDAO.get_user_by_phone(app.config['ADMIN_PHONE'])
        if admin:
            admin.is_admin = True
            db.session.commit()
    
    # 创建默认NFC标签
    default_tags = {
        'TAG_001': 'https://sample-videos.com/video123/mp4/720/big_buck_bunny_720p_1mb.mp4',
        'TAG_ABC123': 'https://sample-videos.com/video123/mp4/720/big_buck_bunny_720p_1mb.mp4'
    }
    for tag_id, video_url in default_tags.items():
        existing = NFCTagDAO.get_tag(tag_id)
        if not existing:
            NFCTagDAO.create_or_update_tag(tag_id, video_url, 'system', '示例视频', '这是一个默认示例视频')

# ========== API接口 ==========

@app.route('/health', methods=['GET'])
def health():
    """健康检查"""
    return BaseResponse.success({'status': 'ok'})

# ---------- 验证码 ----------
@app.route('/captcha', methods=['GET'])
def get_captcha():
    """获取验证码图片"""
    session_id = request.args.get('session_id', str(int(time.time() * 1000)))
    text = generate_captcha_text(app.config['CAPTCHA_LENGTH'])
    
    captcha_store[session_id] = {
        'code': text,
        'expires_at': int(time.time()) + app.config['CAPTCHA_EXPIRE_SECONDS']
    }
    
    img_data = create_captcha_image(text)
    return Base_response.success({
        'captcha_image': img_data,
        'session_id': session_id
    })

# ---------- 用户认证 ----------
@app.route('/auth/register', methods=['POST'])
def register():
    """用户注册"""
    data = request.get_json()
    phone = data.get('phone', '').strip()
    password = data.get('password', '')
    nickname = data.get('nickname', '用户')
    captcha = data.get('captcha', '')
    session_id = data.get('session_id', '')
    
    # 参数校验
    if not phone or not password:
        return BaseResponse.error('手机号和密码不能为空', 400)
    
    if len(phone) != 11 or not phone.isdigit():
        return BaseResponse.error('请输入正确的手机号', 400)
    
    if len(password) < 6:
        return BaseResponse.error('密码长度至少6位', 400)
    
    # 验证码校验
    if not verify_captcha(session_id, captcha):
        return BaseResponse.error('验证码错误或已过期', 400)
    
    # 检查手机号是否已注册
    existing = UserDAO.get_user_by_phone(phone)
    if existing:
        return BaseResponse.error('该手机号已注册', 400)
    
    # 创建用户
    user = UserDAO.create_user(phone, hash_password(password), nickname)
    
    # 生成Token
    expires_at = int(time.time()) + app.config['TOKEN_EXPIRE_SECONDS']
    token = TokenDAO.create_token(user.user_id, expires_at)
    
    return BaseResponse.success({
        'token': token,
        'user': user.to_dict()
    })

@app.route('/auth/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json()
    phone = data.get('phone', '').strip()
    password = data.get('password', '')
    
    if not phone or not password:
        return BaseResponse.error('手机号和密码不能为空', 400)
    
    user = UserDAO.get_user_by_phone(phone)
    if not user or not verify_password(password, user.password_hash):
        return BaseResponse.error('手机号或密码错误', 401)
    
    if not user.is_active:
        return BaseResponse.error('账号已被禁用', 403)
    
    # 生成Token
    expires_at = int(time.time()) + app.config['TOKEN_EXPIRE_SECONDS']
    token = TokenDAO.create_token(user.user_id, expires_at)
    
    return BaseResponse.success({
        'token': token,
        'user': user.to_dict()
    })

@app.route('/auth/me', methods=['GET'])
@login_required
def get_me():
    """获取当前用户信息"""
    return BaseResponse.success(g.current_user.to_dict())

@app.route('/auth/logout', methods=['POST'])
@login_required
def logout():
    """退出登录"""
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    TokenDAO.delete_token(token)
    return BaseResponse.success(None, '已退出登录')

@app.route('/auth/update_profile', methods=['PUT'])
@login_required
def update_profile():
    """更新用户资料"""
    data = request.get_json()
    nickname = data.get('nickname')
    avatar = data.get('avatar')
    
    if nickname:
        g.current_user.nickname = nickname
    if avatar:
        g.current_user.avatar = avatar
    
    db.session.commit()
    return BaseResponse.success(g.current_user.to_dict())

# ---------- NFC视频 ----------
@app.route('/get_video', methods=['GET'])
@login_required
def get_video():
    """根据NFC标签ID获取视频URL（同时记录播放历史）"""
    tag_id = request.args.get('id', '').strip()
    
    if not tag_id:
        return BaseResponse.error('缺少标签ID', 400)
    
    tag = NFCTagDAO.get_tag(tag_id)
    if not tag:
        return BaseResponse.error('未找到该标签，请联系管理员', 404)
    
    # 记录播放历史
    PlayHistoryDAO.add_record(
        user_id=g.current_user.user_id,
        user_phone=g.current_user.phone,
        tag_id=tag_id,
        video_url=tag.video_url,
        video_title=tag.video_title
    )
    
    return BaseResponse.success({
        'video_url': tag.video_url,
        'video_title': tag.video_title,
        'tag_id': tag_id,
        'description': tag.description
    })

@app.route('/update_video', methods=['POST'])
@admin_required
def update_video():
    """管理员：修改NFC标签绑定的视频"""
    data = request.get_json()
    tag_id = data.get('id', '').strip()
    video_url = data.get('video_url', '').strip()
    video_title = data.get('video_title', '')
    description = data.get('description', '')
    
    if not tag_id or not video_url:
        return BaseResponse.error('缺少标签ID或视频地址', 400)
    
    # 简单的URL格式验证
    if not video_url.startswith(('http://', 'https://')):
        return BaseResponse.error('视频地址格式不正确', 400)
    
    tag = NFCTagDAO.create_or_update_tag(
        tag_id=tag_id,
        video_url=video_url,
        updated_by=g.current_user.user_id,
        video_title=video_title,
        description=description
    )
    
    return BaseResponse.success(tag.to_dict(), '视频已更新')

@app.route('/tags', methods=['GET'])
@admin_required
def get_all_tags():
    """管理员：获取所有NFC标签配置"""
    tags = NFCTagDAO.get_all_tags()
    return BaseResponse.success([tag.to_dict() for tag in tags])

@app.route('/tags/<tag_id>', methods=['DELETE'])
@admin_required
def delete_tag(tag_id):
    """管理员：删除NFC标签配置"""
    if NFCTagDAO.delete_tag(tag_id):
        return BaseResponse.success(None, '标签已删除')
    return BaseResponse.error('标签不存在', 404)

# ---------- 历史记录 ----------
@app.route('/history', methods=['GET'])
@login_required
def get_my_history():
    """获取当前用户的播放历史"""
    page = int(request.args.get('page', 1))
    page_size = min(int(request.args.get('page_size', app.config['DEFAULT_PAGE_SIZE'])), 
                    app.config['MAX_PAGE_SIZE'])
    
    total, records = PlayHistoryDAO.get_user_history(g.current_user.user_id, page, page_size)
    
    return BaseResponse.success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    })

@app.route('/admin/history', methods=['GET'])
@admin_required
def get_all_history():
    """管理员：获取所有用户的播放历史"""
    page = int(request.args.get('page', 1))
    page_size = min(int(request.args.get('page_size', 50)), app.config['MAX_PAGE_SIZE'])
    
    total, records = PlayHistoryDAO.get_all_history(page, page_size)
    
    return BaseResponse.success({
        'total': total,
        'page': page,
        'page_size': page_size,
        'records': [r.to_dict() for r in records]
    })

@app.route('/admin/stats', methods=['GET'])
@admin_required
def get_stats():
    """管理员：获取统计数据"""
    from wxcloudrun.model import User
    
    user_count = User.query.count()
    tag_count = NFCTagDAO.get_all_tags().__len__()
    history_count = PlayHistoryDAO.get_all_history(1, 10000)[0]
    
    return BaseResponse.success({
        'user_count': user_count,
        'tag_count': tag_count,
        'play_count': history_count
    })