# -*- coding: utf-8 -*-

class BaseResponse:
    """统一响应结构"""
    
    @staticmethod
    def success(data=None, message='success'):
        return {
            'code': 0,
            'message': message,
            'data': data
        }
    
    @staticmethod
    def error(message, code=-1, data=None):
        return {
            'code': code,
            'message': message,
            'data': data
        }