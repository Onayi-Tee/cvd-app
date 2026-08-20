"""
Example: B-EHRT Prediction API Usage
Demonstrates calling the /predict-patient endpoint from Python
"""

import requests
import json
from datetime import datetime

# ==================== Configuration ====================

API_BASE_URL = "http://localhost:5000/api"
PREDICT_ENDPOINT = f"{API_BASE_URL}/predict-patient"
HISTORY_ENDPOINT = f"{API_BASE_URL}/patient-predictions"
HEALTH_ENDPOINT = f"{API_BASE_URL}/predict/health"

# ==================== Example 1: Health Check ====================

def check_service_health():
    """Check if prediction service is ready"""
    try:
        response = requests.get(HEALTH_ENDPOINT)
        response.raise_for_status()
        health = response.json()
        
        print("✓ Prediction Service Health")
        print(f"  Status: {health['status']}")
        print(f"  Service: {health['service']}")
        print(f"  Version: {health['version']}")
        return True
        
    except Exception as e:
        print(f"✗ Service Health Check Failed: {e}")
        return False


# ==================== Example 2: Single Patient Prediction ====================

def predict_patient_risk(patient_code: str, clinician_id: int) -> dict:
    """
    Predict CVD risk for a single patient
    
    Args:
        patient_code: Patient code (e.g., "PAT-0001")
        clinician_id: Clinician ID requesting prediction
        
    Returns:
        Prediction response with risk scores and explanations
    """
    
    payload = {
        "patient_code": patient_code,
        "clinician_id": clinician_id,
        "save_to_db": True,
        "save_plots": False,
        "top_k": 10
    }
    
    try:
        response = requests.post(PREDICT_ENDPOINT, json=payload)
        response.raise_for_status()
        prediction = response.json()
        
        # Display results
        print(f"\n{'='*70}")
        print(f"Prediction for: {patient_code}")
        print(f"{'='*70}")
        
        print(f"\n📊 Risk Assessment:")
        print(f"  Overall Risk Level: {prediction['overall_risk_level']}")
        print(f"  Overall Risk Score: {prediction['overall_risk_score']:.1%}")
        print(f"  Confidence: {prediction['confidence']:.1%}")
        print(f"  Model: {prediction['model_name']}")
        print(f"  Timestamp: {prediction['timestamp']}")
        
        print(f"\n🏥 Condition-Specific Risks:")
        for risk in prediction['risk_scores']:
            print(f"  • {risk['condition']}: {risk['probability']:.1%} ({risk['risk_level']})")
        
        print(f"\n🔍 Top Contributing Factors (SHAP):")
        for i, factor in enumerate(prediction['shap_values'][:5], 1):
            direction_symbol = "↑" if "increase" in factor['direction'] else "↓"
            print(f"  {i}. {factor['feature']:30} | Impact: {factor['impact']:+.3f} {direction_symbol}")
        
        print(f"\n📝 Explanation:")
        print(f"  {prediction['explanation']}")
        
        print(f"\n💾 Database:")
        print(f"  Saved to Database: {'Yes' if prediction['saved_to_db'] else 'No'}")
        print(f"  Prediction ID: {prediction['prediction_id']}")
        
        return prediction
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Prediction request failed: {e}")
        if hasattr(e.response, 'json'):
            print(f"  Error details: {e.response.json()}")
        return None


# ==================== Example 3: Batch Predictions ====================

def batch_predict(patient_codes: list, clinician_id: int):
    """
    Run predictions for multiple patients
    
    Args:
        patient_codes: List of patient codes
        clinician_id: Clinician ID
    """
    
    print(f"\n{'='*70}")
    print(f"Running batch predictions for {len(patient_codes)} patients")
    print(f"{'='*70}\n")
    
    results = []
    for i, patient_code in enumerate(patient_codes, 1):
        print(f"[{i}/{len(patient_codes)}] Processing {patient_code}...")
        
        prediction = predict_patient_risk(patient_code, clinician_id)
        if prediction:
            results.append({
                "patient_code": patient_code,
                "risk_level": prediction['overall_risk_level'],
                "risk_score": prediction['overall_risk_score'],
                "confidence": prediction['confidence'],
                "success": True
            })
        else:
            results.append({
                "patient_code": patient_code,
                "success": False
            })
    
    # Summary
    successful = sum(1 for r in results if r.get('success'))
    failed = len(results) - successful
    
    print(f"\n{'='*70}")
    print(f"Batch Summary: {successful} successful, {failed} failed")
    print(f"{'='*70}\n")
    
    # High-risk patients
    high_risk = [r for r in results if r.get('success') and r['risk_level'] in ['High', 'Critical']]
    if high_risk:
        print("⚠️  High-Risk Patients Requiring Follow-up:")
        for patient in high_risk:
            print(f"  • {patient['patient_code']}: {patient['risk_level']} ({patient['risk_score']:.1%})")
    
    return results


# ==================== Example 4: Prediction History ====================

def get_prediction_history(patient_code: str, clinician_id: int, limit: int = 10):
    """
    Retrieve prediction history for a patient
    
    Args:
        patient_code: Patient code
        clinician_id: Clinician ID
        limit: Maximum predictions to return
        
    Returns:
        List of past predictions
    """
    
    url = f"{HISTORY_ENDPOINT}/{patient_code}?clinician_id={clinician_id}&limit={limit}"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        history = response.json()
        
        print(f"\n{'='*70}")
        print(f"Prediction History: {patient_code}")
        print(f"{'='*70}\n")
        
        print(f"Total predictions: {history['prediction_count']}\n")
        
        for i, pred in enumerate(history['predictions'], 1):
            print(f"{i}. [{pred['timestamp']}]")
            print(f"   Risk Score: {pred['risk_score']:.1%} ({pred['risk_level']})")
            print(f"   Confidence: {pred['confidence']:.1%}")
            print(f"   HF Prob: {pred['heart_failure_probability']:.1%} | IHD Prob: {pred['ihd_probability']:.1%}")
            print()
        
        return history
        
    except requests.exceptions.RequestException as e:
        print(f"✗ History request failed: {e}")
        return None


# ==================== Example 5: Risk Stratification ====================

def stratify_patients_by_risk(patient_codes: list, clinician_id: int):
    """
    Classify patients into risk categories for clinical workflow
    
    Args:
        patient_codes: List of patient codes
        clinician_id: Clinician ID
    """
    
    print(f"\n{'='*70}")
    print("Risk Stratification Report")
    print(f"{'='*70}\n")
    
    stratification = {
        "Low": [],
        "Medium": [],
        "High": [],
        "Critical": []
    }
    
    for patient_code in patient_codes:
        prediction = predict_patient_risk(patient_code, clinician_id)
        if prediction:
            risk_level = prediction['overall_risk_level']
            stratification[risk_level].append({
                "patient_code": patient_code,
                "score": prediction['overall_risk_score'],
                "confidence": prediction['confidence']
            })
    
    # Print stratification
    for level in ["Critical", "High", "Medium", "Low"]:
        patients = stratification[level]
        print(f"\n{level.upper()} RISK ({len(patients)} patients):")
        
        if level == "Critical":
            emoji = "🔴"
            action = "Urgent intervention required"
        elif level == "High":
            emoji = "🟠"
            action = "Specialist consultation recommended"
        elif level == "Medium":
            emoji = "🟡"
            action = "Enhanced monitoring advised"
        else:
            emoji = "🟢"
            action = "Standard preventive care"
        
        print(f"  {emoji} {action}")
        
        for patient in sorted(patients, key=lambda x: x['score'], reverse=True):
            print(f"    • {patient['patient_code']}: {patient['score']:.1%} confidence {patient['confidence']:.1%}")


# ==================== Main Demo ====================

def main():
    """Run all examples"""
    
    print("\n" + "="*70)
    print("B-EHRT Prediction API - Usage Examples")
    print("="*70)
    
    # Example 1: Health check
    print("\n1️⃣  Health Check")
    print("-" * 70)
    if not check_service_health():
        print("⚠️  Backend service not running. Start with: python run_backend.py")
        return
    
    # Example 2: Single prediction
    print("\n\n2️⃣  Single Patient Prediction")
    print("-" * 70)
    
    # Note: Replace with actual patient codes in your database
    clinician_id = 1  # Ensure this clinician exists in database
    patient_code = "PAT-0001"  # Ensure this patient exists in database
    
    try:
        prediction = predict_patient_risk(patient_code, clinician_id)
    except Exception as e:
        print(f"Note: Patient '{patient_code}' may not exist in database.")
        print("To test, first create a patient using:")
        print("  from db_integration import get_database_manager")
        print("  db = get_database_manager()")
        print("  db.create_patient('Test Patient', date(1965, 3, 15), 'Male', 1)")
    
    # Example 3: Batch predictions
    print("\n\n3️⃣  Batch Predictions")
    print("-" * 70)
    print("Note: Uncomment below with actual patient codes")
    # patient_codes = ["PAT-0001", "PAT-0002", "PAT-0003"]
    # batch_results = batch_predict(patient_codes, clinician_id)
    
    # Example 4: Prediction history
    print("\n\n4️⃣  Prediction History")
    print("-" * 70)
    print("Note: Uncomment below with actual patient code")
    # history = get_prediction_history(patient_code, clinician_id)
    
    # Example 5: Risk stratification
    print("\n\n5️⃣  Risk Stratification")
    print("-" * 70)
    print("Note: Uncomment below with actual patient codes")
    # patient_codes = ["PAT-0001", "PAT-0002", "PAT-0003", "PAT-0004"]
    # stratify_patients_by_risk(patient_codes, clinician_id)
    
    print("\n" + "="*70)
    print("Examples complete! Check PREDICT_API.md for more details.")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
