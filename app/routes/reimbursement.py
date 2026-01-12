from flask import Blueprint, request, jsonify
from app.models import db, Reimbursement, Invoice, ReimbursementInvoice, Department
from app.routes import login_required
import datetime

bp = Blueprint('reimbursements', __name__)

def generate_reimbursement_code():
    """生成报销单号"""
    today = datetime.datetime.now().strftime('%Y%m%d')
    count = Reimbursement.query.filter(
        db.func.date(Reimbursement.created_at) == datetime.date.today()
    ).count()
    return f"BX{today}{count + 1:03d}"

@bp.route('', methods=['GET'])
@login_required
def list_reimbursements():
    # 获取查询参数
    department_id = request.args.get('department_id', type=int)
    status = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)

    # 构建查询
    query = Reimbursement.query

    if department_id:
        query = query.filter_by(department_id=department_id)

    if status:
        query = query.filter_by(status=status)

    # 按创建时间倒序
    query = query.order_by(Reimbursement.created_at.desc())

    # 分页
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [item.to_dict() for item in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    })

@bp.route('', methods=['POST'])
@login_required
def create_reimbursement():
    data = request.get_json()
    invoice_ids = data.get('invoice_ids', [])
    department_id = data.get('department_id')

    if not invoice_ids:
        return jsonify({'success': False, 'message': '请选择发票'})

    if not department_id:
        return jsonify({'success': False, 'message': '请指定部门'})

    # 验证部门是否存在
    dept = Department.query.get(department_id)
    if not dept:
        return jsonify({'success': False, 'message': '指定的部门不存在'})

    # 获取发票并计算总金额
    invoices = Invoice.query.filter(
        Invoice.id.in_(invoice_ids),
        Invoice.status == 'normal'
    ).all()

    if not invoices:
        return jsonify({'success': False, 'message': '没有有效的发票'})

    # 检查发票是否已经被报销过
    reimbursed_invoices = Invoice.query.filter(
        Invoice.id.in_(invoice_ids),
        Invoice.status == 'reimbursed'
    ).all()

    if reimbursed_invoices:
        invoice_numbers = [inv.invoice_number for inv in reimbursed_invoices]
        return jsonify({
            'success': False,
            'message': f'以下发票已经报销过，无法重复报销：{", ".join(invoice_numbers)}'
        })

    # 计算总金额
    total_amount = sum(inv.total_amount or 0 for inv in invoices)

    # 生成报销事由：发票所在年月+部门+金额
    # 获取最早的发票日期来确定年月
    invoice_dates = [inv.invoice_date for inv in invoices if inv.invoice_date]
    if invoice_dates:
        # 提取第一个发票的年月
        date_str = invoice_dates[0]
        # 支持两种日期格式：2024年01月15日 或 2024-01-15
        if '年' in date_str:
            year_month = date_str.split('年')[0] + '年' + date_str.split('月')[0].split('年')[1] + '月'
        else:
            date_parts = date_str.split('-')
            year_month = f"{date_parts[0]}年{date_parts[1]}月"
    else:
        year_month = datetime.datetime.now().strftime('%Y年%m月')

    description = f"{year_month}{dept.name}报销¥{total_amount:.2f}"

    # 创建报销单
    reimbursement = Reimbursement(
        code=generate_reimbursement_code(),
        department_id=department_id,
        total_amount=total_amount,
        description=description,
        status='pending'
    )
    db.session.add(reimbursement)
    db.session.flush()

    # 关联发票并更新发票状态
    for invoice in invoices:
        ri = ReimbursementInvoice(
            reimbursement_id=reimbursement.id,
            invoice_id=invoice.id
        )
        db.session.add(ri)
        # 更新发票状态为已报销
        invoice.status = 'reimbursed'

    db.session.commit()

    return jsonify({
        'success': True,
        'data': reimbursement.to_dict(),
        'message': '报销单创建成功'
    })

@bp.route('/<int:reimbursement_id>', methods=['GET'])
@login_required
def get_reimbursement(reimbursement_id):
    reimbursement = Reimbursement.query.get_or_404(reimbursement_id)

    result = reimbursement.to_dict()
    result['invoices'] = [inv.to_dict() for inv in reimbursement.invoices]

    return jsonify(result)

@bp.route('/<int:reimbursement_id>', methods=['PUT'])
@login_required
def update_reimbursement(reimbursement_id):
    reimbursement = Reimbursement.query.get_or_404(reimbursement_id)
    data = request.get_json()

    status = data.get('status')
    if status in ['pending', 'completed']:
        reimbursement.status = status

    description = data.get('description')
    if description is not None:
        reimbursement.description = description

    voucher_generated = data.get('voucher_generated')
    if voucher_generated is not None:
        reimbursement.voucher_generated = voucher_generated

    reimbursement.updated_at = datetime.datetime.now()
    db.session.commit()

    return jsonify({'success': True, 'data': reimbursement.to_dict()})

@bp.route('/<int:reimbursement_id>/generate-voucher', methods=['POST'])
@login_required
def generate_voucher(reimbursement_id):
    """生成财务凭证"""
    reimbursement = Reimbursement.query.get_or_404(reimbursement_id)

    # TODO: 调用财务软件接口生成凭证
    # 这里预留接口调用位置

    reimbursement.voucher_generated = True
    reimbursement.status = 'completed'
    db.session.commit()

    return jsonify({
        'success': True,
        'message': '财务凭证生成成功',
        'data': reimbursement.to_dict()
    })

@bp.route('/<int:reimbursement_id>', methods=['DELETE'])
@login_required
def delete_reimbursement(reimbursement_id):
    reimbursement = Reimbursement.query.get_or_404(reimbursement_id)

    # 获取关联的发票ID列表
    invoice_links = ReimbursementInvoice.query.filter_by(reimbursement_id=reimbursement_id).all()
    invoice_ids = [link.invoice_id for link in invoice_links]

    # 恢复发票状态为正常
    if invoice_ids:
        Invoice.query.filter(Invoice.id.in_(invoice_ids)).update(
            {Invoice.status: 'normal'}, synchronize_session=False
        )

    # 删除关联关系
    ReimbursementInvoice.query.filter_by(reimbursement_id=reimbursement_id).delete()

    # 删除报销单
    db.session.delete(reimbursement)
    db.session.commit()

    return jsonify({'success': True, 'message': '删除成功'})

@bp.route('/batch-delete', methods=['DELETE'])
@login_required
def batch_delete_reimbursements():
    """批量删除报销记录"""
    data = request.get_json()
    reimbursement_ids = data.get('reimbursement_ids', [])

    if not reimbursement_ids:
        return jsonify({
            'success': False,
            'message': '请选择要删除的报销记录'
        }), 400

    # 查询要删除的报销记录
    reimbursements = Reimbursement.query.filter(Reimbursement.id.in_(reimbursement_ids)).all()

    deleted_count = 0
    for reimbursement in reimbursements:
        try:
            # 获取关联的发票ID列表
            invoice_links = ReimbursementInvoice.query.filter_by(reimbursement_id=reimbursement.id).all()
            invoice_ids = [link.invoice_id for link in invoice_links]

            # 恢复发票状态为正常
            if invoice_ids:
                Invoice.query.filter(Invoice.id.in_(invoice_ids)).update(
                    {Invoice.status: 'normal'}, synchronize_session=False
                )

            # 删除关联关系
            ReimbursementInvoice.query.filter_by(reimbursement_id=reimbursement.id).delete()

            # 删除报销单
            db.session.delete(reimbursement)
            deleted_count += 1
        except Exception as e:
            print(f"删除报销记录 {reimbursement.id} 失败: {e}")

    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'成功删除 {deleted_count} 条报销记录'
    })
