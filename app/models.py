from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()

class Department(db.Model):
    __tablename__ = 'departments'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    employees = db.relationship('Employee', back_populates='department', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class Employee(db.Model):
    __tablename__ = 'employees'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    department = db.relationship('Department', back_populates='employees')

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'department_id': self.department_id,
            'department_name': self.department.name if self.department else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class Invoice(db.Model):
    __tablename__ = 'invoices'

    id = db.Column(db.Integer, primary_key=True)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    invoice_number = db.Column(db.String(100), nullable=False)
    invoice_code = db.Column(db.String(100))
    invoice_date = db.Column(db.String(50))
    seller_name = db.Column(db.String(200))
    seller_tax_id = db.Column(db.String(50))
    buyer_name = db.Column(db.String(200))
    buyer_tax_id = db.Column(db.String(50))
    total_amount = db.Column(db.Float)  # 含税金额
    tax_amount = db.Column(db.Float)    # 税额
    amount_without_tax = db.Column(db.Float)  # 不含税金额
    invoice_type = db.Column(db.String(50))
    status = db.Column(db.String(20), default='normal')  # normal, deleted, duplicate, reimbursed
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=True)
    parsed_at = db.Column(db.DateTime, default=datetime.now)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    department = db.relationship('Department')
    employee = db.relationship('Employee')

    def to_dict(self):
        return {
            'id': self.id,
            'file_name': self.file_name,
            'file_path': self.file_path,
            'invoice_number': self.invoice_number,
            'invoice_code': self.invoice_code,
            'invoice_date': self.invoice_date,
            'seller_name': self.seller_name,
            'seller_tax_id': self.seller_tax_id,
            'buyer_name': self.buyer_name,
            'buyer_tax_id': self.buyer_tax_id,
            'total_amount': self.total_amount,
            'tax_amount': self.tax_amount,
            'amount_without_tax': self.amount_without_tax,
            'invoice_type': self.invoice_type,
            'status': self.status,
            'department_id': self.department_id,
            'department_name': self.department.name if self.department else None,
            'employee_id': self.employee_id,
            'employee_name': self.employee.name if self.employee else None,
            'parsed_at': self.parsed_at.strftime('%Y-%m-%d %H:%M:%S'),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class Reimbursement(db.Model):
    __tablename__ = 'reimbursements'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    total_amount = db.Column(db.Float, default=0)
    description = db.Column(db.String(200))  # 报销事由
    status = db.Column(db.String(20), default='pending')  # pending, completed
    voucher_generated = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    department = db.relationship('Department')
    invoices = db.relationship('Invoice', secondary='reimbursement_invoices', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'department_id': self.department_id,
            'department_name': self.department.name if self.department else None,
            'total_amount': self.total_amount,
            'description': self.description,
            'status': self.status,
            'voucher_generated': self.voucher_generated,
            'invoice_count': len(self.invoices),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class ReimbursementInvoice(db.Model):
    __tablename__ = 'reimbursement_invoices'

    id = db.Column(db.Integer, primary_key=True)
    reimbursement_id = db.Column(db.Integer, db.ForeignKey('reimbursements.id'), nullable=False)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
