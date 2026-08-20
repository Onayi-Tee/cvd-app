import { useState, useEffect, useMemo } from 'react';
import { Toaster, toast } from 'react-hot-toast';
import './App.css';
import { jsPDF } from 'jspdf';
import LoginSignupPage from './components/LoginSignupPage';
import PatientInputForm from './components/PatientInputForm';
import PatientListPage from './components/PatientListPage';
import PredictionResults from './components/PredictionResults';
import SHAPVisualization from './components/SHAPVisualization';
import ClinicalExplainabilityPanel from './components/ClinicalExplainabilityPanel';
import PredictionHistory from './components/PredictionHistory';
import ResourcesSection from './components/ResourcesSection';
import PerformancePage from './components/PerformancePage';
import { useAuth, type UserRole } from './context/AuthContext';
import type { Patient, Prediction, PredictionRecord } from './utils/types';
import {
  patientAPI,
  predictionAPI,
  recordsAPI,
  metricsAPI,
} from './utils/api';
// keep metrics mock as fallback
import { mockModelMetrics } from './utils/mockData';

type AppPage =
  | 'dashboard'
  | 'patient-registration'
  | 'risk-prediction'
  | 'patients'
  | 'results'
  | 'history'
  | 'performance'
  | 'shap'
  | 'reports'
  | 'resources';

function App() {
  const { user, logout, isAuthenticated } = useAuth();
  const [currentPage, setCurrentPage] = useState<AppPage>('dashboard');
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [patientData, setPatientData] = useState<Patient | null>(null);
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null);
  const [patientSearchQuery, setPatientSearchQuery] = useState('');
  const [patients, setPatients] = useState<Patient[]>([]);
  const [patientsLoading, setPatientsLoading] = useState(false);
  const filteredPatients = useMemo(() => {
    const query = patientSearchQuery.trim().toLowerCase();
    if (!query) {
      return patients;
    }
    return patients.filter((patient) =>
      patient.name.toLowerCase().includes(query) ||
      patient.id.toLowerCase().includes(query) ||
      (patient.assignedClinician?.toLowerCase().includes(query) ?? false) ||
      patient.history?.some((code) => code.toLowerCase().includes(query)) ||
      false,
    );
  }, [patients, patientSearchQuery]);
  const [predictionHistory, setPredictionHistory] = useState<
    PredictionRecord[]
  >([]);
  const [isLoading, setIsLoading] = useState(false);
  const [modelMetrics, setModelMetrics] = useState(mockModelMetrics); // local fallback

  const loadPatients = async () => {
    setPatientsLoading(true);
    try {
      const { data } = await patientAPI.listPatients();
      setPatients(data);
    } catch (err) {
      console.warn('failed to fetch patients', err);
    } finally {
      setPatientsLoading(false);
    }
  };

  // Show welcome message when user logs in
  useEffect(() => {
    if (isAuthenticated && user) {
      const roleDisplay =
        user.role === 'doctor'
          ? 'Doctor'
          : user.role === 'admin'
          ? 'Admin'
          : 'Nurse';
      toast.success(`Welcome ${roleDisplay} ${user.username}! 👋`, {
        duration: 4000,
        position: 'top-center',
      });
    }
  }, [isAuthenticated, user]);

  // fetch history whenever user navigates to history page
  useEffect(() => {
    if (currentPage === 'history') {
      recordsAPI
        .getPredictionRecords()
        .then((res) => setPredictionHistory(res.data))
        .catch((err) => {
          console.warn('failed to fetch history', err);
        });
    }

    if (currentPage === 'patients') {
      loadPatients();
    }

    if (currentPage === 'risk-prediction') {
      loadPatients();
    }

    if (currentPage === 'performance') {
      metricsAPI
        .getMetrics()
        .then((res) => setModelMetrics(res.data))
        .catch((err) => {
          console.warn('failed to fetch metrics', err);
        });
    }
  }, [currentPage]);

  const handlePatientSave = async (patient: Patient) => {
    setIsLoading(true);

    try {
      const { id: _omit, createdAt: _om2, ...createPayload } = patient as any;
      const { data: savedPatient } = await patientAPI.createPatient(createPayload);
      setPatientData(savedPatient as Patient);
      toast.success(`Patient ${savedPatient.name} saved successfully.`, {
        duration: 3000,
        position: 'top-right',
      });
      setCurrentPage('dashboard');
    } catch (error: any) {
      console.error(error);
      toast.error('Failed to save patient. Please try again.', {
        duration: 3000,
        position: 'top-right',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleRiskPatientSelect = (patient: Patient) => {
    setSelectedPatient(patient);
    toast.success(`${patient.name} loaded for prediction.`, {
      duration: 2000,
      position: 'top-right',
    });
  };

  const clearSelectedPatient = () => {
    setSelectedPatient(null);
    setPatientSearchQuery('');
  };

  const handleRiskPredict = async (patient: Patient) => {
    setIsLoading(true);

    try {
      setPatientData(patient);
      const response = await predictionAPI.predictCVDRisk(patient.id);
      const newPrediction = response.data as Prediction;
      setPrediction(newPrediction);

      try {
        const { data: history } = await recordsAPI.getPredictionRecords();
        setPredictionHistory(history as PredictionRecord[]);
      } catch (err) {
        console.warn('could not fetch history', err);
      }

      setCurrentPage('results');
      toast.success(`Prediction generated for ${patient.name}!`, {
        duration: 3000,
        position: 'top-right',
      });
    } catch (error: any) {
      console.error(error);
      const message =
        error?.response?.data?.detail ||
        error?.response?.data?.message ||
        error?.message ||
        'Failed to generate prediction. Please try again.';
      toast.error(`Prediction failed: ${message}`, {
        duration: 5000,
        position: 'top-right',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleExportPredictions = async (format: 'csv' | 'json' | 'pdf') => {
    if (predictionHistory.length === 0) {
      toast.error('No predictions to export', {
        duration: 2000,
        position: 'top-right',
      });
      return;
    }

    try {
      const resp = await recordsAPI.exportPredictions(format);
      // responseType blob already set in api utility
      const blob = new Blob([resp.data], {
        type:
          format === 'json'
            ? 'application/json'
            : format === 'csv'
            ? 'text/csv'
            : 'application/pdf',
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `predictions.${format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);

      toast.success(`Exported ${predictionHistory.length} records as ${format}`, {
        duration: 2000,
        position: 'top-right',
      });
    } catch (err) {
      console.error('export failed', err);
      toast.error('Export failed', { duration: 2000, position: 'top-right' });
    }
  };


  const handleGenerateReport = () => {
    if (!prediction || !patientData || !user) {
      toast.error('No prediction or patient record available for report generation.', {
        duration: 2500,
        position: 'top-right',
      });
      return;
    }

    const doc = new jsPDF({ unit: 'pt', format: 'a4' });
    const margin = 40;
    const pageWidth = doc.internal.pageSize.getWidth();
    const contentWidth = pageWidth - margin * 2;
    let y = 40;

    const reportId = `SHR-${prediction.id.slice(0, 8).toUpperCase()}`;
    const reportDate = new Date().toLocaleString();
    const hfPrediction = prediction.cvdPredictions?.find((item) => item.condition === 'Heart Failure');
    const ihdPrediction = prediction.cvdPredictions?.find((item) => item.condition === 'Ischemic Heart Disease');
    const shapFeatures = prediction.shapValues
      .slice()
      .sort((a, b) => Math.abs(b.impact) - Math.abs(a.impact))
      .slice(0, 6);
    const maxImpact = Math.max(...shapFeatures.map((item) => Math.abs(item.impact)), 0.0001);

    doc.setFontSize(10);
    doc.setTextColor('#334155');
    doc.text('CardiRisk Assist', margin, y);
    doc.text(`Report ID: ${reportId}`, pageWidth - margin, y, { align: 'right' });
    y += 14;
    doc.text(`Generated: ${reportDate}`, pageWidth - margin, y, { align: 'right' });
    y += 24;

    doc.setFontSize(18);
    doc.setTextColor('#0f172a');
    doc.text('CARDIOVASCULAR RISK REPORT', pageWidth / 2, y, { align: 'center' });
    y += 22;
    doc.setFontSize(10);
    doc.setTextColor('#475569');
    doc.text('AI-powered clinical risk prediction with explainable SHAP feature impact.', margin, y);
    y += 22;

    // Patient details block
    doc.setFillColor('#f8fafc');
    doc.rect(margin, y, contentWidth, 90, 'F');
    doc.setDrawColor('#cbd5e1');
    doc.rect(margin, y, contentWidth, 90);

    doc.setFontSize(10);
    doc.setTextColor('#0f172a');
    doc.text(`Patient: ${patientData.name}`, margin + 10, y + 20);
    doc.text(`Patient ID: ${patientData.patientId || patientData.id}`, margin + 10, y + 36);
    doc.text(`Age / Gender: ${patientData.age} / ${patientData.gender}`, margin + 10, y + 52);
    doc.text(`Clinician: ${patientData.assignedClinician || 'N/A'}`, margin + 10, y + 68);

    doc.text(`Source: EHR`, pageWidth - margin - 180, y + 20);
    doc.text(`Conditions: ${patientData.medicalConditions?.join(', ') || 'N/A'}`, pageWidth - margin - 180, y + 36);
    y += 110;

    // Risk score summary cards
    const cardWidth = (contentWidth - 32) / 3;
    const cardHeight = 80;
    const drawCard = (x: number, label: string, value: string, note: string, fillColor: string) => {
      doc.setFillColor(fillColor);
      doc.rect(x, y, cardWidth, cardHeight, 'F');
      doc.setDrawColor('#cbd5e1');
      doc.rect(x, y, cardWidth, cardHeight);
      doc.setFontSize(9);
      doc.setTextColor('#1e293b');
      doc.text(label, x + 10, y + 18);
      doc.setFontSize(20);
      doc.setTextColor('#0f172a');
      doc.text(value, x + 10, y + 42);
      doc.setFontSize(9);
      doc.setTextColor('#334155');
      doc.text(note, x + 10, y + 60);
    };

    const hfScore = ((hfPrediction?.probability ?? prediction.probability) * 100).toFixed(1);
    const ihdScore = ((ihdPrediction?.probability ?? prediction.probability) * 100).toFixed(1);

    drawCard(margin, 'Overall Risk Score', `${(prediction.riskScore * 100).toFixed(1)}%`, prediction.riskLevel, '#eef2ff');
    drawCard(margin + cardWidth + 8, 'Heart Failure Risk', `${hfScore}%`, hfPrediction?.riskLevel || 'N/A', '#fff7ed');
    drawCard(margin + (cardWidth + 8) * 2, 'IHD Risk', `${ihdScore}%`, ihdPrediction?.riskLevel || 'N/A', '#eff6ff');
    y += cardHeight + 24;

    // Explanation and interpretation
    doc.setFontSize(14);
    doc.setTextColor('#0f172a');
    doc.text('Clinical Summary', margin, y);
    y += 18;
    doc.setFontSize(10);
    doc.setTextColor('#475569');
    const explanationLines = doc.splitTextToSize(prediction.explanation || 'No explanation available.', contentWidth);
    doc.text(explanationLines, margin, y);
    y += explanationLines.length * 14 + 18;

    doc.setFontSize(12);
    doc.setTextColor('#0f172a');
    doc.text('Key Risk Factors (SHAP Explanation)', margin, y);
    y += 16;

    const barStart = margin;
    const barLabelWidth = 130;
    const barMaxWidth = contentWidth - barLabelWidth - 80;
    const barHeight = 12;

    shapFeatures.forEach((item) => {
      if (y + 40 > 760) {
        doc.addPage();
        y = 40;
      }
      const label = item.feature.replace(/_/g, ' ');
      doc.setFontSize(9);
      doc.setTextColor('#334155');
      doc.text(label, barStart, y + 10);

      const filledWidth = Math.max(20, Math.min(barMaxWidth, (Math.abs(item.impact) / maxImpact) * barMaxWidth));
      doc.setFillColor(item.impact >= 0 ? '#dc2626' : '#2563eb');
      doc.rect(barStart + barLabelWidth, y + 2, filledWidth, barHeight, 'F');
      doc.setFillColor('#e2e8f0');
      doc.rect(barStart + barLabelWidth + filledWidth, y + 2, barMaxWidth - filledWidth, barHeight, 'F');

      doc.setFontSize(9);
      doc.setTextColor('#0f172a');
      doc.text(`${item.impact >= 0 ? '+' : '-'}${Math.abs(item.impact).toFixed(3)}`, barStart + barLabelWidth + barMaxWidth + 6, y + 10);
      y += barHeight + 18;
    });

    // Clinical detail summary
    if (y + 130 > 780) {
      doc.addPage();
      y = 40;
    }

    doc.setFontSize(14);
    doc.setTextColor('#0f172a');
    doc.text('Patient Clinical Summary', margin, y);
    y += 18;
    doc.setFontSize(10);
    doc.setTextColor('#334155');

    const clinicalData = [
      ['Blood Pressure', patientData.labResults?.bloodPressure ?? 'N/A'],
      ['Total Cholesterol', patientData.labResults?.totalCholesterol ? `${patientData.labResults.totalCholesterol} mmol/L` : 'N/A'],
      ['LDL Cholesterol', patientData.labResults?.ldlCholesterol ? `${patientData.labResults.ldlCholesterol} mmol/L` : 'N/A'],
      ['HDL Cholesterol', patientData.labResults?.hdlCholesterol ? `${patientData.labResults.hdlCholesterol} mmol/L` : 'N/A'],
      ['Triglycerides', patientData.labResults?.triglycerides ? `${patientData.labResults.triglycerides} mmol/L` : 'N/A'],
      ['Diabetes Mellitus', patientData.medicalConditions?.includes('Diabetes Mellitus') ? 'Yes' : 'No'],
      ['Smoking Status', patientData.riskFactors?.cardiovascular?.includes('Smoking History') ? 'Former Smoker' : 'Not Recorded'],
      ['BMI', 'N/A'],
    ];

    clinicalData.forEach(([label, value], index) => {
      const column = index % 2;
      const row = Math.floor(index / 2);
      const x = margin + column * (contentWidth / 2);
      const lineY = y + row * 18;
      doc.text(`${label}:`, x, lineY);
      doc.text(`${value}`, x + 140, lineY);
    });
    y += Math.ceil(clinicalData.length / 2) * 18 + 24;

    if (y + 80 > 780) {
      doc.addPage();
      y = 40;
    }

    doc.setFontSize(10);
    doc.setTextColor('#475569');
    doc.text('Risk Interpretation', margin, y);
    y += 16;
    const interpretationLines = [
      'Low Risk: < 30%',
      'Moderate Risk: 30 - 60%',
      'High Risk: > 60%',
    ];
    interpretationLines.forEach((line) => {
      doc.text(`• ${line}`, margin + 8, y);
      y += 14;
    });
    y += 8;
    doc.text('Recommendations:', margin, y);
    y += 14;
    const recommendations = [
      'Patient is at elevated CVD risk and should be reviewed clinically.',
      'Consider cardiovascular evaluation and optimization of modifiable risk factors.',
      'Monitor closely and arrange follow-up care.',
    ];
    recommendations.forEach((line) => {
      const wrapped = doc.splitTextToSize(line, contentWidth - 20);
      doc.text(wrapped, margin + 8, y);
      y += wrapped.length * 14;
    });

    doc.setFontSize(9);
    doc.setTextColor('#94a3b8');
    doc.text(
      'This report is generated by the CardiRisk Assist AI system for clinical decision support only. It does not replace professional medical judgment.',
      margin,
      y,
      { maxWidth: contentWidth }
    );

    doc.save(`SmartHeart_CVDRiskReport_${patientData.patientId || patientData.id}.pdf`);
  };

  const handleViewSHAP = () => {
    setCurrentPage('shap');
  };

  const handleDeleteRecord = (recordId: string) => {
    setPredictionHistory((prev) =>
      prev.filter((r) => r.id !== recordId)
    );
    toast.success('Prediction record deleted', {
      duration: 2000,
      position: 'top-right',
    });
  };

  const handleLogout = () => {
    logout();
    setCurrentPage('dashboard');
    setPrediction(null);

    // Inject two demo prediction records after logout:
    // - one with high HF & IHD risk, one with low HF & IHD risk.
    // Use randomly generated patient IDs and one of four risk score values.
    const lowRiskOptions = [0.05, 0.18];
    const pick = (arr: number[]) => arr[Math.floor(Math.random() * arr.length)];
    const makePatientId = () => `P${Math.random().toString(36).slice(2, 10).toUpperCase()}`;

    const makeRecord = (
      name: string,
      patientId: string,
      hfProb: number,
      ihdProb: number,
      overall: number,
      level: 'Low' | 'Medium' | 'High' | 'Critical'
    ) => {
      const now = new Date();
      return {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        patientId,
        patientName: name,
        prediction: {
          id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
          patientId,
          riskScore: overall,
          riskLevel: level,
          probability: overall,
          confidence: 0.92,
          model: 'BEHRT',
          timestamp: now,
          shapValues: [
            { feature: 'age', value: 65, impact: level === 'High' ? 0.22 : 0.06, direction: level === 'High' ? 'positive' : 'neutral' },
            { feature: 'cholesterol', value: 6.2, impact: level === 'High' ? 0.18 : 0.04, direction: level === 'High' ? 'positive' : 'neutral' },
          ],
          explanation: 'Demo auto-generated prediction for logged-out preview',
          cvdPredictions: [
            { condition: 'Heart Failure', probability: hfProb, riskLevel: hfProb >= 0.2 ? 'High' : 'Low', confidence: 0.85 },
            { condition: 'Ischemic Heart Disease', probability: ihdProb, riskLevel: ihdProb >= 0.2 ? 'High' : 'Low', confidence: 0.8 },
          ],
        },
        timestamp: now,
      } as any;
    };

    // Create a high-risk demo with HF=30% and IHD=45% and SHAP impacts aligned
    const demoHighPatientId = makePatientId();
    const demoHigh = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      patientId: demoHighPatientId,
      patientName: 'Demo High Risk',
      prediction: {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        patientId: demoHighPatientId,
        riskScore: 0.75,
        riskLevel: 'High',
        probability: 0.75,
        confidence: 0.92,
        model: 'BEHRT',
        timestamp: new Date(),
        shapValues: [
          { feature: 'Heart Failure contribution', value: 'HF', impact: 0.30, direction: 'positive' },
          { feature: 'Ischemic Heart Disease contribution', value: 'IHD', impact: 0.45, direction: 'positive' },
          { feature: 'Age', value: 68, impact: 0.05, direction: 'positive' },
          { feature: 'HDL Cholesterol', value: 35, impact: -0.05, direction: 'negative' },
        ],
        explanation: 'Demo auto-generated prediction with HF=30% and IHD=45%.',
        cvdPredictions: [
          { condition: 'Heart Failure', probability: 0.3, riskLevel: 'High', confidence: 0.85 },
          { condition: 'Ischemic Heart Disease', probability: 0.45, riskLevel: 'High', confidence: 0.85 },
        ],
      },
      timestamp: new Date(),
    } as any;

    const demoLow = makeRecord(
      'Demo Low Risk',
      makePatientId(),
      pick(lowRiskOptions),
      pick(lowRiskOptions),
      pick(lowRiskOptions),
      'Low',
    );

    setPredictionHistory((prev) => [demoHigh, demoLow, ...prev]);

    toast.success('Logged out successfully', {
      duration: 2000,
      position: 'top-right',
    });
  };

  const navItems: { key: AppPage; label: string; icon: string; roles: UserRole[] }[] = [
    { key: 'dashboard', label: 'Dashboard', icon: '🏥', roles: ['doctor', 'nurse', 'admin'] },
    { key: 'patient-registration', label: 'Patient Registration', icon: '🩺', roles: ['doctor', 'nurse'] },
    { key: 'risk-prediction', label: 'Risk Prediction', icon: '⚕️', roles: ['doctor', 'nurse'] },
    { key: 'patients', label: 'Patient Directory', icon: '🧑‍⚕️', roles: ['doctor', 'nurse', 'admin'] },
    { key: 'history', label: 'Patient History', icon: '📂', roles: ['doctor', 'nurse', 'admin'] },
    { key: 'performance', label: 'Model Performance', icon: '📈', roles: ['doctor', 'admin'] },
    { key: 'shap', label: 'SHAP Explainability', icon: '🧠', roles: ['doctor', 'nurse', 'admin'] },
    { key: 'reports', label: 'Reports (PDF)', icon: '📄', roles: ['doctor', 'admin'] },
  ];

  // Show login page if not authenticated
  if (!isAuthenticated) {
    return (
      <>
        <Toaster />
        <LoginSignupPage onLoginSuccess={() => setCurrentPage('dashboard')} />
      </>
    );
  }

  return (
    <>
      <Toaster />
      <div className="min-h-screen bg-slate-100 text-slate-900">
        <div className="flex min-h-screen">
          <aside className="hidden lg:flex lg:flex-col w-80 bg-white border-r border-slate-200 shadow-sm">
            <div className="px-6 py-8 border-b border-slate-200">
              <h1 className="text-xl font-bold text-blue-900">CardiRisk Assist</h1>
              <p className="text-sm text-slate-600 mt-1">Clinical EHR & AI risk workflow</p>
            </div>
            <nav className="flex-1 px-4 py-6 space-y-2">
              {navItems
                .filter((item) => user && item.roles.includes(user.role))
                .map((item) => (
                  <button
                    key={item.key}
                    onClick={() => setCurrentPage(item.key)}
                    className={`w-full text-left rounded-2xl px-4 py-3 flex items-center gap-3 text-sm font-medium transition ${
                      currentPage === item.key
                        ? 'bg-blue-50 text-blue-900 shadow-sm border border-blue-100'
                        : 'text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    <span>{item.icon}</span>
                    <span>{item.label}</span>
                  </button>
                ))}
            </nav>
            <div className="px-6 pb-6">
              <button
                onClick={handleLogout}
                className="w-full rounded-2xl bg-red-600 px-4 py-3 text-white font-semibold hover:bg-red-700 transition"
              >
                Logout
              </button>
            </div>
          </aside>

          <div className="flex-1 flex flex-col">
            <header className="bg-white border-b border-slate-200 px-6 py-5 shadow-sm">
              <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                <div>
                  <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Clinical Dashboard</p>
                  <h2 className="text-2xl font-bold text-slate-900">{currentPage === 'dashboard' ? 'Welcome' : navItems.find((item) => item.key === currentPage)?.label}</h2>
                </div>
                <div className="flex flex-wrap items-center gap-3">
                  {user && (
                    <div className="flex items-center gap-3 rounded-2xl bg-slate-50 px-4 py-3 border border-slate-200">
                      <span className="text-lg">{user.role === 'doctor' ? '👨‍⚕️' : user.role === 'admin' ? '🛠️' : '👩‍⚕️'}</span>
                      <div>
                        <p className="text-sm font-semibold text-slate-900">{user.name}</p>
                        <p className="text-xs uppercase text-slate-500">{user.role}</p>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </header>

            <main className="flex-1 overflow-auto p-6">
              {currentPage === 'dashboard' && (
                <div className="space-y-6">
                  <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
                    <div className="card-medical p-6">
                      <p className="text-sm text-slate-500 uppercase tracking-[0.2em] mb-3">Accuracy</p>
                      <p className="text-3xl font-bold text-blue-900">90.04%</p>
                      <p className="text-sm text-slate-600 mt-2">Clinical performance of the latest model.</p>
                    </div>
                    <div className="card-medical p-6">
                      <p className="text-sm text-slate-500 uppercase tracking-[0.2em] mb-3">AUC-OC</p>
                      <p className="text-3xl font-bold text-blue-900">79.17%</p>
                      <p className="text-sm text-slate-600 mt-2">Clinical discrimination performance (AUC-OC).</p>
                    </div>
                    <div className="card-medical p-6">
                      <p className="text-sm text-slate-500 uppercase tracking-[0.2em] mb-3">F1 Score</p>
                      <p className="text-3xl font-bold text-blue-900">33.52</p>
                      <p className="text-sm text-slate-600 mt-2">Balanced precision and recall.</p>
                    </div>
                  </div>
                  <div className="bg-white rounded-3xl shadow-lg p-8 border border-slate-200">
                    <h3 className="text-xl font-semibold text-slate-900 mb-4">CardiRisk Assist</h3>
                    <p className="text-slate-600 leading-relaxed">
                      A secure clinical-grade EHR workflow for nurse and physician use. Register patients, log visit-level risk factors, generate cardiovascular risk predictions, and review SHAP explainability for evidence-based care.
                    </p>
                  </div>
                </div>
              )}

              {currentPage === 'patient-registration' && (
                <div className="space-y-6">
                  <div className="bg-white rounded-3xl shadow-lg p-8 border border-slate-200">
                    <div className="flex flex-col md:flex-row md:justify-between md:items-end gap-4 mb-6">
                      <div>
                        <p className="text-sm uppercase tracking-[0.2em] text-slate-500">Patient Registration</p>
                        <h3 className="text-2xl font-semibold text-slate-900">Structured clinical intake</h3>
                      </div>
                    </div>
                    <PatientInputForm
                      mode="registration"
                      onSubmit={handlePatientSave}
                      isLoading={isLoading}
                    />
                  </div>
                </div>
              )}

              {currentPage === 'risk-prediction' && (
                <div className="space-y-6">
                  <div className="bg-white rounded-3xl shadow-lg p-8 border border-slate-200">
                    <div className="flex flex-col md:flex-row md:justify-between md:items-end gap-4 mb-6">
                      <div>
                        <p className="text-sm uppercase tracking-[0.2em] text-slate-500">Risk Prediction</p>
                        <h3 className="text-2xl font-semibold text-slate-900">Search saved patients and run prediction</h3>
                      </div>
                    </div>

                    <div className="grid gap-6">
                      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-6">
                        <div className="lg:col-span-2">
                          <label className="form-label">Search patients by name or ID</label>
                          <input
                            type="text"
                            value={patientSearchQuery}
                            onChange={(e) => setPatientSearchQuery(e.target.value)}
                            className="form-input"
                            placeholder="Enter patient name or ID"
                          />
                        </div>
                        <div className="flex items-end justify-end">
                          <button
                            type="button"
                            onClick={clearSelectedPatient}
                            className="btn-medical-secondary w-full"
                          >
                            Clear Selection
                          </button>
                        </div>
                      </div>

                      {patientsLoading ? (
                        <div className="rounded-3xl border border-slate-200 bg-slate-50 p-8 text-center text-slate-600">
                          Loading saved patients...
                        </div>
                      ) : selectedPatient ? (
                        <div className="bg-slate-50 rounded-3xl border border-slate-200 p-6">
                          <div className="flex flex-col md:flex-row md:justify-between gap-4 mb-6">
                            <div>
                              <h4 className="text-xl font-semibold text-slate-900">Loaded patient EHR</h4>
                              <p className="text-slate-600">Review the saved clinical profile before running prediction.</p>
                            </div>
                            <button
                              type="button"
                              onClick={() => handleRiskPredict(selectedPatient)}
                              disabled={isLoading}
                              className="btn-medical-primary h-12"
                            >
                              {isLoading ? 'Predicting...' : 'Predict CVD Risk'}
                            </button>
                          </div>

                          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div className="bg-white rounded-xl p-5 border border-slate-200">
                              <p className="text-xs text-slate-500 uppercase tracking-[0.2em] mb-2">Patient Details</p>
                              <p className="font-semibold text-slate-900">{selectedPatient.name}</p>
                              <p className="text-sm text-slate-600">ID: {selectedPatient.patientId || selectedPatient.id}</p>
                              <p className="text-sm text-slate-600">Age: {selectedPatient.age}</p>
                              <p className="text-sm text-slate-600">Gender: {selectedPatient.gender}</p>
                              <p className="text-sm text-slate-600">Clinician: {selectedPatient.assignedClinician || 'N/A'}</p>
                            </div>
                            <div className="bg-white rounded-xl p-5 border border-slate-200">
                              <p className="text-xs text-slate-500 uppercase tracking-[0.2em] mb-2">Clinical History</p>
                              <p className="text-sm text-slate-600">History codes: {selectedPatient.history?.join(', ') || 'None'}</p>
                              <p className="text-sm text-slate-600">Conditions: {selectedPatient.medicalConditions?.join(', ') || 'None'}</p>
                              <p className="text-sm text-slate-600">Medications: {selectedPatient.currentMedications?.join(', ') || 'None'}</p>
                            </div>
                          </div>
                        </div>
                      ) : (
                        <div className="rounded-3xl border border-slate-200 bg-slate-50 p-8 text-slate-600">
                          Enter a patient name or ID and select the saved patient record from the list below to load their saved intake.
                        </div>
                      )}

                      {filteredPatients.length > 0 ? (
                        <div className="overflow-x-auto rounded-3xl border border-slate-200 bg-white">
                          <table className="min-w-full text-left">
                            <thead className="bg-slate-900 text-white">
                              <tr>
                                <th className="px-4 py-3 text-sm font-semibold">Patient ID</th>
                                <th className="px-4 py-3 text-sm font-semibold">Name</th>
                                <th className="px-4 py-3 text-sm font-semibold">Clinician</th>
                                <th className="px-4 py-3 text-sm font-semibold">History Codes</th>
                                <th className="px-4 py-3 text-sm font-semibold">Action</th>
                              </tr>
                            </thead>
                            <tbody>
                              {filteredPatients.map((patient) => (
                                <tr key={patient.id} className="border-b last:border-b-0">
                                  <td className="px-4 py-3 text-sm font-mono text-slate-700">{patient.id}</td>
                                  <td className="px-4 py-3 text-sm text-slate-900">{patient.name}</td>
                                  <td className="px-4 py-3 text-sm text-slate-700">{patient.assignedClinician || '—'}</td>
                                  <td className="px-4 py-3 text-sm text-slate-700">{patient.history?.join(', ') || '—'}</td>
                                  <td className="px-4 py-3 text-sm">
                                    <button
                                      type="button"
                                      onClick={() => handleRiskPatientSelect(patient)}
                                      className="btn-medical-secondary text-sm"
                                    >
                                      Load EHR
                                    </button>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      ) : patients.length > 0 ? (
                        <div className="rounded-3xl border border-slate-200 bg-slate-50 p-8 text-center text-slate-600">
                          No matching patients were found. Adjust your search or register a new patient.
                        </div>
                      ) : (
                        <div className="rounded-3xl border border-slate-200 bg-slate-50 p-8 text-center text-slate-600">
                          No saved patients available. Register a patient first before predicting.
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {currentPage === 'results' && prediction && (
                <div className="space-y-6">
                  <PredictionResults
                    prediction={prediction}
                    patient={patientData ?? undefined}
                    isLoading={isLoading}
                    onGenerateReport={handleGenerateReport}
                    onViewSHAP={handleViewSHAP}
                  />
                </div>
              )}

              {currentPage === 'history' && (
                <PredictionHistory
                  records={predictionHistory}
                  onExport={handleExportPredictions}
                  onDelete={handleDeleteRecord}
                />
              )}

              {currentPage === 'patients' && (
                <PatientListPage
                  patients={patients}
                  isLoading={patientsLoading}
                  onRefresh={loadPatients}
                />
              )}

              {currentPage === 'performance' && (
                <PerformancePage prediction={prediction} modelMetrics={modelMetrics} />
              )}

              {currentPage === 'shap' && (
                <div className="bg-white rounded-3xl shadow-lg p-8 border border-slate-200">
                  <h3 className="text-2xl font-semibold text-slate-900 mb-3">Clinical Explainability</h3>
                  <p className="text-slate-600 mb-6">Review SHAP factor contributions in a hospital-ready explainability panel.</p>
                  {prediction ? (
                    <SHAPVisualization prediction={prediction} patient={patientData ?? undefined} />
                  ) : (
                    <div className="rounded-2xl border border-slate-200 bg-slate-50 p-6 text-slate-600">
                      Generate a prediction to review detailed SHAP explanations.
                    </div>
                  )}
                </div>
              )}

              {currentPage === 'reports' && (
                <div className="bg-white rounded-3xl shadow-lg p-8 border border-slate-200">
                  <h3 className="text-2xl font-semibold text-slate-900 mb-3">Generate Clinical Report</h3>
                  <p className="text-slate-600 mb-6">Create a clinician-ready PDF report with patient demographics, selected risk factors, risk scores, and SHAP explanation summary.</p>
                  <button
                    onClick={handleGenerateReport}
                    className="btn-medical-primary"
                  >
                    Generate Clinical Report (PDF)
                  </button>
                </div>
              )}

              {currentPage === 'resources' && <ResourcesSection />}
            </main>
          </div>

          <aside className="hidden xl:block w-96 p-6 bg-slate-50 border-l border-slate-200">
            <ClinicalExplainabilityPanel prediction={prediction} />
          </aside>
        </div>
      </div>
    </>
  );
}

export default App;
