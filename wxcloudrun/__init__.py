# -*- coding: utf-8 -*-
import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

# 创建数据库对象
db = SQLAlchemy()

def create_app(config_name='default'):
    """应用工厂函数"""
    app = Flask(__name__)
    
    # 加载配置
    from config import config
    app.config.from_object(config[config_name])
    
    # 确保instance文件夹存在
    instance_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance')
    os.makedirs(instance_path, exist_ok=True)

    # 初始化扩展
    db.init_app(app)
    CORS(app, resources={r"/*": {"origins": "*"}})

    # 配置日志
    setup_logging(app)

    return app

def setup_logging(app):
    """配置日志"""
    if not app.debug:
        # 确保日志目录存在
        log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
        os.makedirs(log_dir, exist_ok=True)

        # 文件日志
        file_handler = RotatingFileHandler(
            os.path.join(log_dir, 'app.log'),
            maxBytes=1024 * 1024 * 10,  # 10MB
            backupCount=10
        )
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)

        app.logger.setLevel(logging.INFO)
        app.logger.info('应用启动')

# 创建应用实例
app = create_app(os.environ.get('FLASK_ENV', 'default'))

# 导入模型（必须在db创建之后，但在创建表之前）
from wxcloudrun.model import User, NFCTag, PlayHistory, UserToken

# 在应用上下文中创建表和初始化数据
with app.app_context():
    # 创建所有数据库表
    db.create_all()
    print("✅ 数据库表创建成功！")

    # 验证表是否创建
    from sqlalchemy import inspect
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()
    print(f"📋 已创建的表: {tables}")

    # 导入并执行初始化数据（放在表创建之后）
    from wxcloudrun import views
    views.init_default_data()