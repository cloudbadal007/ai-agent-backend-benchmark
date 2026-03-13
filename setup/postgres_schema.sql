-- Lending Benchmark Schema

CREATE TABLE IF NOT EXISTS applicants (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    annual_income DECIMAL(12,2) NOT NULL,
    dti_ratio DECIMAL(5,2) NOT NULL,
    credit_score INTEGER NOT NULL,
    employment_verified BOOLEAN DEFAULT FALSE,
    employment_type VARCHAR(50) DEFAULT 'W2',
    state VARCHAR(2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payment_history (
    id SERIAL PRIMARY KEY,
    applicant_id VARCHAR(20) REFERENCES applicants(id),
    payment_date DATE NOT NULL,
    amount_due DECIMAL(10,2) NOT NULL,
    amount_paid DECIMAL(10,2) NOT NULL,
    days_late INTEGER DEFAULT 0,
    loan_type VARCHAR(20) DEFAULT 'MORTGAGE'
);

CREATE TABLE IF NOT EXISTS loan_products (
    product_code VARCHAR(20) PRIMARY KEY,
    product_name VARCHAR(100) NOT NULL,
    max_dti DECIMAL(5,2) NOT NULL,
    min_credit_score INTEGER NOT NULL,
    requires_employment_verification BOOLEAN DEFAULT TRUE,
    effective_date DATE NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS approved_loans (
    id SERIAL PRIMARY KEY,
    applicant_id VARCHAR(20) REFERENCES applicants(id),
    product_code VARCHAR(20) REFERENCES loan_products(product_code),
    loan_amount DECIMAL(12,2),
    interest_rate DECIMAL(5,3),
    approval_date DATE,
    property_type VARCHAR(50)
);
