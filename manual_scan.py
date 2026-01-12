#!/usr/bin/env python3
"""手动扫描并处理invoices目录中的现有发票文件"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.invoice_parser import process_invoice_file
from app.models import db, Invoice
from app.config import Config

def scan_existing_files():
    """扫描并处理现有文件"""
    invoice_dir = Config.INVOICE_DIR
    print(f"扫描目录: {invoice_dir}")

    with app.app_context():
        # 统计
        total = 0
        success = 0
        skipped = 0
        failed = 0

        for file_name in os.listdir(invoice_dir):
            file_path = os.path.join(invoice_dir, file_name)

            if not os.path.isfile(file_path):
                continue

            file_ext = os.path.splitext(file_path)[1].lower()

            if file_ext not in ['.pdf', '.ofd']:
                print(f"跳过非发票文件: {file_name}")
                skipped += 1
                continue

            total += 1

            # 检查数据库中是否已存在
            existing = Invoice.query.filter_by(file_path=file_path).first()
            if existing:
                print(f"[已存在] {file_name} -> 发票号: {existing.invoice_number}")
                skipped += 1
                continue

            # 处理文件
            print(f"[处理中] {file_name}...")
            try:
                invoice = process_invoice_file(file_path, db.session)
                if invoice:
                    print(f"  成功! 发票号: {invoice.invoice_number}, 金额: ¥{invoice.total_amount}")
                    success += 1
                else:
                    print(f"  失败: 无法解析文件")
                    failed += 1
            except Exception as e:
                print(f"  错误: {e}")
                failed += 1

        print(f"\n扫描完成:")
        print(f"  总文件数: {total}")
        print(f"  处理成功: {success}")
        print(f"  已存在/跳过: {skipped}")
        print(f"  处理失败: {failed}")

if __name__ == '__main__':
    app = create_app()
    scan_existing_files()
