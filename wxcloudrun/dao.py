# -*- coding: utf-8 -*-
from wxcloudrun import db
from wxcloudrun.model import User, NFCTag, PlayHistory, UserToken
from datetime import datetime
import uuid

class UserDAO:
    """用户数据访问对象"""
    
    @staticmethod
    def create_user(phone, password_hash, nickname='用户'):
        user_id = f"user_{int(datetime.now().timestamp())}_{phone[-4:]}"
        user = User(
            user_id=user_id,
            phone=phone,
            password_hash=password_hash,
            nickname=nickname
        )
        db.session.add(user)
        db.session.commit()
        return user
    
    @staticmethod
    def get_user_by_phone(phone):
        return User.query.filter_by(phone=phone, is_active=True).first()
    
    @staticmethod
    def get_user_by_user_id(user_id):
        return User.query.filter_by(user_id=user_id, is_active=True).first()
    
    @staticmethod
    def get_user_by_id(id):
        return User.query.get(id)

class NFCTagDAO:
    """NFC标签数据访问对象"""
    
    @staticmethod
    def get_tag(tag_id):
        return NFCTag.query.filter_by(tag_id=tag_id).first()
    
    @staticmethod
    def get_all_tags():
        return NFCTag.query.all()
    
    @staticmethod
    def create_or_update_tag(tag_id, video_url, updated_by, video_title='', description=''):
        tag = NFCTag.query.filter_by(tag_id=tag_id).first()
        if tag:
            tag.video_url = video_url
            tag.video_title = video_title
            tag.description = description
            tag.updated_by = updated_by
            tag.updated_at = int(datetime.now().timestamp())
        else:
            tag = NFCTag(
                tag_id=tag_id,
                video_url=video_url,
                video_title=video_title,
                description=description,
                updated_by=updated_by
            )
            db.session.add(tag)
        db.session.commit()
        return tag
    
    @staticmethod
    def delete_tag(tag_id):
        tag = NFCTag.query.filter_by(tag_id=tag_id).first()
        if tag:
            db.session.delete(tag)
            db.session.commit()
            return True
        return False

class PlayHistoryDAO:
    """播放历史数据访问对象"""
    
    @staticmethod
    def add_record(user_id, user_phone, tag_id, video_url, video_title=''):
        record = PlayHistory(
            record_id=uuid.uuid4().hex,
            user_id=user_id,
            user_phone=user_phone,
            tag_id=tag_id,
            video_url=video_url,
            video_title=video_title
        )
        db.session.add(record)
        db.session.commit()
        return record
    
    @staticmethod
    def get_user_history(user_id, page=1, page_size=20):
        query = PlayHistory.query.filter_by(user_id=user_id).order_by(
            PlayHistory.played_at.desc()
        )
        total = query.count()
        records = query.offset((page - 1) * page_size).limit(page_size).all()
        return total, records
    
    @staticmethod
    def get_all_history(page=1, page_size=50):
        query = PlayHistory.query.order_by(PlayHistory.played_at.desc())
        total = query.count()
        records = query.offset((page - 1) * page_size).limit(page_size).all()
        return total, records

class TokenDAO:
    """Token数据访问对象"""
    
    @staticmethod
    def create_token(user_id, expires_at):
        token = uuid.uuid4().hex
        user_token = UserToken(
            token=token,
            user_id=user_id,
            expires_at=expires_at
        )
        db.session.add(user_token)
        db.session.commit()
        return token
    
    @staticmethod
    def get_user_by_token(token):
        user_token = UserToken.query.filter_by(token=token).first()
        if not user_token:
            return None
        if user_token.expires_at < int(datetime.now().timestamp()):
            # Token已过期
            db.session.delete(user_token)
            db.session.commit()
            return None
        return UserDAO.get_user_by_user_id(user_token.user_id)
    
    @staticmethod
    def delete_token(token):
        user_token = UserToken.query.filter_by(token=token).first()
        if user_token:
            db.session.delete(user_token)
            db.session.commit()
            return True
        return False
    
    @staticmethod
    def delete_user_tokens(user_id):
        UserToken.query.filter_by(user_id=user_id).delete()
        db.session.commit()