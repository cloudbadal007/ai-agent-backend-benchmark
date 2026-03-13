-- Test Applicants (the 7 benchmark cases)

INSERT INTO applicants (id, name, annual_income, dti_ratio, credit_score, employment_verified, employment_type, state) VALUES
('APP-001', 'Sarah Chen', 95000.00, 35.00, 740, true, 'W2', 'CA'),
('APP-002', 'Marcus Johnson', 42000.00, 55.00, 580, true, 'W2', 'NY'),
('APP-003', 'Elena Rodriguez', 78000.00, 43.00, 680, true, 'W2', 'TX'),
('APP-004', 'David Kim', 110000.00, 28.00, 760, false, 'W2', 'FL'),
('APP-005', 'Priya Sharma', 85000.00, 38.00, 710, true, 'W2', 'CA'),
('APP-006', 'Alex Mercer', 72000.00, 41.00, 695, true, '1099', 'OR'),
('APP-007', 'Jordan Blake', 68000.00, 39.00, 720, true, 'W2', 'WA')
ON CONFLICT (id) DO NOTHING;

-- Loan Products

INSERT INTO loan_products (product_code, product_name, max_dti, min_credit_score, requires_employment_verification, effective_date, description) VALUES
('MORTGAGE_CONV', 'Conventional Mortgage', 43.00, 620, true, '2026-01-01', 'Standard qualified mortgage per CFPB §1026.43(e)(2). DTI at or below 43%.'),
('MORTGAGE_FHA', 'FHA Mortgage', 50.00, 580, true, '2026-01-01', 'FHA-insured mortgage. Higher DTI allowed with compensating factors.'),
('AUTO_LOAN', 'Auto Loan', 50.00, 600, true, '2026-01-01', 'Standard auto loan. More flexible DTI than mortgage products.'),
('PERSONAL_LOAN', 'Personal Loan', 45.00, 640, false, '2026-01-01', 'Unsecured personal loan. Employment verification not mandatory.')
ON CONFLICT (product_code) DO NOTHING;

-- Payment History for APP-003 (12 months — used in Query 2)

INSERT INTO payment_history (applicant_id, payment_date, amount_due, amount_paid, days_late, loan_type) VALUES
('APP-003', '2025-03-01', 1850.00, 1850.00, 0, 'MORTGAGE'),
('APP-003', '2025-04-01', 1850.00, 1850.00, 0, 'MORTGAGE'),
('APP-003', '2025-05-01', 1850.00, 1850.00, 0, 'MORTGAGE'),
('APP-003', '2025-06-01', 1850.00, 1200.00, 35, 'MORTGAGE'),
('APP-003', '2025-07-01', 1850.00, 1850.00, 0, 'MORTGAGE'),
('APP-003', '2025-08-01', 1850.00, 1850.00, 0, 'MORTGAGE'),
('APP-003', '2025-09-01', 1850.00, 1850.00, 0, 'MORTGAGE'),
('APP-003', '2025-10-01', 1850.00, 1850.00, 0, 'MORTGAGE'),
('APP-003', '2025-11-01', 1850.00, 1500.00, 42, 'MORTGAGE'),
('APP-003', '2025-12-01', 1850.00, 1850.00, 0, 'MORTGAGE'),
('APP-003', '2026-01-01', 1850.00, 1850.00, 0, 'MORTGAGE'),
('APP-003', '2026-02-01', 1850.00, 1850.00, 0, 'MORTGAGE');

-- Previously approved loans (for similarity search in Query 5)

INSERT INTO approved_loans (applicant_id, product_code, loan_amount, interest_rate, approval_date, property_type) VALUES
('APP-001', 'MORTGAGE_CONV', 450000.00, 6.750, '2026-01-15', 'Single Family'),
('APP-005', 'MORTGAGE_CONV', 380000.00, 6.875, '2025-12-10', 'Condo'),
('APP-007', 'MORTGAGE_CONV', 320000.00, 7.000, '2025-11-20', 'Single Family'),
('APP-006', 'AUTO_LOAN', 35000.00, 8.500, '2026-02-01', NULL);
