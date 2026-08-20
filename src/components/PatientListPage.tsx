import { useMemo, useState } from 'react';
import type { Patient } from '../utils/types';

interface PatientListPageProps {
  patients: Patient[];
  isLoading: boolean;
  onRefresh?: () => void;
}

const PatientListPage: React.FC<PatientListPageProps> = ({
  patients,
  isLoading,
  onRefresh,
}) => {
  const [searchQuery, setSearchQuery] = useState('');

  const filteredPatients = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    if (!query) return patients;

    return patients.filter((patient) => {
      return (
        patient.name.toLowerCase().includes(query) ||
        patient.id.toLowerCase().includes(query) ||
        (patient.assignedClinician?.toLowerCase().includes(query) ?? false) ||
        patient.history?.some((code) => code.toLowerCase().includes(query))
      );
    });
  }, [patients, searchQuery]);

  const activeCount = filteredPatients.length;
  const totalPatients = patients.length;

  return (
    <div className="bg-white rounded-3xl shadow-lg p-8 border border-slate-200">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-6">
        <div>
          <h2 className="section-title m-0">Patient Directory</h2>
          <p className="text-sm text-slate-600 mt-1">
            View all patients stored locally in mock mode. Search by name, ID, clinician, or history codes.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onRefresh}
            className="btn-medical-primary text-sm"
          >
            🔄 Refresh
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <div className="bg-blue-50 rounded-xl p-4 border-l-4 border-blue-400">
          <p className="text-xs text-slate-500 uppercase font-semibold mb-2">Total Patients</p>
          <p className="text-3xl font-bold text-blue-900">{totalPatients}</p>
        </div>
        <div className="bg-slate-50 rounded-xl p-4 border-l-4 border-slate-400">
          <p className="text-xs text-slate-500 uppercase font-semibold mb-2">Showing</p>
          <p className="text-3xl font-bold text-slate-900">{activeCount}</p>
        </div>
        <div className="bg-green-50 rounded-xl p-4 border-l-4 border-green-400">
          <p className="text-xs text-slate-500 uppercase font-semibold mb-2">Recent patient</p>
          <p className="text-lg font-semibold text-green-900">
            {patients[0]?.name ?? 'No patients'}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-6">
        <div>
          <label className="form-label">Search patients</label>
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="form-input"
            placeholder="Name, ID, clinician, or code"
          />
        </div>
      </div>

      {isLoading ? (
        <div className="rounded-3xl border border-slate-200 bg-slate-50 p-8 text-center text-slate-600">
          Loading local patient records...
        </div>
      ) : filteredPatients.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-slate-50 p-8 text-center text-slate-600">
          No patients found. Create a patient or refresh the list.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-3xl border border-slate-200">
          <table className="min-w-full text-left">
            <thead className="bg-slate-900 text-white">
              <tr>
                <th className="px-4 py-3 text-sm font-semibold">Patient ID</th>
                <th className="px-4 py-3 text-sm font-semibold">Name</th>
                <th className="px-4 py-3 text-sm font-semibold">Age</th>
                <th className="px-4 py-3 text-sm font-semibold">Clinician</th>
                <th className="px-4 py-3 text-sm font-semibold">History Codes</th>
                <th className="px-4 py-3 text-sm font-semibold">Created</th>
              </tr>
            </thead>
            <tbody>
              {filteredPatients.map((patient, index) => (
                <tr
                  key={patient.id}
                  className={index % 2 === 0 ? 'bg-white' : 'bg-slate-50'}
                >
                  <td className="px-4 py-3 text-sm text-slate-700 font-mono">{patient.id}</td>
                  <td className="px-4 py-3 text-sm text-slate-900 font-medium">{patient.name}</td>
                  <td className="px-4 py-3 text-sm text-slate-700">{patient.age}</td>
                  <td className="px-4 py-3 text-sm text-slate-700">{patient.assignedClinician ?? '—'}</td>
                  <td className="px-4 py-3 text-sm text-slate-700">
                    {patient.history?.join(', ') ?? '—'}
                  </td>
                  <td className="px-4 py-3 text-sm text-slate-700">
                    {patient.createdAt ? new Date(patient.createdAt).toLocaleString() : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default PatientListPage;
