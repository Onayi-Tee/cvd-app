import { useMemo, useState } from 'react';
import type { Patient } from '../utils/types';

const RISK_FACTOR_OPTIONS = {
  cardiovascular: [
    'Hypertension',
    'Hyperlipidemia',
    'Smoking',
    'Obesity',
    'Family history of CVD',
  ],
  cardiacHistory: [
    'Previous MI',
    'Atrial fibrillation',
    'Congestive heart failure',
    'Coronary artery disease',
  ],
};

const MEDICAL_CONDITIONS = [
  'Diabetes',
  'Chronic kidney disease',
  'COPD',
  'Peripheral artery disease',
  'Sleep apnea',
];

const COMMON_MEDICATIONS = [
  'Aspirin',
  'Statin',
  'Beta blocker',
  'ACE inhibitor',
  'Diuretic',
];

interface PatientInputFormProps {
  mode?: 'registration' | 'risk';
  onSubmit: (
    patient: Patient,
  ) => void;
  isLoading?: boolean;
}

const PatientInputForm: React.FC<PatientInputFormProps> = ({
  mode = 'risk',
  onSubmit,
  isLoading = false,
}) => {

  const [formData, setFormData] = useState<Partial<Patient>>({
    id: `PAT-${Date.now().toString().slice(-6)}`,
    name: '',
    age: 55,
    gender: 'Male',
    visitDate: new Date().toISOString().slice(0, 10),
    assignedClinician: '',
    riskFactors: {
      cardiovascular: [],
      cardiacHistory: [],
    },
    history: [],
    medicalConditions: [],
    currentMedications: [],
    labResults: {
      totalCholesterol: 200,
      bloodPressure: '120/80',
      fastingGlucose: 100,
      triglycerides: 150,
      ldlCholesterol: 120,
      hdlCholesterol: 45,
      hemoglobinA1c: 5.8,
    },
    createdAt: new Date(),
  });

  const [errors, setErrors] = useState<{
    name?: string;
    assignedClinician?: string;
    history?: string;
  }>({});
  const [historyInput, setHistoryInput] = useState<string>('');

  const patientId = useMemo(
    () => formData.id || `PAT-${Date.now().toString().slice(-6)}`,
    [formData.id],
  );

  const handleInputChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>,
  ) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: name === 'age' ? parseInt(value) : value,
    }));
    if (name === 'name' || name === 'assignedClinician') {
      setErrors((prev) => ({ ...prev, [name]: undefined }));
    }
  };



  const handleLabInputChange = (
    e: React.ChangeEvent<HTMLInputElement>,
  ) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      labResults: {
        ...(prev.labResults || {}),
        [name]: name === 'bloodPressure' ? value : Number(value),
      },
    }));
  };

  const toggleRiskFactor = (
    category: 'cardiovascular' | 'cardiacHistory',
    factor: string,
  ) => {
    setFormData((prev) => {
      const current = prev.riskFactors?.[category] || [];
      const updated = current.includes(factor)
        ? current.filter((item) => item !== factor)
        : [...current, factor];

      return {
        ...prev,
        riskFactors: {
          ...(prev.riskFactors || {
            cardiovascular: [],
            cardiacHistory: [],
          }),
          [category]: updated,
        },
      };
    });
  };

  const handleHistoryChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const rawValue = e.target.value;
    const codes = rawValue
      .split(/[\s,]+/)
      .map((code) => code.trim())
      .filter(Boolean);
    setHistoryInput(rawValue);
    setFormData((prev) => ({
      ...prev,
      history: codes,
    }));
    setErrors((prev) => ({ ...prev, history: undefined }));
  };

  const handleConditionToggle = (condition: string) => {
    setFormData((prev) => ({
      ...prev,
      medicalConditions: prev.medicalConditions?.includes(condition)
        ? prev.medicalConditions.filter((c) => c !== condition)
        : [...(prev.medicalConditions || []), condition],
    }));
  };

  const handleMedicationToggle = (medication: string) => {
    setFormData((prev) => ({
      ...prev,
      currentMedications: prev.currentMedications?.includes(medication)
        ? prev.currentMedications.filter((m) => m !== medication)
        : [...(prev.currentMedications || []), medication],
    }));
  };

  const isRegistration = mode === 'registration';
  const canSubmit = Boolean(
    formData.name?.trim() &&
    formData.assignedClinician?.trim() &&
    (isRegistration ? true : (formData.history?.length ?? 0) > 0),
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    const name = formData.name?.trim();
    const assignedClinician = formData.assignedClinician?.trim();
    const history = formData.history || [];

    const newErrors: typeof errors = {};
    if (!name) {
      newErrors.name = 'Patient Name is required.';
    }
    if (!assignedClinician) {
      newErrors.assignedClinician = 'Assigned Clinician is required.';
    }
    if (!isRegistration && history.length === 0) {
      newErrors.history = 'At least one history code is required.';
    }

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      return;
    }

    const patient: Patient = {
      id: patientId,
      patientId,
      name: name || 'Unknown Patient',
      age: formData.age || 0,
      gender: (formData.gender as 'Male' | 'Female' | 'Other') || 'Other',
      visitDate: formData.visitDate,
      assignedClinician: assignedClinician || 'Unknown Clinician',
      riskFactors: {
        cardiovascular: formData.riskFactors?.cardiovascular || [],
        cardiacHistory: formData.riskFactors?.cardiacHistory || [],
      },
      history,
      medicalConditions: formData.medicalConditions || [],
      currentMedications: formData.currentMedications || [],
      labResults: {
        totalCholesterol: formData.labResults?.totalCholesterol || 0,
        bloodPressure: formData.labResults?.bloodPressure || '0/0',
        fastingGlucose: formData.labResults?.fastingGlucose || 0,
        triglycerides: formData.labResults?.triglycerides || 0,
        ldlCholesterol: formData.labResults?.ldlCholesterol || 0,
        hdlCholesterol: formData.labResults?.hdlCholesterol || 0,
        hemoglobinA1c: formData.labResults?.hemoglobinA1c || 0,
      },
      createdAt: new Date(),
    };

    setErrors({});
    onSubmit(patient);
  };

  return (
    <form onSubmit={handleSubmit} className="bg-white rounded-lg shadow-lg p-8">
      <h2 className="section-title">
        {isRegistration ? 'Patient Registration' : 'Patient Electronic Health Record'}
      </h2>
      <p className="text-gray-600 mb-6">
        {isRegistration
          ? 'Enter minimal patient details to create a patient record.'
          : 'Enter patient data to predict cardiovascular disease risk.'}
      </p>

      {/* Basic Information */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        <div>
          <label className="form-label">Patient Name</label>
          <input
            type="text"
            name="name"
            value={formData.name}
            onChange={handleInputChange}
            className="form-input"
            placeholder="Enter patient name"
            required
          />
          {errors.name && (
            <p className="text-sm text-red-600 mt-1">{errors.name}</p>
          )}
        </div>
        <div>
          <label className="form-label">Assigned Clinician</label>
          <input
            type="text"
            name="assignedClinician"
            value={formData.assignedClinician}
            onChange={handleInputChange}
            className="form-input"
            placeholder="Clinician or nurse name"
            required
            aria-invalid={Boolean(errors.assignedClinician)}
          />
          {errors.assignedClinician && (
            <p className="text-sm text-red-600 mt-1">{errors.assignedClinician}</p>
          )}
        </div>
        <div>
          <label className="form-label">Age</label>
          <input
            type="number"
            name="age"
            value={formData.age}
            onChange={handleInputChange}
            className="form-input"
            min="0"
            max="150"
            required
          />
        </div>
        <div>
          <label className="form-label">Visit Date</label>
          <input
            type="date"
            name="visitDate"
            value={formData.visitDate}
            onChange={handleInputChange}
            className="form-input"
          />
        </div>
        <div>
          <label className="form-label">Gender</label>
          <select
            name="gender"
            value={formData.gender}
            onChange={handleInputChange}
            className="form-input"
          >
            <option value="Male">Male</option>
            <option value="Female">Female</option>
            <option value="Other">Other</option>
          </select>
        </div>

      </div>

      <div className="mb-6">
        <label className="subsection-title">History Codes</label>
        <textarea
          name="history"
          value={historyInput}
          onChange={handleHistoryChange}
          className="form-textarea w-full"
          placeholder="Enter codes separated by comma or space, for example: I50.1, I25.9, E11.9"
          required
          aria-invalid={Boolean(errors.history)}
        />
        {errors.history && (
          <p className="text-sm text-red-600 mt-1">{errors.history}</p>
        )}
      </div>

      {/* Medical Conditions */}
      <div className="mb-6">
        <label className="subsection-title">Medical Conditions</label>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
          {MEDICAL_CONDITIONS.map((condition) => (
            <label
              key={condition}
              className="flex items-center p-3 bg-medical-light rounded-lg cursor-pointer hover:bg-medical-mint transition-colors"
            >
              <input
                type="checkbox"
                checked={formData.medicalConditions?.includes(condition)}
                onChange={() => handleConditionToggle(condition)}
                className="w-4 h-4 text-medical-clinical rounded"
              />
              <span className="ml-3 text-sm">{condition}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Current Medications */}
      <div className="mb-6">
        <label className="subsection-title">Current Medications</label>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
          {COMMON_MEDICATIONS.map((medication) => (
            <label
              key={medication}
              className="flex items-center p-3 bg-medical-light rounded-lg cursor-pointer hover:bg-medical-mint transition-colors"
            >
              <input
                type="checkbox"
                checked={formData.currentMedications?.includes(medication)}
                onChange={() => handleMedicationToggle(medication)}
                className="w-4 h-4 text-medical-clinical rounded"
              />
              <span className="ml-3 text-sm">{medication}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Laboratory Results */}
      <div className="mb-6">
        <label className="subsection-title">Laboratory Results</label>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
          <div>
            <label className="form-label">Total Cholesterol (mg/dL)</label>
            <input
              type="number"
              name="totalCholesterol"
              value={formData.labResults?.totalCholesterol ?? ''}
              onChange={handleLabInputChange}
              className="form-input"
              min={0}
            />
          </div>
          <div>
            <label className="form-label">Blood Pressure</label>
            <input
              type="text"
              name="bloodPressure"
              value={formData.labResults?.bloodPressure ?? ''}
              onChange={handleLabInputChange}
              className="form-input"
              placeholder="120/80"
            />
          </div>
          <div>
            <label className="form-label">Fasting Glucose (mg/dL)</label>
            <input
              type="number"
              name="fastingGlucose"
              value={formData.labResults?.fastingGlucose ?? ''}
              onChange={handleLabInputChange}
              className="form-input"
              min={0}
            />
          </div>
          <div>
            <label className="form-label">Triglycerides (mg/dL)</label>
            <input
              type="number"
              name="triglycerides"
              value={formData.labResults?.triglycerides ?? ''}
              onChange={handleLabInputChange}
              className="form-input"
              min={0}
            />
          </div>
          <div>
            <label className="form-label">LDL Cholesterol (mg/dL)</label>
            <input
              type="number"
              name="ldlCholesterol"
              value={formData.labResults?.ldlCholesterol ?? ''}
              onChange={handleLabInputChange}
              className="form-input"
              min={0}
            />
          </div>
          <div>
            <label className="form-label">HDL Cholesterol (mg/dL)</label>
            <input
              type="number"
              name="hdlCholesterol"
              value={formData.labResults?.hdlCholesterol ?? ''}
              onChange={handleLabInputChange}
              className="form-input"
              min={0}
            />
          </div>
          <div>
            <label className="form-label">Hemoglobin A1c (%)</label>
            <input
              type="number"
              name="hemoglobinA1c"
              value={formData.labResults?.hemoglobinA1c ?? ''}
              onChange={handleLabInputChange}
              className="form-input"
              min={0}
              step="0.1"
            />
          </div>
        </div>
      </div>

      {/* Risk Factor Review */}
      <div className="mb-6">
        <label className="subsection-title">Risk Factor Review</label>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {(Object.keys(RISK_FACTOR_OPTIONS) as Array<keyof typeof RISK_FACTOR_OPTIONS>).map(
            (category) => (
              <div key={category} className="p-4 border rounded-lg bg-slate-50">
                <h3 className="font-semibold text-gray-900 mb-3 capitalize">
                  {category === 'cardiovascular'
                    ? 'Cardiovascular risk factors'
                    : 'Cardiac history'}
                </h3>
                <div className="grid gap-3">
                  {RISK_FACTOR_OPTIONS[category].map((factor) => (
                    <label
                      key={factor}
                      className="flex items-center gap-3 p-3 bg-white rounded-lg border hover:bg-gray-100"
                    >
                      <input
                        type="checkbox"
                        checked={formData.riskFactors?.[category]?.includes(factor)}
                        onChange={() => toggleRiskFactor(category, factor)}
                        className="form-checkbox h-4 w-4 text-blue-600"
                      />
                      <span className="text-sm">{factor}</span>
                    </label>
                  ))}
                </div>
              </div>
            ),
          )}
        </div>
      </div>

      <button
        type="submit"
        disabled={!canSubmit || isLoading}
        className="btn-medical-primary w-full md:w-auto disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {isLoading ? 'Processing...' : isRegistration ? 'Save Patient' : 'Predict CVD Risk'}
      </button>
    </form>
  );
};

export default PatientInputForm; 