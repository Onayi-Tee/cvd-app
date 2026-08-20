-- MySQL database and table schema for the CVD Risk Prediction backend

CREATE DATABASE IF NOT EXISTS `cvd_app`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `cvd_app`;

CREATE TABLE IF NOT EXISTS `patients` (
  `id` VARCHAR(255) PRIMARY KEY,
  `name` VARCHAR(255),
  `age` INT,
  `gender` VARCHAR(50),
  `assigned_clinician` VARCHAR(255),
  `visit_date` VARCHAR(50),
  `medical_conditions` JSON,
  `current_medications` JSON,
  `history` JSON,
  `total_cholesterol` DOUBLE,
  `blood_pressure` VARCHAR(50),
  `fasting_glucose` DOUBLE,
  `triglycerides` DOUBLE,
  `ldl_cholesterol` DOUBLE,
  `hdl_cholesterol` DOUBLE,
  `hemoglobin_a1c` DOUBLE,
  `created_at` DATETIME,
  `updated_at` DATETIME
);

CREATE TABLE IF NOT EXISTS `predictions` (
  `id` VARCHAR(255) PRIMARY KEY,
  `patient_id` VARCHAR(255),
  `risk_score` DOUBLE,
  `risk_level` VARCHAR(50),
  `probability` DOUBLE,
  `confidence` DOUBLE,
  `model_name` VARCHAR(100),
  `timestamp` DATETIME,
  `shap_values` JSON,
  `explanation` TEXT,
  `created_at` DATETIME,
  FOREIGN KEY (`patient_id`) REFERENCES `patients`(`id`)
);

CREATE TABLE IF NOT EXISTS `prediction_records` (
  `id` VARCHAR(255) PRIMARY KEY,
  `patient_id` VARCHAR(255),
  `patient_name` VARCHAR(255),
  `prediction_id` VARCHAR(255),
  `timestamp` DATETIME,
  `notes` TEXT,
  `created_at` DATETIME,
  FOREIGN KEY (`patient_id`) REFERENCES `patients`(`id`),
  FOREIGN KEY (`prediction_id`) REFERENCES `predictions`(`id`)
);

CREATE TABLE IF NOT EXISTS `model_metrics` (
  `id` VARCHAR(255) PRIMARY KEY,
  `model_name` VARCHAR(100) UNIQUE,
  `accuracy` DOUBLE,
  `auc` DOUBLE,
  `precision` DOUBLE,
  `recall` DOUBLE,
  `f1_score` DOUBLE,
  `sensitivity` DOUBLE,
  `specificity` DOUBLE,
  `last_updated` DATETIME
);
