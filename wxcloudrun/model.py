# -*- coding: utf-8 -*-
from datetime import datetime
from wxcloudrun import db

class User(db.Model):
    """用户表"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(11), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(128), nullable=False)
    nickname = db.Column(db.String(64), default='用户')
    avatar = db.Column(db.String(256), default='')
    is_admin = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.Integer, default=lambda: int(datetime.now().timestamp()))
    updated_at = db.Column(db.Integer, default=lambda: int(datetime.now().timestamp()), 
                           onupdate=lambda: int(datetime.now().timestamp()))
    
    def to_dict(self):
        return {
            'user_id': self.user_id,
            'phone': self.phone,
            'nickname': self.nickname,
            'avatar': self.avatar,
            'is_admin': self.is_admin,
            'created_at': self.created_at
        }

class NFCTag(db.Model):
    """NFC标签表"""
    __tablename__ = 'nfc_tags'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tag_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    video_url = db.Column(db.String(512), nullable=False)
    video_title = db.Column(db.String(128), default='')
    description = db.Column(db.String(256), default='')
    updated_by = db.Column(db.String(64), nullable=False)
    updated_at = db.Column(db.Integer, default=lambda: int(datetime.now().timestamp()),
                           onupdate=lambda: int(datetime.now().timestamp()))
    created_at = db.Column(db.Integer, default=lambda: int(datetime.now().timestamp()))
    
    def to_dict(self):
        return {
            'tag_id': self.tag_id,
            'video_url': self.video_url,
            'video_title': self.video_title,
            'description': self.description,
            'updated_by': self.updated_by,
            'updated_at': self.updated_at
        }

class PlayHistory(db.Model):
    """播放历史表"""
    __tablename__ = 'play_history'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    record_id = db.Column(db.String(32), unique=True, nullable=False, index=True)
    user_id = db.Column(db.String(64), nullable=False, index=True)
    user_phone = db.Column(db.String(11), nullable=False)
    tag_id = db.Column(db.String(64), nullable=False, index=True)
    video_url = db.Column(db.String(512), nullable=False)
    video_title = db.Column(db.String(128), default='')
    played_at = db.Column(db.Integer, default=lambda: int(datetime.now().timestamp()), index=True)
    
    def to_dict(self):
        return {
            'record_id': self.record_id,
            'user_id': self.user_id,
            'user_phone': self.user_phone,
            'tag_id': self.tag_id,
            'video_url': self.video_url,
            'video_title': self.video_title,
            'played_at': self.played_at
        }

class UserToken(db.Model):
    """用户Token表"""
    __tablename__ = 'user_tokens'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(db.String(64), nullable=False, index=True)
    expires_at = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.Integer, default=lambda: int(datetime.now().timestamp()))
    
    def to_dict(self):
        return {
            'token': self.token,
            'user_id': self.user_id,
            'expires_at': self.expires_at
        }