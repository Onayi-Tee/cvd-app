/**
 * B-EHRT Prediction API Integration for React/TypeScript
 * 
 * This file shows how to integrate the new /predict-patient endpoint
 * with your React frontend components.
 */

import axios, { AxiosError } from 'axios';

// ==================== Type Definitions ====================

interface RiskScore {
  condition: string;
  probability: number;
  risk_level: 'Low' | 'Medium' | 'High' | 'Critical';
}

interface SHAPValue {
  feature: string;
  impact: number;
  absImpact: number;
  direction: string;
}

interface PredictPatientResponse {
  prediction_id: string;
  patient_code: string;
  patient_id: number;
  model_name: string;
  timestamp: string;
  risk_scores: RiskScore[];
  overall_risk_score: number;
  overall_risk_level: 'Low' | 'Medium' | 'High' | 'Critical';
  confidence: number;
  shap_values: SHAPValue[];
  explanation: string;
  clinical_data_used: {
    patient_code: string;
    age: number;
    gender: string;
    clinical_sequence_length: number;
  };
  saved_to_db: boolean;
}

interface PredictionHistory {
  patient_code: string;
  prediction_count: number;
  predictions: Array<{
    id: string;
    risk_score: number;
    risk_level: string;
    confidence: number;
    heart_failure_probability: number;
    ihd_probability: number;
    timestamp: string;
    explanation: string;
  }>;
}

// ==================== API Client ====================

const API_BASE_URL = (import.meta.env.VITE_API_URL as string) || 'http://localhost:5000/api';
const APP_BASE_URL = API_BASE_URL.replace(/\/api\/?$/, '');

export const predictionAPI = {
  /**
   * Predict CVD risk for a patient using B-EHRT model
   */
  async predictPatientRisk(
    patientId: string,
    options?: {
      savePlots?: boolean;
      topK?: number;
    }
  ): Promise<PredictPatientResponse> {
    try {
      const response = await axios.post<PredictPatientResponse>(
        `${API_BASE_URL}/predict`,
        {
          patientId,
          savePlots: options?.savePlots ?? true,
          topK: options?.topK ?? 10,
        }
      );
      return response.data;
    } catch (error) {
      throw new PredictionError(error as AxiosError);
    }
  },

  async predictDemo(scenario: number): Promise<PredictPatientResponse> {
    try {
      const response = await axios.post<PredictPatientResponse>(
        `${API_BASE_URL}/predict`,
        {
          demoScenario: scenario,
        }
      );
      return response.data;
    } catch (error) {
      throw new PredictionError(error as AxiosError);
    }
  },

  /**
   * Get prediction history for a patient
   */
  async getPatientPredictions(
    patientCode: string,
    clinicianId: number,
    limit: number = 10
  ): Promise<PredictionHistory> {
    try {
      const response = await axios.get<PredictionHistory>(
        `${API_BASE_URL}/patient-predictions/${patientCode}`,
        {
          params: {
            clinician_id: clinicianId,
            limit,
          },
        }
      );
      return response.data;
    } catch (error) {
      throw new PredictionError(error as AxiosError);
    }
  },

  /**
   * Check if prediction service is healthy
   */
  async checkServiceHealth() {
    try {
      const response = await axios.get(`${APP_BASE_URL}/health`);
      return response.data;
    } catch (error) {
      throw new PredictionError(error as AxiosError);
    }
  },
};

// ==================== Custom Error Class ====================

class PredictionError extends Error {
  constructor(error: AxiosError) {
    const status = error.response?.status || 0;
    const data = error.response?.data as any;
    const detail = data?.detail || error.message;

    let message = 'Prediction request failed';

    if (status === 404) {
      message = `Patient not found: ${detail}`;
    } else if (status === 403) {
      message = `Clinician authorization failed: ${detail}`;
    } else if (status === 503) {
      message = 'Prediction service unavailable. Backend starting up?';
    } else if (status >= 400 && status < 500) {
      message = `Invalid request: ${detail}`;
    } else if (status >= 500) {
      message = `Server error: ${detail}`;
    }

    super(message);
    this.name = 'PredictionError';
  }
}

// ==================== React Hooks ====================

import { useState, useCallback } from 'react';

/**
 * Hook for running patient predictions
 */
export function usePatientPrediction() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [prediction, setPrediction] = useState<PredictPatientResponse | null>(null);

  const predict = useCallback(
    async (
      patientCode: string,
      options?: { savePlots?: boolean; topK?: number }
    ) => {
      setLoading(true);
      setError(null);
      try {
        const result = await predictionAPI.predictPatientRisk(patientCode, options);
        setPrediction(result);
        return result;
      } catch (err: any) {
        const errorMsg = err instanceof Error ? err.message : 'Unknown error';
        setError(errorMsg);
        throw err;
      } finally {
        setLoading(false);
      }
    },
    []
  );

  return { predict, prediction, loading, error };
}

/**
 * Hook for retrieving prediction history
 */
export function usePredictionHistory() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<PredictionHistory | null>(null);

  const fetchHistory = useCallback(
    async (patientCode: string, clinicianId: number, limit?: number) => {
      setLoading(true);
      setError(null);
      try {
        const result = await predictionAPI.getPatientPredictions(
          patientCode,
          clinicianId,
          limit
        );
        setHistory(result);
        return result;
      } catch (err: any) {
        const errorMsg = err instanceof Error ? err.message : 'Unknown error';
        setError(errorMsg);
        throw err;
      } finally {
        setLoading(false);
      }
    },
    []
  );

  return { fetchHistory, history, loading, error };
}

// ==================== Component Examples ====================

/**
 * Example: Prediction Results Display Component
 */
export function PredictionResultsDisplay({
  prediction,
  loading,
  error,
}: {
  prediction: PredictPatientResponse | null;
  loading: boolean;
  error: string | null;
}) {
  if (loading) {
    return <div className="p-4">Running prediction...</div>;
  }

  if (error) {
    return <div className="p-4 text-red-600">Error: {error}</div>;
  }

  if (!prediction) {
    return null;
  }

  const getRiskColor = (level: string) => {
    switch (level) {
      case 'Critical':
        return 'bg-red-100 border-red-500';
      case 'High':
        return 'bg-orange-100 border-orange-500';
      case 'Medium':
        return 'bg-yellow-100 border-yellow-500';
      default:
        return 'bg-green-100 border-green-500';
    }
  };

  return (
    <div className="space-y-4">
      {/* Overall Risk */}
      <div className={`border-2 p-4 rounded-lg ${getRiskColor(prediction.overall_risk_level)}`}>
        <h3 className="font-bold text-lg">Overall CVD Risk</h3>
        <p className="text-2xl font-bold">
          {(prediction.overall_risk_score * 100).toFixed(1)}%
        </p>
        <p className="text-lg font-semibold">{prediction.overall_risk_level} Risk</p>
        <p className="text-sm">
          Confidence: {(prediction.confidence * 100).toFixed(1)}%
        </p>
      </div>

      {/* Condition-Specific Risks */}
      <div className="space-y-2">
        <h3 className="font-bold">Condition-Specific Risks:</h3>
        {prediction.risk_scores.map((risk, idx) => (
          <div key={idx} className="flex justify-between items-center p-2 bg-gray-50 rounded">
            <span className="font-medium">{risk.condition}</span>
            <span className="text-lg font-semibold">{(risk.probability * 100).toFixed(1)}%</span>
            <span className={`px-3 py-1 rounded text-sm font-semibold ${
              risk.risk_level === 'Critical' ? 'bg-red-300' :
              risk.risk_level === 'High' ? 'bg-orange-300' :
              risk.risk_level === 'Medium' ? 'bg-yellow-300' :
              'bg-green-300'
            }`}>
              {risk.risk_level}
            </span>
          </div>
        ))}
      </div>

      {/* Top Contributing Factors */}
      <div className="space-y-2">
        <h3 className="font-bold">Top Contributing Factors:</h3>
        {prediction.shap_values.slice(0, 5).map((shap, idx) => (
          <div key={idx} className="flex items-center space-x-2 p-2 bg-gray-50 rounded">
            <span className="text-sm text-gray-600">{idx + 1}.</span>
            <span className="flex-1">{shap.feature}</span>
            <span className={`font-semibold ${
              shap.impact > 0 ? 'text-red-600' : 'text-green-600'
            }`}>
              {shap.impact > 0 ? '+' : ''}{shap.impact.toFixed(3)}
            </span>
          </div>
        ))}
      </div>

      {/* Explanation */}
      <div className="p-3 bg-blue-50 rounded">
        <h3 className="font-bold mb-2">Clinical Summary:</h3>
        <p className="text-sm">{prediction.explanation}</p>
      </div>

      {/* Metadata */}
      <div className="text-xs text-gray-500 pt-2 border-t">
        <p>Prediction ID: {prediction.prediction_id}</p>
        <p>Timestamp: {new Date(prediction.timestamp).toLocaleString()}</p>
        <p>Saved to Database: {prediction.saved_to_db ? '✓' : '✗'}</p>
      </div>
    </div>
  );
}

/**
 * Example: Prediction History Component
 */
export function PredictionHistoryDisplay({
  history,
  loading,
  error,
}: {
  history: PredictionHistory | null;
  loading: boolean;
  error: string | null;
}) {
  if (loading) {
    return <div className="p-4">Loading prediction history...</div>;
  }

  if (error) {
    return <div className="p-4 text-red-600">Error: {error}</div>;
  }

  if (!history || history.prediction_count === 0) {
    return <div className="p-4 text-gray-500">No predictions found</div>;
  }

  return (
    <div className="space-y-3">
      <h3 className="font-bold text-lg">
        Prediction History ({history.prediction_count})
      </h3>
      {history.predictions.map((pred, idx) => (
        <div key={idx} className="border p-3 rounded">
          <div className="flex justify-between items-start">
            <div>
              <p className="font-semibold">{new Date(pred.timestamp).toLocaleString()}</p>
              <p className="text-sm text-gray-600">
                Risk: {(pred.risk_score * 100).toFixed(1)}% ({pred.risk_level})
              </p>
              <p className="text-xs text-gray-500 mt-1">
                HF: {(pred.heart_failure_probability * 100).toFixed(1)}% | 
                IHD: {(pred.ihd_probability * 100).toFixed(1)}%
              </p>
            </div>
            <span className="text-sm bg-gray-200 px-2 py-1 rounded">
              {pred.confidence > 0.8 ? '✓ High Confidence' : '⚠ Medium Confidence'}
            </span>
          </div>
        </div>
      ))}
    </div>
  );
}

/**
 * Example: Complete Prediction Component
 */
export function PatientPredictionPanel({ patientCode, clinicianId }: any) {
  const { predict, prediction, loading: predictLoading, error: predictError } =
    usePatientPrediction();
  const { fetchHistory, history, loading: historyLoading, error: historyError } =
    usePredictionHistory();

  const handlePredict = async () => {
    await predict(patientCode, clinicianId);
  };

  const handleViewHistory = async () => {
    await fetchHistory(patientCode, clinicianId);
  };

  return (
    <div className="space-y-4 p-4 bg-white rounded-lg shadow">
      <h2 className="text-xl font-bold">CVD Risk Prediction</h2>

      <div className="flex gap-2">
        <button
          onClick={handlePredict}
          disabled={predictLoading}
          className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:bg-gray-400"
        >
          {predictLoading ? 'Running Prediction...' : 'Run Prediction'}
        </button>
        <button
          onClick={handleViewHistory}
          disabled={historyLoading}
          className="px-4 py-2 bg-gray-600 text-white rounded hover:bg-gray-700 disabled:bg-gray-400"
        >
          {historyLoading ? 'Loading...' : 'View History'}
        </button>
      </div>

      {/* Prediction Results */}
      {prediction && (
        <PredictionResultsDisplay
          prediction={prediction}
          loading={false}
          error={null}
        />
      )}
      {predictError && <div className="text-red-600 p-2">{predictError}</div>}

      {/* History Results */}
      {history && (
        <PredictionHistoryDisplay history={history} loading={false} error={null} />
      )}
      {historyError && <div className="text-red-600 p-2">{historyError}</div>}
    </div>
  );
}

export default {
  predictionAPI,
  usePatientPrediction,
  usePredictionHistory,
  PredictionResultsDisplay,
  PredictionHistoryDisplay,
  PatientPredictionPanel,
};
