-- Users table for Admin Login
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'admin'
);

-- Donors table
CREATE TABLE IF NOT EXISTS donors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    age INTEGER NOT NULL,
    gender VARCHAR(20) NOT NULL,
    blood_group VARCHAR(10) NOT NULL,
    phone VARCHAR(15) NOT NULL,
    address TEXT,
    last_donation_date DATE
);

-- Blood Units table
CREATE TABLE IF NOT EXISTS blood_units (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    donor_id INTEGER NOT NULL,
    blood_group VARCHAR(10) NOT NULL,
    collection_date DATE NOT NULL,
    expiry_date DATE NOT NULL,
    quantity_ml INTEGER DEFAULT 450,
    status VARCHAR(20) DEFAULT 'Available',
    FOREIGN KEY (donor_id) REFERENCES donors(id) ON DELETE CASCADE
);

-- Index for faster filtering and sorting of blood units
CREATE INDEX IF NOT EXISTS idx_blood_group ON blood_units(blood_group);
CREATE INDEX IF NOT EXISTS idx_status ON blood_units(status);

-- Patient Requests table
CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_name VARCHAR(100) NOT NULL,
    hospital_name VARCHAR(150) NOT NULL,
    blood_group_required VARCHAR(10) NOT NULL,
    units_required INTEGER NOT NULL CHECK (units_required > 0),
    request_date DATE NOT NULL,
    status VARCHAR(20) DEFAULT 'Pending'
);

-- Issued Blood table
CREATE TABLE IF NOT EXISTS issued_blood (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL,
    blood_unit_id INTEGER NOT NULL,
    issue_date DATE NOT NULL,
    FOREIGN KEY (request_id) REFERENCES requests(id) ON DELETE CASCADE,
    FOREIGN KEY (blood_unit_id) REFERENCES blood_units(id) ON DELETE CASCADE
);
