-- 添加报销事由字段到 reimbursements 表
-- 执行时间: 2026-01-10

ALTER TABLE reimbursements ADD COLUMN description VARCHAR(200);

-- 添加注释
COMMENT ON COLUMN reimbursements.description IS '报销事由';
