# -*- coding: utf-8 -*-
import os
from wxcloudrun import app

if __name__ == '__main__':
    # 获取环境变量
    host = os.environ.get('FLASK_HOST', '0.0.0.0')
    port = int(os.environ.get('FLASK_PORT', 80))
    debug = os.environ.get('FLASK_ENV', 'development') == 'development'

    app.run(host=host, port=port, debug=debug)