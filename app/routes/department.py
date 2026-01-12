from flask import Blueprint, request, jsonify
from app.models import db, Department
from app.routes import login_required
import datetime

bp = Blueprint('departments', __name__)

@bp.route('', methods=['GET'])
@login_required
def list_departments():
    departments = Department.query.all()
    return jsonify([dept.to_dict() for dept in departments])

@bp.route('', methods=['POST'])
@login_required
def create_department():
    data = request.get_json()
    code = data.get('code', '').strip()
    name = data.get('name', '').strip()

    if not code or not name:
        return jsonify({'success': False, 'message': '部门编码和名称不能为空'})

    # 检查编码是否已存在
    if Department.query.filter_by(code=code).first():
        return jsonify({'success': False, 'message': '部门编码已存在'})

    department = Department(code=code, name=name)
    db.session.add(department)
    db.session.commit()

    return jsonify({'success': True, 'data': department.to_dict()})

@bp.route('/<int:dept_id>', methods=['GET'])
@login_required
def get_department(dept_id):
    department = Department.query.get_or_404(dept_id)
    return jsonify(department.to_dict())

@bp.route('/<int:dept_id>', methods=['PUT'])
@login_required
def update_department(dept_id):
    department = Department.query.get_or_404(dept_id)
    data = request.get_json()

    code = data.get('code', '').strip()
    name = data.get('name', '').strip()

    if not code or not name:
        return jsonify({'success': False, 'message': '部门编码和名称不能为空'})

    # 检查编码是否与其他部门冲突
    existing = Department.query.filter_by(code=code).first()
    if existing and existing.id != dept_id:
        return jsonify({'success': False, 'message': '部门编码已被使用'})

    department.code = code
    department.name = name
    department.updated_at = datetime.datetime.now()
    db.session.commit()

    return jsonify({'success': True, 'data': department.to_dict()})

@bp.route('/<int:dept_id>', methods=['DELETE'])
@login_required
def delete_department(dept_id):
    department = Department.query.get_or_404(dept_id)

    # 检查是否有关联的员工
    if department.employees:
        return jsonify({'success': False, 'message': '该部门下还有员工，无法删除'})

    db.session.delete(department)
    db.session.commit()

    return jsonify({'success': True, 'message': '删除成功'})
