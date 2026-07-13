# FineLab 研帆 Dockerfile
FROM python:3.12-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目文件
COPY . .

# 创建 uploads 目录
RUN mkdir -p uploads

# 端口
EXPOSE 8005

# 启动
CMD ["python", "main.py"]
