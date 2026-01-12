from flask import Blueprint, request, jsonify
from app.models import db, Employee, Department
from app.routes import login_required
import datetime

bp = Blueprint('employees', __name__)

@bp.route('', methods=['GET'])
@login_required
def list_employees():
    employees = Employee.query.all()
    return jsonify([emp.to_dict() for emp in employees])

@bp.route('', methods=['POST'])
@login_required
def create_employee():
    data = request.get_json()
    code = data.get('code', '').strip()
    name = data.get('name', '').strip()
    department_id = data.get('department_id')

    if not code or not name:
        return jsonify({'success': False, 'message': '人员编码和姓名不能为空'})

    # 检查编码是否已存在
    if Employee.query.filter_by(code=code).first():
        return jsonify({'success': False, 'message': '人员编码已存在'})

    # 验证部门是否存在
    if department_id:
        dept = Department.query.get(department_id)
        if not dept:
            return jsonify({'success': False, 'message': '指定的部门不存在'})

    employee = Employee(code=code, name=name, department_id=department_id)
    db.session.add(employee)
    db.session.commit()

    return jsonify({'success': True, 'data': employee.to_dict()})

@bp.route('/<int:emp_id>', methods=['GET'])
@login_required
def get_employee(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    return jsonify(employee.to_dict())

@bp.route('/<int:emp_id>', methods=['PUT'])
@login_required
def update_employee(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    data = request.get_json()

    code = data.get('code', '').strip()
    name = data.get('name', '').strip()
    department_id = data.get('department_id')

    if not code or not name:
        return jsonify({'success': False, 'message': '人员编码和姓名不能为空'})

    # 检查编码是否与其他人员冲突
    existing = Employee.query.filter_by(code=code).first()
    if existing and existing.id != emp_id:
        return jsonify({'success': False, 'message': '人员编码已被使用'})

    # 验证部门是否存在
    if department_id:
        dept = Department.query.get(department_id)
        if not dept:
            return jsonify({'success': False, 'message': '指定的部门不存在'})

    employee.code = code
    employee.name = name
    employee.department_id = department_id
    employee.updated_at = datetime.datetime.now()
    db.session.commit()

    return jsonify({'success': True, 'data': employee.to_dict()})

@bp.route('/<int:emp_id>', methods=['DELETE'])
@login_required
def delete_employee(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    db.session.delete(employee)
    db.session.commit()

    return jsonify({'success': True, 'message': '删除成功'})
