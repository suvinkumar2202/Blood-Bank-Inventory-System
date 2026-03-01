-- Note: The admin user is dynamically inserted by init_db.py
-- This script only contains extra dummy records for testing.

INSERT INTO donors (name, age, gender, blood_group, phone, address, last_donation_date) VALUES 
('John Doe', 30, 'Male', 'O+', '1234567890', '123 Main St, City', '2023-11-01'),
('Jane Smith', 25, 'Female', 'A-', '0987654321', '456 Oak St, City', '2023-12-15'),
('Michael Johnson', 40, 'Male', 'B+', '5551234567', '789 Pine St, City', '2024-01-10');

INSERT INTO blood_units (donor_id, blood_group, collection_date, expiry_date, quantity_ml, status) VALUES 
(1, 'O+', '2023-11-01', '2023-12-13', 450, 'Used'),
(2, 'A-', '2023-12-15', '2024-01-26', 450, 'Discarded'),
(3, 'B+', '2024-01-10', '2024-02-21', 450, 'Available'),
(3, 'B+', '2024-02-20', '2024-04-02', 450, 'Available'); 

INSERT INTO requests (patient_name, hospital_name, blood_group_required, units_required, request_date, status) VALUES 
('Alice Brown', 'City General Hospital', 'O+', 1, '2023-11-20', 'Approved'),
('Bob White', 'St. Mary Hospital', 'A-', 2, '2024-02-25', 'Pending');

INSERT INTO issued_blood (request_id, blood_unit_id, issue_date) VALUES 
(1, 1, '2023-11-20');
