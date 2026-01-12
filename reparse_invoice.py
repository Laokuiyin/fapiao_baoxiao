#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
重新解析发票脚本
用于重新解析已有的发票文件，更新数据库中的发票信息
"""

from app import create_app, db
from app.models import Invoice
from app.invoice_parser import InvoiceParser
import os

def reparse_all_invoices():
    """重新解析所有发票"""
    app = create_app()
    with app.app_context():
        invoices = Invoice.query.all()
        print(f"找到 {len(invoices)} 张发票，开始重新解析...")

        success_count = 0
        failed_count = 0

        for invoice in invoices:
            if not invoice.file_path or not os.path.exists(invoice.file_path):
                print(f"跳过 {invoice.invoice_number}: 文件不存在")
                continue

            try:
                print(f"正在解析: {invoice.invoice_number} ({invoice.file_name})")
                invoice_data = InvoiceParser.parse(invoice.file_path)

                # 更新发票信息
                invoice.invoice_code = invoice_data.get('invoice_code', '')
                invoice.invoice_date = invoice_data.get('invoice_date', '')
                invoice.seller_name = invoice_data.get('seller_name', '')
                invoice.seller_tax_id = invoice_data.get('seller_tax_id', '')
                invoice.buyer_name = invoice_data.get('buyer_name', '')
                invoice.buyer_tax_id = invoice_data.get('buyer_tax_id', '')
                invoice.total_amount = invoice_data.get('total_amount', 0)
                invoice.tax_amount = invoice_data.get('tax_amount', 0)
                invoice.amount_without_tax = invoice_data.get('amount_without_tax', 0)
                invoice.invoice_type = invoice_data.get('invoice_type', '')

                success_count += 1
                print(f"  ✓ 成功: 销售方={invoice.seller_name}, 购买方={invoice.buyer_name}, 金额={invoice.total_amount}")

            except Exception as e:
                failed_count += 1
                print(f"  ✗ 失败: {str(e)}")

        db.session.commit()
        print(f"\n解析完成！成功: {success_count}, 失败: {failed_count}")

def reparse_invoice_by_number(invoice_number):
    """根据发票号重新解析特定发票"""
    app = create_app()
    with app.app_context():
        invoice = Invoice.query.filter_by(invoice_number=invoice_number).first()

        if not invoice:
            print(f"未找到发票号: {invoice_number}")
            return

        if not invoice.file_path or not os.path.exists(invoice.file_path):
            print(f"文件不存在: {invoice.file_path}")
            return

        try:
            print(f"正在重新解析发票: {invoice_number}")
            invoice_data = InvoiceParser.parse(invoice.file_path)

            # 更新发票信息
            invoice.seller_name = invoice_data.get('seller_name', '')
            invoice.buyer_name = invoice_data.get('buyer_name', '')
            invoice.total_amount = invoice_data.get('total_amount', 0)
            invoice.tax_amount = invoice_data.get('tax_amount', 0)
            invoice.amount_without_tax = invoice_data.get('amount_without_tax', 0)
            invoice.invoice_code = invoice_data.get('invoice_code', '')
            invoice.invoice_date = invoice_data.get('invoice_date', '')
            invoice.invoice_type = invoice_data.get('invoice_type', '')

            db.session.commit()

            print(f"✓ 重新解析成功！")
            print(f"  发票号码: {invoice.invoice_number}")
            print(f"  销售方: {invoice.seller_name}")
            print(f"  购买方: {invoice.buyer_name}")
            print(f"  价税合计: {invoice.total_amount}")
            print(f"  税额: {invoice.tax_amount}")
            print(f"  不含税金额: {invoice.amount_without_tax}")

        except Exception as e:
            print(f"✗ 解析失败: {str(e)}")
            db.session.rollback()

if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1:
        # 重新解析特定发票
        invoice_number = sys.argv[1]
        reparse_invoice_by_number(invoice_number)
    else:
        # 重新解析所有发票
        print("警告：这将重新解析所有发票，可能需要一些时间...")
        confirm = input("确定要继续吗？(y/n): ")
        if confirm.lower() == 'y':
            reparse_all_invoices()
        else:
            print("已取消")
