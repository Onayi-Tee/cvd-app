-- Clinical Decision Support System Database Schema
-- MySQL Database Setup

-- Create database
CREATE DATABASE IF NOT EXISTS cdss_clinic;
USE cdss_clinic;

-- Users table for clinician authentication
CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('doctor', 'nurse', 'admin') NOT NULL DEFAULT 'doctor',
  email VARCHAR(100),
  first_name VARCHAR(100),
  last_name VARCHAR(100),
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  last_login TIMESTAMP NULL,
  INDEX idx_username (username),
  INDEX idx_email (email),
  INDEX idx_role (role)
);

-- Patients table with auto-generated sequential patient code
CREATE TABLE patients (
  id INT AUTO_INCREMENT PRIMARY KEY,
  patient_code VARCHAR(20) NOT NULL UNIQUE,
  name VARCHAR(150) NOT NULL,
  date_of_birth DATE NOT NULL,
  gender ENUM('Male', 'Female', 'Other') NOT NULL,
  email VARCHAR(100),
  phone VARCHAR(20),
  address TEXT,
  city VARCHAR(50),
  state VARCHAR(50),
  zip_code VARCHAR(10),
  medical_record_number VARCHAR(50) UNIQUE,
  created_by INT NOT NULL,
  date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  is_active BOOLEAN DEFAULT TRUE,
  FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE RESTRICT,
  INDEX idx_patient_code (patient_code),
  INDEX idx_name (name),
  INDEX idx_date_created (date_created),
  INDEX idx_created_by (created_by)
);

-- Predictions table to store BEHRT model predictions
CREATE TABLE predictions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  patient_id INT NOT NULL,
  risk_score DECIMAL(5, 4) NOT NULL,
  risk_level ENUM('Low', 'Medium', 'High', 'Critical') NOT NULL,
  heart_failure_probability DECIMAL(5, 4),
  ihd_probability DECIMAL(5, 4),
  confidence DECIMAL(5, 4),
  shap_values JSON,
  explanation TEXT,
  model_version VARCHAR(50),
  created_by INT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
  FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE RESTRICT,
  INDEX idx_patient_id (patient_id),
  INDEX idx_risk_level (risk_level),
  INDEX idx_created_at (created_at)
);

-- Create stored procedure to generate sequential patient code
DELIMITER //

CREATE PROCEDURE GeneratePatientCode(OUT new_code VARCHAR(20))
BEGIN
  DECLARE next_num INT;
  
  -- Get the next sequence number
  SELECT COUNT(*) + 1 INTO next_num FROM patients;
  
  -- Format as PAT-XXXX (e.g., PAT-0001)
  SET new_code = CONCAT('PAT-', LPAD(next_num, 4, '0'));
END //

DELIMITER ;

-- Create view for patient summary
CREATE VIEW patient_summary AS
SELECT 
  p.id,
  p.patient_code,
  p.name,
  YEAR(CURDATE()) - YEAR(p.date_of_birth) AS age,
  p.gender,
  p.date_created,
  u.username AS created_by_username,
  COUNT(pr.id) AS prediction_count,
  MAX(pr.created_at) AS last_prediction_date,
  MAX(pr.risk_level) AS latest_risk_level
FROM patients p
LEFT JOIN users u ON p.created_by = u.id
LEFT JOIN predictions pr ON p.id = pr.patient_id
WHERE p.is_active = TRUE
GROUP BY p.id, p.patient_code, p.name, p.date_of_birth, p.gender, p.date_created, u.username;
