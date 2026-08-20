import axios from 'axios';
import type { Patient, Prediction, PredictionRecord, RawPredictionResponse, CVDPrediction, SHAPValue } from './types';
import { mockPatientData, mockPatientDataList, mockPrediction, mockModelMetrics } from './mockData';

// Configure API base URL - replace with your backend URL or proxy through Vite dev server
const envApiUrl = import.meta.env.VITE_API_URL as string | undefined;
const API_BASE_URL = envApiUrl?.trim() ? envApiUrl.trim() : '/api';

// Force frontend-only mode: use local mock patients and disable backend dependency.
const USE_MOCK_DATA = true;

const MOCK_PATIENTS_KEY = 'CardiRiskMockPatients';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

function normalizePatient(data: any): Patient {
  return {
    ...data,
    id: data.id,
    patientId: data.patientId ?? data.id,
    assignedClinician: data.assignedClinician,
    visitDate: data.visitDate,
    medicalConditions: data.medicalConditions || [],
    currentMedications: data.currentMedications || [],
    history: data.history || [],
    riskFactors: data.riskFactors || { cardiovascular: [], cardiacHistory: [] },
    labResults: data.labResults || {},
    createdAt: data.createdAt ? new Date(data.createdAt) : new Date(),
  };
}

// Add request interceptor for error handling
api.interceptors.response.use(
  response => response,
  error => {
    console.error('API Error:', error);
    // If using mock data mode, return mock responses on error
    if (USE_MOCK_DATA) {
      console.warn('Falling back to mock data due to API error');
      return Promise.resolve({ data: generateMockResponse(error.config?.url) });
    }
    return Promise.reject(error);
  }
);

// Helper function to generate mock responses based on endpoint
function generateMockResponse(url?: string): any {
  if (!url) return mockPrediction;
  
  if (url.includes('/patients')) {
    return mockPatientData;
  } else if (url.includes('/metrics')) {
    return mockModelMetrics;
  }
  return mockPrediction;
}

function getRiskLevel(score: number): 'Low' | 'Medium' | 'High' | 'Critical' {
  if (score < 0.3) return 'Low';
  if (score < 0.6) return 'Medium';
  if (score < 0.8) return 'High';
  return 'Critical';
}

function getSavedMockPatients(): Patient[] {
  if (typeof window === 'undefined') return [...mockPatientDataList];
  const saved = window.localStorage.getItem(MOCK_PATIENTS_KEY);
  if (!saved) return [...mockPatientDataList];
  try {
    const parsed = JSON.parse(saved);
    if (!Array.isArray(parsed)) return [...mockPatientDataList];
    return parsed.map(normalizePatient);
  } catch {
    return [...mockPatientDataList];
  }
}

function saveMockPatients(patients: Patient[]) {
  if (typeof window === 'undefined') return;
  window.localStorage.setItem(MOCK_PATIENTS_KEY, JSON.stringify(patients));
}

function findMockPatient(patientId: string): Patient | undefined {
  return getSavedMockPatients().find((p) => p.id === patientId);
}

function seedMockPatientsIfNeeded(): Patient[] {
  const existing = getSavedMockPatients();
  if (existing.length === 0) {
    saveMockPatients(mockPatientDataList);
    return [...mockPatientDataList];
  }
  return existing;
}

/**
 * Validates if the response object matches the RawPredictionResponse structure
 */
export function validatePredictionResponse(data: any): data is RawPredictionResponse {
  return (
    typeof data === 'object' &&
    data !== null &&
    typeof data.id === 'string' &&
    typeof data.risk_score === 'number' &&
    typeof data.probability === 'number' &&
    typeof data.confidence === 'number' &&
    Array.isArray(data.class_probabilities)
  );
}

/**
 * Maps backend prediction response to normalized frontend Prediction type.
 * Handles field naming differences, null safety, and CVD condition extraction.
 */
function mapPredictResponseToPrediction(data: RawPredictionResponse, patientId: string): Prediction {
  const probability = typeof data.probability === 'number' ? data.probability : 0;
  const confidence = typeof data.confidence === 'number' ? data.confidence : 0;
  const riskScore = typeof data.risk_score === 'number' ? data.risk_score : probability;
  const riskLevel = (data.risk_level as 'Low' | 'Medium' | 'High' | 'Critical') || getRiskLevel(riskScore);

  // Parse SHAP contributions (backend returns both shap_values and top_shap_contributions)
  const shapValuesRaw = Array.isArray(data.top_shap_contributions)
    ? data.top_shap_contributions
    : Array.isArray(data.shap_values)
    ? data.shap_values
    : [];

  const shapValues = shapValuesRaw.map((item): SHAPValue => ({
    feature: item.feature || 'unknown',
    value: typeof item.absImpact === 'number' ? item.absImpact : 0,
    impact: typeof item.impact === 'number' ? item.impact : 0,
    direction:
      item.direction === 'positive'
        ? 'positive'
        : item.direction === 'negative'
        ? 'negative'
        : 'neutral',
  }));

  // Extract CVD predictions from class_probabilities
  const classProbs = data.class_probabilities || [];
  const cvdPredictions: CVDPrediction[] = [];

  // Map class names to CVD conditions (backend uses snake_case)
  const classNameMap: Record<string, 'Heart Failure' | 'Ischemic Heart Disease' | undefined> = {
    'heart_failure': 'Heart Failure',
    'at_risk': 'Ischemic Heart Disease',
    'no_failure': undefined, // Filter out non-risk class
  };

  classProbs.forEach((item) => {
    const condition = classNameMap[item.class_name];
    if (condition) {
      cvdPredictions.push({
        condition,
        probability: typeof item.probability === 'number' ? item.probability : 0,
        riskLevel: getRiskLevel(typeof item.probability === 'number' ? item.probability : 0),
        confidence,
      });
    }
  });

  // Fallback: ensure we always have both conditions
  if (!cvdPredictions.find((p) => p.condition === 'Heart Failure')) {
    cvdPredictions.push({
      condition: 'Heart Failure',
      probability,
      riskLevel: getRiskLevel(probability),
      confidence,
    });
  }
  if (!cvdPredictions.find((p) => p.condition === 'Ischemic Heart Disease')) {
    cvdPredictions.push({
      condition: 'Ischemic Heart Disease',
      probability: Math.max(0, probability - 0.1),
      riskLevel: getRiskLevel(Math.max(0, probability - 0.1)),
      confidence,
    });
  }

  return {
    id: data.id || `PRED-${Date.now()}`,
    patientId: data.patient_id || patientId,
    riskScore,
    riskLevel,
    probability,
    confidence,
    model: 'BEHRT' as const,
    timestamp: data.timestamp ? new Date(data.timestamp) : new Date(),
    shapValues,
    explanation: data.explanation || '',
    cvdPredictions,
  };
}

function makeMockPrediction(
  patient?: Patient,
): Prediction {
  const base = 0.28;
  const ageFactor = patient ? Math.min(0.27, Math.max(0, (patient.age - 45) * 0.006)) : 0.12;
  const labRisk = patient?.labResults ?
    Math.min(0.25,
      Number(patient.labResults.totalCholesterol ?? 0) / 600 +
      Number(patient.labResults.fastingGlucose ?? 0) / 600 +
      (Number(patient.labResults.ldlCholesterol ?? 0) / 300) +
      (Number(patient.labResults.triglycerides ?? 0) / 600)
    ) : 0;

  const historyCodes = patient?.history?.join(' ').toUpperCase() || '';
  const codeRisk = [
    /\bI50(\.|\d)?/, /\bI25(\.|\d)?/, /\bI21(\.|\d)?/, /\bI20(\.|\d)?/, /\bI10\b/, /\bE11\b/, /\bE78\b/, /\bE66\b/, /\bZ72\b/
  ].reduce((score, regex) => score + (regex.test(historyCodes) ? 0.06 : 0), 0);

  const conditionRisk = patient?.medicalConditions?.reduce((score, condition) => {
    const normalized = condition.toLowerCase();
    if (normalized.includes('heart failure') || normalized.includes('myocardial infarction')) return score + 0.14;
    if (normalized.includes('diabetes') || normalized.includes('hypertension') || normalized.includes('hyperlipidemia')) return score + 0.08;
    return score;
  }, 0) ?? 0;

  const riskScore = Math.min(0.95, Math.max(0.08, base + ageFactor + labRisk + codeRisk + conditionRisk * 0.1));
  const riskLevel = getRiskLevel(riskScore);

  let hfConfidence = 0.90;
  let ihdConfidence = 0.92;

  if (patient) {
    if (/\bI50(\.|\d)?/.test(historyCodes)) hfConfidence += 0.05;
    if (/\bI25(\.|\d)?/.test(historyCodes)) ihdConfidence += 0.05;
    if (/\bE78\b/.test(historyCodes)) ihdConfidence += 0.03;
    if (/\bE66\b|\bZ72\b/.test(historyCodes)) hfConfidence += 0.02;
    if (patient.medicalConditions?.some((c) => c.toLowerCase().includes('diabetes'))) ihdConfidence += 0.02;
  }

  const cvdPredictions = [
    {
      condition: 'Heart Failure' as const,
      probability: Math.min(0.99, riskScore * 0.82),
      riskLevel: getRiskLevel(riskScore * 0.82),
      confidence: Number(Math.min(0.99, hfConfidence).toFixed(2)),
    },
    {
      condition: 'Ischemic Heart Disease' as const,
      probability: Math.min(0.99, riskScore * 0.94),
      riskLevel: getRiskLevel(riskScore * 0.94),
      confidence: Number(Math.min(0.99, ihdConfidence).toFixed(2)),
    },
  ];

  const shapBase = [
    { feature: 'Age at prediction time', value: patient?.age ?? 60, impact: 0.22, direction: 'positive' as const },
    { feature: 'LDL cholesterol', value: patient?.labResults?.ldlCholesterol ?? 160, impact: 0.19, direction: 'positive' as const },
    { feature: 'Hemoglobin A1c', value: patient?.labResults?.hemoglobinA1c ?? 7.8, impact: 0.17, direction: 'positive' as const },
    { feature: 'Triglycerides', value: patient?.labResults?.triglycerides ?? 200, impact: 0.15, direction: 'positive' as const },
    { feature: 'Blood pressure', value: patient?.labResults?.bloodPressure ?? '140/90', impact: 0.13, direction: 'positive' as const },
    { feature: 'Diagnosis code burden', value: patient?.history?.length ?? 4, impact: 0.11, direction: 'positive' as const },
  ];

  return {
    ...mockPrediction,
    id: `PRED-${patient?.id ?? Date.now()}`,
    patientId: patient?.id ?? mockPrediction.patientId,
    riskScore,
    riskLevel,
    probability: riskScore,
    confidence: Number(Math.min(0.99, (hfConfidence + ihdConfidence) / 2).toFixed(2)),
    timestamp: new Date(),
    cvdPredictions,
    shapValues: shapBase,
    explanation:
      patient
        ? `CVD risk estimated from age, cholesterol, glucose control, and clinical history including ${patient.history?.join(', ')}.`
        : mockPrediction.explanation,
  };
}

// Patient endpoints
export const patientAPI = {
  getPatient: async (patientId: string) => {
    if (USE_MOCK_DATA) {
      const patient = findMockPatient(patientId) || getSavedMockPatients().find((p) => p.patientId === patientId);
      if (patient) {
        return Promise.resolve({ data: normalizePatient(patient) });
      }
      return Promise.reject(new Error(`Patient ${patientId} not found`));
    }
    const response = await api.get<Patient>(`/patients/${patientId}`);
    return Promise.resolve({ data: normalizePatient(response.data) });
  },
  createPatient: async (patient: Omit<Patient, 'id' | 'createdAt'>) => {
    if (USE_MOCK_DATA) {
      const patients = getSavedMockPatients();
      const id = `P${Date.now().toString().slice(-8)}`;
      const newPatient = normalizePatient({
        ...patient,
        id,
        patientId: id,
        createdAt: new Date().toISOString(),
      });
      const updated = [...patients, newPatient];
      saveMockPatients(updated);
      return Promise.resolve({ data: newPatient });
    }
    const response = await api.post<Patient>('/patients', patient);
    return Promise.resolve({ data: normalizePatient(response.data) });
  },
  updatePatient: async (patientId: string, patient: Partial<Patient>) => {
    if (USE_MOCK_DATA) {
      const patients = getSavedMockPatients();
      const index = patients.findIndex((p) => p.id === patientId || p.patientId === patientId);
      if (index === -1) {
        return Promise.reject(new Error(`Patient ${patientId} not found`));
      }
      const updatedPatient = normalizePatient({
        ...patients[index],
        ...patient,
        id: patientId,
      });
      patients[index] = updatedPatient;
      saveMockPatients(patients);
      return Promise.resolve({ data: updatedPatient });
    }
    const response = await api.put<Patient>(`/patients/${patientId}`, patient);
    return Promise.resolve({ data: normalizePatient(response.data) });
  },
  listPatients: async () => {
    if (USE_MOCK_DATA) {
      const patients = seedMockPatientsIfNeeded();
      return Promise.resolve({ data: patients.map(normalizePatient) });
    }
    const response = await api.get<Patient[]>('/patients');
    return Promise.resolve({ data: response.data.map(normalizePatient) });
  },
};

// Prediction endpoints
export const predictionAPI = {
  predictCVDRisk: async (patientId: string) => {
    if (USE_MOCK_DATA) {
      // load the patient record from mock store and base confidences on history
      const { data: patient } = await patientAPI.getPatient(patientId);
      return Promise.resolve({ data: makeMockPrediction(patient) });
    }
    const response = await api.post('/predict', { patientId });
    return Promise.resolve({ data: mapPredictResponseToPrediction(response.data, patientId) });
  },
  predictDemo: async (demoScenario: number) => {
    if (USE_MOCK_DATA) {
      return Promise.resolve({ data: mockPrediction });
    }
    const response = await api.post('/predict', { demoScenario });
    return Promise.resolve({ data: mapPredictResponseToPrediction(response.data, '') });
  },
  getPredictionHistory: (patientId: string) =>
    USE_MOCK_DATA
      ? Promise.resolve({ data: [makeMockPrediction()] })
      : api.get<Prediction[]>(`/predictions/${patientId}/history`),
  getAllPredictions: () =>
    USE_MOCK_DATA
      ? Promise.resolve({ data: [makeMockPrediction()] })
      : api.get<PredictionRecord[]>('/predictions'),
};

// SHAP explanation endpoints
export const shapeAPI = {
  explainPrediction: (predictionId: string) =>
    USE_MOCK_DATA
      ? Promise.resolve({ data: { shap_values: mockPrediction.shapValues } })
      : api.get(`/explanations/${predictionId}`),
  generateSHAPChart: (predictionId: string) =>
    USE_MOCK_DATA
      ? Promise.resolve({ data: { chart: 'mock_chart_data' } })
      : api.get(`/explanations/${predictionId}/chart`),
};

// Model metrics endpoints
export const metricsAPI = {
  getMetrics: () =>
    USE_MOCK_DATA
      ? Promise.resolve({ data: mockModelMetrics })
      : api.get('/metrics/all'),
  getModelComparison: () =>
    USE_MOCK_DATA
      ? Promise.resolve({ data: mockModelMetrics })
      : api.get('/metrics/comparison'),
};

// History/Records endpoints
export const recordsAPI = {
  savePrediction: (record: PredictionRecord) =>
    USE_MOCK_DATA
      ? Promise.resolve({ data: record })
      : api.post('/records/predictions', record),
  getPredictionRecords: () =>
    USE_MOCK_DATA
      ? Promise.resolve({
          data: getSavedMockPatients().map((patient) => ({
            id: `REC-${patient.id}`,
            patientId: patient.id,
            patientName: patient.name,
            prediction: makeMockPrediction(patient),
            timestamp: new Date(),
          })) as PredictionRecord[],
        })
      : api.get<PredictionRecord[]>('/records/predictions'),
  exportPredictions: (format: 'csv' | 'json' | 'pdf') =>
    USE_MOCK_DATA
      ? Promise.resolve({ data: new Blob(['mock_data'], { type: 'text/plain' }) })
      : api.get(`/records/export?format=${format}`, { responseType: 'blob' }),
};

export default api;
