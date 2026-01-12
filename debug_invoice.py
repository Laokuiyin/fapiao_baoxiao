#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
调试发票解析脚本
用于查看发票文本内容和解析结果
"""

from app import create_app
from app.models import Invoice
from app.invoice_parser import InvoiceParser
import pdfplumber
import os

def debug_invoice(invoice_number):
    """调试特定发票的解析"""
    app = create_app()
    with app.app_context():
        invoice = Invoice.query.filter_by(invoice_number=invoice_number).first()

        if not invoice:
            print(f"未找到发票号: {invoice_number}")
            return

        if not invoice.file_path or not os.path.exists(invoice.file_path):
            print(f"文件不存在: {invoice.file_path}")
            return

        print(f"=" * 80)
        print(f"发票文件: {invoice.file_name}")
        print(f"发票号码: {invoice.invoice_number}")
        print(f"=" * 80)

        # 提取PDF文本内容
        try:
            with pdfplumber.open(invoice.file_path) as pdf:
                text = ''
                for page in pdf.pages:
                    text += page.extract_text() or ''

                print("\n【PDF文本内容】")
                print("-" * 80)
                print(text)
                print("-" * 80)

        except Exception as e:
            print(f"提取PDF文本失败: {e}")
            return

        # 解析发票
        print("\n【解析结果】")
        print("-" * 80)
        invoice_data = InvoiceParser.parse(invoice.file_path)
        print(f"发票号码: {invoice_data.get('invoice_number', '')}")
        print(f"发票代码: {invoice_data.get('invoice_code', '')}")
        print(f"开票日期: {invoice_data.get('invoice_date', '')}")
        print(f"销售方名称: {invoice_data.get('seller_name', '')}")
        print(f"销售方税号: {invoice_data.get('seller_tax_id', '')}")
        print(f"购买方名称: {invoice_data.get('buyer_name', '')}")
        print(f"购买方税号: {invoice_data.get('buyer_tax_id', '')}")
        print(f"价税合计: {invoice_data.get('total_amount', 0)}")
        print(f"税额: {invoice_data.get('tax_amount', 0)}")
        print(f"不含税金额: {invoice_data.get('amount_without_tax', 0)}")
        print(f"发票类型: {invoice_data.get('invoice_type', '')}")
        print("-" * 80)

        # 测试各种正则表达式
        print("\n【正则表达式测试】")
        print("-" * 80)

        # 测试销售方名称
        import re
        seller_patterns = [
            r'销售方名称[:：]\s*(.+?)(?:\n\s*销售方纳税人识别号|销售方纳税人识别号)',
            r'销售方名称[:：]\s*([^\n]+)',
            r'销售方\s*名称[:：]\s*(.+)',
        ]

        for i, pattern in enumerate(seller_patterns):
            match = re.search(pattern, text, re.DOTALL)
            if match:
                print(f"✓ 销售方匹配模式 {i+1}: {match.group(1).strip()}")
                break
        else:
            print("✗ 所有销售方匹配模式都失败")

        # 测试购买方名称
        buyer_patterns = [
            r'购买方名称[:：]\s*(.+?)(?:\n\s*购买方纳税人识别号|购买方纳税人识别号)',
            r'购买方名称[:：]\s*([^\n]+)',
            r'购买方\s*名称[:：]\s*(.+)',
        ]

        for i, pattern in enumerate(buyer_patterns):
            match = re.search(pattern, text, re.DOTALL)
            if match:
                print(f"✓ 购买方匹配模式 {i+1}: {match.group(1).strip()}")
                break
        else:
            print("✗ 所有购买方匹配模式都失败")

        print("-" * 80)

if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1:
        invoice_number = sys.argv[1]
        debug_invoice(invoice_number)
    else:
        # 默认调试那张红字发票
        debug_invoice('25317000002969899607')
