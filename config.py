# -*- coding: utf-8 -*-
import os
import time

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    # 基础配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here-change-in-production'
    
    # 数据库配置（使用SQLite，文件存储在实例文件夹）
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'instance', 'app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # 验证码配置
    CAPTCHA_EXPIRE_SECONDS = 300  # 5分钟有效期
    CAPTCHA_LENGTH = 4
    
    # Token有效期（秒）
    TOKEN_EXPIRE_SECONDS = 7 * 24 * 3600  # 7天
    
    # 管理员默认账号（请修改！）
    ADMIN_PHONE = '13800000000'
    ADMIN_PASSWORD = 'admin123'
    
    # 分页配置
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100
    
    # 日志配置
    LOG_LEVEL = 'INFO'
    LOG_FILE = 'logs/app.log'

class DevelopmentConfig(Config):
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    DEBUG = False
    TESTING = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}