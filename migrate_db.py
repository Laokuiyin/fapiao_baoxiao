#!/usr/bin/env python3
"""
数据库迁移脚本
用于添加 reimbursements 表的 description 字段
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.models import db

def migrate():
    """执行数据库迁移"""
    app = create_app()

    with app.app_context():
        # 检查字段是否已存在
        from sqlalchemy import inspect, text
        inspector = inspect(db.engine)
        columns = [col['name'] for col in inspector.get_columns('reimbursements')]

        if 'description' in columns:
            print("字段 description 已存在，无需迁移")
            return

        # 添加字段
        print("正在添加 reimbursements.description 字段...")
        with db.engine.connect() as conn:
            conn.execute(text('ALTER TABLE reimbursements ADD COLUMN description VARCHAR(200)'))
            conn.commit()
        print("✓ 迁移完成！")

        # 验证
        inspector = inspect(db.engine)
        columns = [col['name'] for col in inspector.get_columns('reimbursements')]
        if 'description' in columns:
            print("✓ 字段添加成功！")
        else:
            print("✗ 字段添加失败，请检查")
            sys.exit(1)

if __name__ == '__main__':
    migrate()
