import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    BASE_DIR = BASE_DIR
    INVOICE_DIR = os.path.join(BASE_DIR, 'invoices')
    DATABASE_PATH = os.path.join(BASE_DIR, 'instance', 'fapiao.db')
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{DATABASE_PATH}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

# 创建必要的目录
os.makedirs(Config.INVOICE_DIR, exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)
