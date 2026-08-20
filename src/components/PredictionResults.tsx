import React from 'react';
import type { Patient, Prediction } from '../utils/types';
import CVDPredictionsDisplay from './CVDPredictionsDisplay';
import { predictionAPI } from '../utils/predictionAPI';
import jsPDF from 'jspdf';
import html2canvas from 'html2canvas';

interface PredictionResultsProps {
  prediction: Prediction;
  patient?: Patient;
  isLoading?: boolean;
  onGenerateReport?: () => void;
  onViewSHAP?: () => void;
}

const getRiskColor = (
  level: string
): { bg: string; text: string; border: string } => {
  switch (level) {
    case 'Critical':
      return {
        bg: 'bg-red-50',
        text: 'text-red-900',
        border: 'border-red-300',
      };
    case 'High':
      return {
        bg: 'bg-orange-50',
        text: 'text-orange-900',
        border: 'border-orange-300',
      };
    case 'Medium':
      return {
        bg: 'bg-yellow-50',
        text: 'text-yellow-900',
        border: 'border-yellow-300',
      };
    case 'Low':
      return {
        bg: 'bg-green-50',
        text: 'text-green-900',
        border: 'border-green-300',
      };
    default:
      return {
        bg: 'bg-gray-50',
        text: 'text-gray-900',
        border: 'border-gray-300',
      };
  }
};

const PredictionResults: React.FC<PredictionResultsProps> = ({
  prediction,
  patient,
  isLoading,
  onGenerateReport,
  onViewSHAP,
}) => {
  const riskColors = getRiskColor(prediction.riskLevel);

  // Extract CVD predictions once for safe access and clean rendering
  const heartFailureData = prediction.cvdPredictions?.find(
    (item) => item.condition === 'Heart Failure'
  );
  const ihdData = prediction.cvdPredictions?.find(
    (item) => item.condition === 'Ischemic Heart Disease'
  );

  // Local UI state for running on-demand prediction and report export
  const [patientCode, setPatientCode] = React.useState<string>('');
  const [loading, setLoading] = React.useState<boolean>(false);
  const [result, setResult] = React.useState<any>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await predictionAPI.predictPatientRisk(patientCode, { savePlots: true });
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  const exportPDF = async () => {
    if (!result && !patient) return;
    const input = document.getElementById('prediction-report');
    if (!input) return;
    const canvas = await html2canvas(input as HTMLElement);
    const imgData = canvas.toDataURL('image/png');
    const pdf = new jsPDF({ unit: 'px', format: 'a4' });
    const imgProps = (pdf as any).getImageProperties(imgData);
    const pdfWidth = pdf.internal.pageSize.getWidth();
    const pdfHeight = (imgProps.height * pdfWidth) / imgProps.width;
    pdf.addImage(imgData, 'PNG', 0, 0, pdfWidth, pdfHeight);
    pdf.save(`${patientCode || (patient?.patientId ?? patient?.id ?? 'prediction')}_report.pdf`);
  };

  if (isLoading) {
    return (
      <div className="flex justify-center items-center p-12">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-medical-clinical"></div>
      </div>
    );
  }

  return (
    <div id="prediction-report" className={`${riskColors.bg} border-2 ${riskColors.border} rounded-lg p-8 ${riskColors.text}`}>
      <h2 className="section-title text-medical-navy mb-6">
        CardiRisk Assist Prediction Summary
      </h2>
      <p className="text-gray-600 mb-8">
        Clinical risk assessment for heart failure and ischemic heart disease over the next 12 months.
      </p>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-8 mb-8">
        <div className="bg-white rounded-lg p-6 shadow-md border-l-4 border-medical-emerald">
          <div className="text-center">
            <p className="text-gray-600 text-sm font-medium mb-2">Combined 12-Month Risk Score</p>
            <div className="metric-value">{(prediction.riskScore * 100).toFixed(1)}%</div>
            <p className="metric-label">Risk score for heart failure and IHD within 12 months</p>
          </div>
        </div>
        <div className="bg-white rounded-lg p-6 shadow-md border-l-4 border-medical-clinical">
          <div className="text-center">
            <p className="text-gray-600 text-sm font-medium mb-2">Risk Category</p>
            <div className="text-3xl font-bold mb-2">
              <span className={`${riskColors.text}`}>{prediction.riskLevel}</span>
            </div>
            <p className="metric-label">Confidence: {(prediction.confidence * 100).toFixed(1)}%</p>
          </div>
        </div>
        <div className="bg-white rounded-lg p-6 shadow-md border-l-4 border-slate-400">
          <div className="text-center">
            <p className="text-gray-600 text-sm font-medium mb-2">Heart Failure Risk</p>
            <div className="text-3xl font-bold text-slate-900 mb-2">
              {heartFailureData
                ? `${(heartFailureData.probability * 100).toFixed(1)}%`
                : 'Calculating...'}
            </div>
            <p className="metric-label">12-month heart failure risk estimate</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-8">
        <div className="bg-white rounded-lg p-6 shadow-md border-l-4 border-indigo-400">
          <div className="text-center">
            <p className="text-gray-600 text-sm font-medium mb-2">IHD Risk</p>
            <div className="text-3xl font-bold text-indigo-700 mb-2">
              {ihdData
                ? `${(ihdData.probability * 100).toFixed(1)}%`
                : 'Calculating...'}
            </div>
            <p className="metric-label">Ischemic heart disease risk</p>
          </div>
        </div>
        <div className="bg-white rounded-lg p-6 shadow-md border-l-4 border-slate-400">
          <div className="text-center">
            <p className="text-gray-600 text-sm font-medium mb-2">Last Updated</p>
            <div className="text-xl font-semibold text-slate-900 mb-2">
              {new Date(prediction.timestamp).toLocaleString()}
            </div>
            <p className="metric-label">Clinical review timestamp</p>
          </div>
        </div>
      </div>

      {/* Risk Level Explanation */}
      <div className="bg-white rounded-lg p-6 shadow-md mb-6 border-l-4 border-medical-emerald">
        <h3 className="subsection-title">Clinical Assessment</h3>
        <p className="text-gray-700 leading-relaxed">{prediction.explanation}</p>
      </div>

      <div className="flex flex-col sm:flex-row gap-4 mb-6">
        {onGenerateReport ? (
          <button
            onClick={onGenerateReport}
            className="btn-medical-primary w-full sm:w-auto"
          >
            Generate Clinical Report (PDF)
          </button>
        ) : null}
        {onViewSHAP ? (
          <button
            onClick={onViewSHAP}
            className="btn-medical-secondary w-full sm:w-auto"
          >
            View SHAP Explanation
          </button>
        ) : null}
        {(result || patient) && (
          <button onClick={exportPDF} className="btn-medical-secondary w-full sm:w-auto">
            Export PDF
          </button>
        )}
      </div>

      {/* CVD Condition Predictions */}
      {prediction.cvdPredictions && prediction.cvdPredictions.length > 0 && (
        <CVDPredictionsDisplay predictions={prediction.cvdPredictions} />
      )}

      {/* Patient Summary */}
      {patient ? (
        <div className="bg-white rounded-lg p-6 shadow-md border-l-4 border-slate-400 mb-6">
          <h3 className="subsection-title">Patient Summary</h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mt-4">
            <div>
              <p className="text-xs text-gray-600 uppercase font-semibold">Name</p>
              <p className="text-sm font-medium text-medical-navy">{patient.name}</p>
            </div>
            <div>
              <p className="text-xs text-gray-600 uppercase font-semibold">Patient ID</p>
              <p className="text-sm font-mono text-medical-navy">{patient.patientId || patient.id}</p>
            </div>
            <div>
              <p className="text-xs text-gray-600 uppercase font-semibold">Age / Gender</p>
              <p className="text-sm text-medical-navy">{patient.age} / {patient.gender}</p>
                <form onSubmit={handleSubmit} style={{ marginBottom: 12 }}>
                  <div>
                    <label>Patient Code: </label>
                    <input
                      value={patientCode}
                      onChange={(e) => setPatientCode(e.target.value)}
                      placeholder="PAT-XXXX"
                      required
                    />
                  </div>
                  <button type="submit" disabled={loading}>
                    {loading ? "Predicting..." : "Run Prediction"}
                  </button>
                </form>
            </div>
            <div>
              <p className="text-xs text-gray-600 uppercase font-semibold">Clinician</p>
              <p className="text-sm text-medical-navy">{patient.assignedClinician || 'N/A'}</p>
            </div>
          </div>
        </div>
      ) : null}

      {/* Model Information */}
      <div className="bg-white rounded-lg p-6 shadow-md border-l-4 border-medical-clinical">
        <h3 className="subsection-title">Model Information</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
          <div>
            <p className="text-xs text-gray-600 uppercase font-semibold">
              Model
            </p>
            <p className="text-lg font-bold text-medical-navy">
              {prediction.model}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-600 uppercase font-semibold">
              Prediction ID
            </p>
            <p className="text-sm font-mono text-medical-navy truncate">
              {prediction.id}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-600 uppercase font-semibold">
              Timestamp
            </p>
            <p className="text-sm text-medical-navy">
              {new Date(prediction.timestamp).toLocaleString()}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-600 uppercase font-semibold">
              Status
            </p>
            <p className="text-sm">
              <span className="inline-block px-3 py-1 bg-green-100 text-green-800 rounded-full text-xs font-semibold">
                Completed
              </span>
            </p>
          </div>
        </div>
      </div>

      {/* Risk Interpretation Guide */}
      <div className="mt-6 bg-blue-50 border border-blue-200 rounded-lg p-4">
        <p className="text-sm text-blue-900">
          <strong>Note:</strong> This prediction is for clinical support only
          and should be reviewed by qualified healthcare professionals. All
          results are subject to individual medical evaluation.
        </p>
      </div>
    </div>
  );
};

export default PredictionResults;
