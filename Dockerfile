FROM python:3.9-slim

# 安装系统依赖（Pillow需要）
RUN apt-get update && apt-get install -y \
    gcc \
    libjpeg-dev \
    libfreetype6-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 复制依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目文件
COPY . .

# 创建必要目录
RUN mkdir -p instance logs

# 暴露端口
EXPOSE 80

# 启动命令
CMD ["python", "run.py"]