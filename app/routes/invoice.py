from flask import Blueprint, request, jsonify, send_file
from app.models import db, Invoice, Department, Employee
from app.routes import login_required
from werkzeug.utils import secure_filename
import datetime
import os

bp = Blueprint('invoices', __name__)

@bp.route('', methods=['GET'])
@login_required
def list_invoices():
    # 获取查询参数
    department_id = request.args.get('department_id', type=int)
    status = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)

    # 构建查询
    query = Invoice.query

    if department_id:
        query = query.filter_by(department_id=department_id)

    if status:
        query = query.filter_by(status=status)

    # 按创建时间倒序
    query = query.order_by(Invoice.created_at.desc())

    # 分页
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [inv.to_dict() for inv in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    })

@bp.route('/<int:invoice_id>', methods=['GET'])
@login_required
def get_invoice(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    return jsonify(invoice.to_dict())

@bp.route('/<int:invoice_id>/file', methods=['GET'])
@login_required
def get_invoice_file(invoice_id):
    """获取发票文件"""
    invoice = Invoice.query.get_or_404(invoice_id)

    if not invoice.file_path:
        return jsonify({'success': False, 'message': '发票文件不存在'}), 404

    if not os.path.exists(invoice.file_path):
        return jsonify({'success': False, 'message': '发票文件已被删除'}), 404

    try:
        # 获取文件扩展名
        file_ext = os.path.splitext(invoice.file_path)[1].lower()

        # 根据文件类型设置MIME类型
        if file_ext == '.pdf':
            mimetype = 'application/pdf'
        elif file_ext == '.ofd':
            mimetype = 'application/ofd'
        else:
            mimetype = 'application/octet-stream'

        return send_file(
            invoice.file_path,
            mimetype=mimetype,
            as_attachment=False,
            download_name=invoice.file_name
        )
    except Exception as e:
        return jsonify({'success': False, 'message': f'读取文件失败: {str(e)}'}), 500

@bp.route('/<int:invoice_id>', methods=['PUT'])
@login_required
def update_invoice(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    data = request.get_json()

    department_id = data.get('department_id')
    employee_id = data.get('employee_id')

    # 验证部门和人员是否存在
    if department_id:
        dept = Department.query.get(department_id)
        if not dept:
            return jsonify({'success': False, 'message': '指定的部门不存在'})

    if employee_id:
        emp = Employee.query.get(employee_id)
        if not emp:
            return jsonify({'success': False, 'message': '指定的人员不存在'})

    invoice.department_id = department_id
    invoice.employee_id = employee_id
    invoice.updated_at = datetime.datetime.now()
    db.session.commit()

    return jsonify({'success': True, 'data': invoice.to_dict()})

@bp.route('/<int:invoice_id>', methods=['DELETE'])
@login_required
def delete_invoice(invoice_id):
    """删除单个发票"""
    invoice = Invoice.query.get_or_404(invoice_id)

    # 检查发票是否已报销
    if invoice.status == 'reimbursed':
        return jsonify({
            'success': False,
            'message': '该发票已报销，无法删除。请先删除对应的报销记录。'
        }), 400

    # 删除文件
    try:
        if invoice.file_path and os.path.exists(invoice.file_path):
            os.remove(invoice.file_path)
    except Exception as e:
        print(f"删除文件失败: {e}")

    # 删除数据库记录
    db.session.delete(invoice)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': '发票删除成功'
    })

@bp.route('/batch-delete', methods=['DELETE'])
@login_required
def batch_delete_invoices():
    """批量删除发票"""
    data = request.get_json()
    invoice_ids = data.get('invoice_ids', [])

    if not invoice_ids:
        return jsonify({
            'success': False,
            'message': '请选择要删除的发票'
        }), 400

    # 查询要删除的发票
    invoices = Invoice.query.filter(Invoice.id.in_(invoice_ids)).all()

    # 检查是否有已报销的发票
    reimbursed_invoices = [inv for inv in invoices if inv.status == 'reimbursed']
    if reimbursed_invoices:
        invoice_numbers = [inv.invoice_number for inv in reimbursed_invoices]
        return jsonify({
            'success': False,
            'message': f'以下发票已报销，无法删除：{", ".join(invoice_numbers)}。请先删除对应的报销记录。'
        }), 400

    # 删除文件和数据库记录
    deleted_count = 0
    for invoice in invoices:
        try:
            # 删除文件
            if invoice.file_path and os.path.exists(invoice.file_path):
                os.remove(invoice.file_path)

            # 删除数据库记录
            db.session.delete(invoice)
            deleted_count += 1
        except Exception as e:
            print(f"删除发票 {invoice.id} 失败: {e}")

    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'成功删除 {deleted_count} 条发票'
    })

@bp.route('/batch-update', methods=['PUT'])
@login_required
def batch_update_invoices():
    data = request.get_json()
    invoice_ids = data.get('invoice_ids', [])
    department_id = data.get('department_id')
    employee_id = data.get('employee_id')

    if not invoice_ids:
        return jsonify({'success': False, 'message': '请选择要更新的发票'})

    # 验证部门和人员是否存在
    if department_id:
        dept = Department.query.get(department_id)
        if not dept:
            return jsonify({'success': False, 'message': '指定的部门不存在'})

    if employee_id:
        emp = Employee.query.get(employee_id)
        if not emp:
            return jsonify({'success': False, 'message': '指定的人员不存在'})

    # 批量更新
    invoices = Invoice.query.filter(Invoice.id.in_(invoice_ids)).all()

    for invoice in invoices:
        invoice.department_id = department_id
        invoice.employee_id = employee_id
        invoice.updated_at = datetime.datetime.now()

    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'成功更新 {len(invoices)} 条记录',
        'data': [inv.to_dict() for inv in invoices]
    })

@bp.route('/stats', methods=['GET'])
@login_required
def invoice_stats():
    # 统计发票数量
    total = Invoice.query.count()
    normal = Invoice.query.filter_by(status='normal').count()
    deleted = Invoice.query.filter_by(status='deleted').count()
    duplicate = Invoice.query.filter_by(status='duplicate').count()

    # 统计金额
    total_amount = db.session.query(db.func.sum(Invoice.total_amount)).filter_by(status='normal').scalar() or 0

    return jsonify({
        'total': total,
        'normal': normal,
        'deleted': deleted,
        'duplicate': duplicate,
        'total_amount': float(total_amount)
    })


@bp.route('/scan', methods=['POST'])
@login_required
def scan_invoices():
    """手动扫描发票文件夹"""
    from app.invoice_parser import process_invoice_file
    from app.config import Config
    import os

    invoice_dir = Config.INVOICE_DIR
    results = {'added': 0, 'updated': 0, 'errors': []}

    try:
        for file_name in os.listdir(invoice_dir):
            file_path = os.path.join(invoice_dir, file_name)

            if not os.path.isfile(file_path):
                continue

            file_ext = os.path.splitext(file_path)[1].lower()
            if file_ext not in ['.pdf', '.ofd']:
                continue

            # 检查是否已存在
            existing = Invoice.query.filter_by(file_path=file_path).first()

            # 检查文件是否被删除
            file_exists = os.path.exists(file_path)
            if existing and not file_exists:
                existing.status = 'deleted'
                results['updated'] += 1
                continue

            if not existing and file_exists:
                # 处理新文件
                try:
                    invoice = process_invoice_file(file_path, db.session)
                    if invoice:
                        results['added'] += 1
                except Exception as e:
                    results['errors'].append(f'{file_name}: {str(e)}')

        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'扫描完成: 新增 {results["added"]} 条, 更新 {results["updated"]} 条',
            'data': results
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'扫描失败: {str(e)}'
        })


@bp.route('/upload', methods=['POST'])
@login_required
def upload_invoice():
    """手工上传发票文件"""
    from app.invoice_parser import InvoiceParser
    from app.config import Config
    import tempfile

    # 检查是否有文件
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'message': '没有上传文件'
        }), 400

    file = request.files['file']

    # 检查文件名是否为空
    if file.filename == '':
        return jsonify({
            'success': False,
            'message': '文件名为空'
        }), 400

    # 检查文件扩展名
    filename = secure_filename(file.filename)
    file_ext = os.path.splitext(filename)[1].lower()

    if file_ext not in ['.pdf', '.ofd']:
        return jsonify({
            'success': False,
            'message': '不支持的文件格式，仅支持 PDF 和 OFD 格式'
        }), 400

    # 创建临时文件
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=file_ext)
    temp_file_path = temp_file.name
    temp_file.close()

    try:
        # 先保存到临时文件
        file.save(temp_file_path)

        # 解析发票信息（先解析获取发票号进行重复检查）
        invoice_data = InvoiceParser.parse(temp_file_path)
        invoice_number = invoice_data.get('invoice_number', '')

        if not invoice_number:
            # 无法识别发票号，删除临时文件
            os.remove(temp_file_path)
            return jsonify({
                'success': False,
                'message': '无法识别发票号码，请检查文件格式是否正确'
            }), 400

        # 检查发票号是否已存在
        existing_invoice = Invoice.query.filter_by(invoice_number=invoice_number).first()

        if existing_invoice:
            # 发票号重复，删除临时文件，不保存
            os.remove(temp_file_path)

            # 获取已存在发票的信息
            existing_info = f"发票号码: {existing_invoice.invoice_number}"
            if existing_invoice.seller_name:
                existing_info += f"\n销售方: {existing_invoice.seller_name}"
            if existing_invoice.total_amount:
                existing_info += f"\n金额: ¥{existing_invoice.total_amount:.2f}"
            if existing_invoice.invoice_date:
                existing_info += f"\n日期: {existing_invoice.invoice_date}"

            return jsonify({
                'success': False,
                'message': f'发票号码重复，系统已存在该发票！\n\n{existing_info}',
                'duplicate': True,
                'existing_invoice': existing_invoice.to_dict()
            }), 409  # 409 Conflict

        # 不重复，保存文件到正式目录
        final_file_path = os.path.join(Config.INVOICE_DIR, filename)

        # 如果文件名已存在，添加时间戳
        if os.path.exists(final_file_path):
            name_without_ext = os.path.splitext(filename)[0]
            timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
            filename = f"{name_without_ext}_{timestamp}{file_ext}"
            final_file_path = os.path.join(Config.INVOICE_DIR, filename)

        # 移动临时文件到正式目录
        os.rename(temp_file_path, final_file_path)

        # 保存到数据库
        invoice = Invoice(
            file_name=filename,
            file_path=final_file_path,
            invoice_number=invoice_data.get('invoice_number', ''),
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
            status='normal'
        )

        db.session.add(invoice)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'文件上传成功: {filename}',
            'data': {
                'invoice': invoice.to_dict(),
                'filename': filename
            }
        })

    except Exception as e:
        # 发生错误，删除临时文件
        if os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
            except:
                pass

        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'上传失败: {str(e)}'
        }), 500
