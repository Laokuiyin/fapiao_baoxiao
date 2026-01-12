import os
import re
import pdfplumber
from datetime import datetime

class InvoiceParser:
    """电子发票解析器，支持PDF和OFD格式"""

    @staticmethod
    def parse_pdf(file_path):
        """解析PDF格式发票"""
        result = {
            'invoice_number': '',
            'invoice_code': '',
            'invoice_date': '',
            'seller_name': '',
            'seller_tax_id': '',
            'buyer_name': '',
            'buyer_tax_id': '',
            'total_amount': 0.0,
            'tax_amount': 0.0,
            'amount_without_tax': 0.0,
            'invoice_type': '增值税电子普通发票'
        }

        try:
            with pdfplumber.open(file_path) as pdf:
                text = ''
                for page in pdf.pages:
                    text += page.extract_text() or ''

                # 提取发票号码
                invoice_no_match = re.search(r'发票号码[:：]\s*(\d+)', text)
                if invoice_no_match:
                    result['invoice_number'] = invoice_no_match.group(1)

                # 提取发票代码
                invoice_code_match = re.search(r'发票代码[:：]\s*(\d+)', text)
                if invoice_code_match:
                    result['invoice_code'] = invoice_code_match.group(1)

                # 提取开票日期
                date_match = re.search(r'开票日期[:：]\s*(\d{4}年\d{1,2}月\d{1,2}日|\d{4}-\d{1,2}-\d{1,2})', text)
                if date_match:
                    result['invoice_date'] = date_match.group(1)

                # 提取销售方和购买方名称 - 支持多种格式
                # 格式1: 购 名称：XXX 销 名称：YYY（购买方和销售方在同一行）
                both_match = re.search(r'购\s*名称[:：]\s*(.+?)\s*销\s*名称[:：]\s*(.+)', text)
                if both_match:
                    result['buyer_name'] = both_match.group(1).strip()
                    result['seller_name'] = both_match.group(2).strip()
                else:
                    # 格式2: 分别匹配购买方和销售方（支持多行）
                    buyer_match = re.search(r'购买方名称[:：]\s*(.+?)(?:\n\s*购买方纳税人识别号|购买方纳税人识别号|$)', text, re.DOTALL)
                    if buyer_match:
                        result['buyer_name'] = buyer_match.group(1).strip()

                    seller_match = re.search(r'销售方名称[:：]\s*(.+?)(?:\n\s*销售方纳税人识别号|销售方纳税人识别号|$)', text, re.DOTALL)
                    if seller_match:
                        result['seller_name'] = seller_match.group(1).strip()

                # 提取购买方和销售方纳税人识别号
                # 格式: 信 统一社会信用代码/纳税人识别号：XXX 信 统一社会信用代码/纳税人识别号：YYY
                tax_both_match = re.search(r'信\s*息?\s*统一社会信用代码/纳税人识别号[:：]\s*([A-Z0-9]+)\s+信\s*息?\s*统一社会信用代码/纳税人识别号[:：]\s*([A-Z0-9]+)', text)
                if tax_both_match:
                    result['buyer_tax_id'] = tax_both_match.group(1)
                    result['seller_tax_id'] = tax_both_match.group(2)
                else:
                    # 分别提取税号
                    seller_tax_match = re.search(r'销售方[副本]?\s*统一社会信用代码/纳税人识别号[:：]\s*([A-Z0-9]+)', text)
                    if not seller_tax_match:
                        seller_tax_match = re.search(r'销售方纳税人识别号[:：]\s*([A-Z0-9]+)', text)
                    if seller_tax_match:
                        result['seller_tax_id'] = seller_tax_match.group(1)

                    buyer_tax_match = re.search(r'购买方[副本]?\s*统一社会信用代码/纳税人识别号[:：]\s*([A-Z0-9]+)', text)
                    if not buyer_tax_match:
                        buyer_tax_match = re.search(r'购买方纳税人识别号[:：]\s*([A-Z0-9]+)', text)
                    if buyer_tax_match:
                        result['buyer_tax_id'] = buyer_tax_match.group(1)

                # 提取价税合计（含税金额）- 支持多种格式和负数
                total_match = re.search(r'价税合计(?:（大写）.*?（小写）)?\s*[￥¥]?\s*(-?[0-9,]+\.?\d*)', text)
                if not total_match:
                    total_match = re.search(r'价税合计[：:].*?￥?\s*(-?[0-9,]+\.?\d*)', text)
                if not total_match:
                    total_match = re.search(r'价税合计.*?[￥¥]\s*(-?[0-9,]+\.?\d*)', text)
                if total_match:
                    result['total_amount'] = float(total_match.group(1).replace(',', ''))

                # 提取税额 - 在表格中查找税额列，支持负数
                # 格式: "合 计 ¥5660.38 ¥339.62" 第一个金额是不含税，第二个是税额
                tax_match = re.search(r'合\s+计\s+[￥¥]-?[0-9,]+\.?\d*\s+[￥¥]\s*(-?[0-9,]+\.?\d*)', text)
                if not tax_match:
                    tax_match = re.search(r'税\s+额.*?[￥¥]\s*(-?[0-9,]+\.?\d*)', text, re.DOTALL)
                if not tax_match:
                    tax_match = re.search(r'税额[：:]\s*[￥¥]?\s*(-?[0-9,]+\.?\d*)', text)
                if tax_match:
                    result['tax_amount'] = float(tax_match.group(1).replace(',', ''))

                # 提取不含税金额，支持负数
                amount_match = re.search(r'合\s+计\s+[￥¥]\s*(-?[0-9,]+\.?\d*)', text)
                if not amount_match:
                    amount_match = re.search(r'合计[：:]\s*[￥¥]?\s*(-?[0-9,]+\.?\d*)', text)
                if amount_match:
                    result['amount_without_tax'] = float(amount_match.group(1).replace(',', ''))

                # 判断发票类型
                if '专用发票' in text:
                    result['invoice_type'] = '增值税电子专用发票'
                elif '普通发票' in text:
                    result['invoice_type'] = '增值税电子普通发票'

        except Exception as e:
            print(f"PDF解析错误: {e}")

        return result

    @staticmethod
    def parse_ofd(file_path):
        """解析OFD格式发票"""
        result = {
            'invoice_number': '',
            'invoice_code': '',
            'invoice_date': '',
            'seller_name': '',
            'seller_tax_id': '',
            'buyer_name': '',
            'buyer_tax_id': '',
            'total_amount': 0.0,
            'tax_amount': 0.0,
            'amount_without_tax': 0.0,
            'invoice_type': '增值税电子普通发票'
        }

        try:
            # 尝试使用 ofdparse 库
            from ofd import Ofd
            ofd_file = Ofd(file_path)

            # 提取文本内容
            text = ofd_file.get_text()

            # 使用相同的正则表达式提取信息
            invoice_no_match = re.search(r'发票号码[:：]\s*(\d+)', text)
            if invoice_no_match:
                result['invoice_number'] = invoice_no_match.group(1)

            invoice_code_match = re.search(r'发票代码[:：]\s*(\d+)', text)
            if invoice_code_match:
                result['invoice_code'] = invoice_code_match.group(1)

            date_match = re.search(r'开票日期[:：]\s*(\d{4}年\d{1,2}月\d{1,2}日|\d{4}-\d{1,2}-\d{1,2})', text)
            if date_match:
                result['invoice_date'] = date_match.group(1)

            seller_match = re.search(r'销售方名称[:：]\s*(.+?)(?:\n|销售方纳税人)', text)
            if seller_match:
                result['seller_name'] = seller_match.group(1).strip()

            seller_tax_match = re.search(r'销售方纳税人识别号[:：]\s*([A-Z0-9]+)', text)
            if seller_tax_match:
                result['seller_tax_id'] = seller_tax_match.group(1)

            buyer_match = re.search(r'购买方名称[:：]\s*(.+?)(?:\n|购买方纳税人)', text)
            if buyer_match:
                result['buyer_name'] = buyer_match.group(1).strip()

            buyer_tax_match = re.search(r'购买方纳税人识别号[:：]\s*([A-Z0-9]+)', text)
            if buyer_tax_match:
                result['buyer_tax_id'] = buyer_tax_match.group(1)

            total_match = re.search(r'价税合计[：:]\s*[￥¥]?\s*([0-9,]+\.?\d*)', text)
            if total_match:
                result['total_amount'] = float(total_match.group(1).replace(',', ''))

            tax_match = re.search(r'税额[：:]\s*[￥¥]?\s*([0-9,]+\.?\d*)', text)
            if tax_match:
                result['tax_amount'] = float(tax_match.group(1).replace(',', ''))

            amount_match = re.search(r'合计[：:]\s*[￥¥]?\s*([0-9,]+\.?\d*)', text)
            if amount_match:
                result['amount_without_tax'] = float(amount_match.group(1).replace(',', ''))

            if '专用发票' in text:
                result['invoice_type'] = '增值税电子专用发票'
            elif '普通发票' in text:
                result['invoice_type'] = '增值税电子普通发票'

        except ImportError:
            # 如果没有安装 ofdparse，尝试使用备用方案
            result = InvoiceParser._parse_ofd_fallback(file_path)
        except Exception as e:
            print(f"OFD解析错误: {e}")

        return result

    @staticmethod
    def _parse_ofd_fallback(file_path):
        """OFD解析备用方案"""
        result = {
            'invoice_number': '',
            'invoice_code': '',
            'invoice_date': '',
            'seller_name': '',
            'seller_tax_id': '',
            'buyer_name': '',
            'buyer_tax_id': '',
            'total_amount': 0.0,
            'tax_amount': 0.0,
            'amount_without_tax': 0.0,
            'invoice_type': '增值税电子普通发票'
        }

        # 从文件名提取发票号（备用方案）
        file_name = os.path.basename(file_path)
        name_without_ext = os.path.splitext(file_name)[0]
        result['invoice_number'] = name_without_ext

        return result

    @classmethod
    def parse(cls, file_path):
        """根据文件类型自动选择解析方法"""
        file_ext = os.path.splitext(file_path)[1].lower()

        if file_ext == '.pdf':
            return cls.parse_pdf(file_path)
        elif file_ext == '.ofd':
            return cls.parse_ofd(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {file_ext}")


def process_invoice_file(file_path, db_session):
    """处理发票文件并保存到数据库"""
    from app.models import Invoice
    import os

    file_name = os.path.basename(file_path)

    # 解析发票
    try:
        invoice_data = InvoiceParser.parse(file_path)

        # 检查发票号是否重复
        existing_invoice = db_session.query(Invoice).filter_by(
            invoice_number=invoice_data['invoice_number']
        ).first()

        status = 'normal'
        if existing_invoice:
            status = 'duplicate'

        # 创建发票记录
        invoice = Invoice(
            file_name=file_name,
            file_path=file_path,
            invoice_number=invoice_data['invoice_number'],
            invoice_code=invoice_data.get('invoice_code', ''),
            invoice_date=invoice_data.get('invoice_date', ''),
            seller_name=invoice_data.get('seller_name', ''),
            seller_tax_id=invoice_data.get('seller_tax_id', ''),
            buyer_name=invoice_data.get('buyer_name', ''),
            buyer_tax_id=invoice_data.get('buyer_tax_id', ''),
            total_amount=invoice_data.get('total_amount', 0),
            tax_amount=invoice_data.get('tax_amount', 0),
            amount_without_tax=invoice_data.get('amount_without_tax', 0),
            invoice_type=invoice_data.get('invoice_type', ''),
            status=status
        )

        db_session.add(invoice)
        db_session.commit()

        return invoice

    except Exception as e:
        db_session.rollback()
        print(f"处理发票文件失败: {e}")
        return None


def mark_invoice_as_deleted(file_path, db_session):
    """标记发票为已删除"""
    from app.models import Invoice

    invoice = db_session.query(Invoice).filter_by(file_path=file_path).first()
    if invoice:
        invoice.status = 'deleted'
        db_session.commit()
        return True
    return False
