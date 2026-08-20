export interface Patient {
  id: string;
  name: string;
  age: number;
  gender: 'Male' | 'Female' | 'Other';
  patientId?: string;
  visitDate?: string;
  assignedClinician?: string;
  riskFactors?: {
    cardiovascular: string[];
    cardiacHistory: string[];
  };
  history?: string[];
  medicalConditions: string[];
  currentMedications: string[];
  labResults?: LabResults;
  createdAt: Date;
}

export interface LabResults {
  totalCholesterol?: number;
  bloodPressure?: string;
  fastingGlucose?: number;
  triglycerides?: number;
  ldlCholesterol?: number;
  hdlCholesterol?: number;
  hemoglobinA1c?: number;
}

export interface SHAPValue {
  feature: string;
  value: number | string;
  impact: number;
  direction: 'positive' | 'negative' | 'neutral';
}

export interface CVDPrediction {
  condition: 'Heart Failure' | 'Ischemic Heart Disease';
  probability: number;
  riskLevel: 'Low' | 'Medium' | 'High' | 'Critical';
  confidence: number;
}

// Raw response from Python backend (before normalization)
export interface RawPredictionResponse {
  id: string;
  patient_id?: string;
  model: string;
  predicted_class: string;
  predicted_index: number;
  risk_score: number;
  risk_level: string;
  probability: number;
  confidence: number;
  class_probabilities: Array<{
    class_name: string;
    probability: number;
  }>;
  shap_values: Array<{
    feature: string;
    impact: number;
    absImpact?: number;
    direction: 'positive' | 'negative' | 'neutral';
  }>;
  top_shap_contributions: Array<{
    feature: string;
    impact: number;
    absImpact?: number;
    direction: 'positive' | 'negative' | 'neutral';
  }>;
  explanation: string;
  timestamp: string;
  plot_paths?: Record<string, string>;
}

export interface Prediction {
  id: string;
  patientId: string;
  riskScore: number;
  riskLevel: 'Low' | 'Medium' | 'High' | 'Critical';
  probability: number;
  confidence: number;
  model: 'BEHRT';
  timestamp: Date;
  shapValues: SHAPValue[];
  explanation: string;
  cvdPredictions?: CVDPrediction[];
}

export interface ModelMetrics {
  model: string;
  accuracy: number;
  auc: number;
  precision: number;
  recall: number;
  sensitivity: number;
  specificity: number;
  f1Score: number;
}

export interface PredictionRecord {
  id: string;
  patientId: string;
  patientName: string;
  prediction: Prediction;
  timestamp: Date;
  notes?: string;
}
