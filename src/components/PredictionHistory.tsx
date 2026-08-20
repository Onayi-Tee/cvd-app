import { useState } from 'react';
import type { PredictionRecord } from '../utils/types';

interface PredictionHistoryProps {
  records: PredictionRecord[];
  onExport?: (format: 'csv' | 'json' | 'pdf') => void;
  onDelete?: (recordId: string) => void;
}

const PredictionHistory: React.FC<PredictionHistoryProps> = ({
  records,
  onExport,
  onDelete,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [filterRiskLevel, setFilterRiskLevel] = useState<string>('All');
  const [sortBy, setSortBy] = useState<'date' | 'name' | 'risk'>('date');

  // Filter records
  const filteredRecords = records.filter((r) => {
    const matchesRisk = filterRiskLevel === 'All' || r.prediction.riskLevel === filterRiskLevel;
    const matchesSearch =
      searchQuery.trim() === '' ||
      r.patientName.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.patientId.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesRisk && matchesSearch;
  });

  // Sort records
  const sortedRecords = [...filteredRecords].sort((a, b) => {
    switch (sortBy) {
      case 'date':
        return (
          new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()
        );
      case 'name':
        return a.patientName.localeCompare(b.patientName);
      case 'risk':
        return b.prediction.riskScore - a.prediction.riskScore;
      default:
        return 0;
    }
  });

  const getRiskBadgeClass = (riskLevel: string) => {
    switch (riskLevel) {
      case 'Critical':
        return 'badge-risk-high bg-red-100 text-red-800';
      case 'High':
        return 'badge-risk-medium bg-orange-100 text-orange-800';
      case 'Medium':
        return 'bg-yellow-100 text-yellow-800 inline-block px-3 py-1 rounded-full text-sm font-semibold';
      case 'Low':
        return 'badge-risk-low bg-green-100 text-green-800';
      default:
        return 'bg-gray-100 text-gray-800 inline-block px-3 py-1 rounded-full text-sm font-semibold';
    }
  };

  return (
    <div className="bg-white rounded-lg shadow-lg p-8">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-6 gap-4">
        <h2 className="section-title m-0">Prediction History</h2>
        <div className="flex gap-2">
          <button
            onClick={() => onExport?.('csv')}
            className="btn-medical-primary text-sm"
          >
            📥 Export CSV
          </button>
          <button
            onClick={() => onExport?.('json')}
            className="btn-medical-primary text-sm"
          >
            📥 Export JSON
          </button>
          <button
            onClick={() => onExport?.('pdf')}
            className="btn-medical-primary text-sm"
          >
            📥 Export PDF
          </button>
        </div>
      </div>

      <p className="text-gray-600 mb-6">
        Secure record of all CVD risk predictions with filtering and export
        options
      </p>

      {/* Filters */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-6 bg-medical-neutral p-4 rounded-lg">
        <div>
          <label className="form-label">Search Patient by Name / ID</label>
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="form-input"
            placeholder="e.g. John Doe or P001"
          />
        </div>
        <div>
          <label className="form-label">Filter by Risk Level</label>
          <select
            value={filterRiskLevel}
            onChange={(e) => setFilterRiskLevel(e.target.value)}
            className="form-input"
          >
            <option value="All">All Risk Levels</option>
            <option value="Low">Low</option>
            <option value="Medium">Medium</option>
            <option value="High">High</option>
            <option value="Critical">Critical</option>
          </select>
        </div>
        <div>
          <label className="form-label">Sort By</label>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as any)}
            className="form-input"
          >
            <option value="date">Date (Newest First)</option>
            <option value="name">Patient Name</option>
            <option value="risk">Risk Score (Highest First)</option>
          </select>
        </div>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
        <div className="bg-blue-50 rounded-lg p-4 text-center border-l-4 border-blue-400">
          <p className="text-xs text-gray-600 uppercase font-semibold mb-1">
            Total Predictions
          </p>
          <p className="text-2xl font-bold text-blue-900">{records.length}</p>
        </div>
        <div className="bg-red-50 rounded-lg p-4 text-center border-l-4 border-red-400">
          <p className="text-xs text-gray-600 uppercase font-semibold mb-1">
            High Risk
          </p>
          <p className="text-2xl font-bold text-red-900">
            {records.filter((r) => r.prediction.riskLevel === 'High').length}
          </p>
        </div>
        <div className="bg-orange-50 rounded-lg p-4 text-center border-l-4 border-orange-400">
          <p className="text-xs text-gray-600 uppercase font-semibold mb-1">
            Medium Risk
          </p>
          <p className="text-2xl font-bold text-orange-900">
            {records.filter((r) => r.prediction.riskLevel === 'Medium').length}
          </p>
        </div>
        <div className="bg-green-50 rounded-lg p-4 text-center border-l-4 border-green-400">
          <p className="text-xs text-gray-600 uppercase font-semibold mb-1">
            Low Risk
          </p>
          <p className="text-2xl font-bold text-green-900">
            {records.filter((r) => r.prediction.riskLevel === 'Low').length}
          </p>
        </div>
        <div className="bg-purple-50 rounded-lg p-4 text-center border-l-4 border-purple-400">
          <p className="text-xs text-gray-600 uppercase font-semibold mb-1">
            Avg Score
          </p>
          <p className="text-2xl font-bold text-purple-900">
            {(
              records.reduce((sum, r) => sum + r.prediction.riskScore, 0) /
              (records.length || 1)
            ).toFixed(2)}
          </p>
        </div>
      </div>

      {/* Records Table */}
      <div className="overflow-x-auto">
        {sortedRecords.length === 0 ? (
          <div className="text-center py-8">
            <p className="text-gray-500">No predictions found.</p>
          </div>
        ) : (
          <table className="w-full border-collapse">
            <thead>
              <tr className="bg-medical-navy text-white">
                <th className="px-4 py-3 text-left">Patient ID</th>
                <th className="px-4 py-3 text-left">Patient Name</th>
                <th className="px-4 py-3 text-center">Conditions</th>
                <th className="px-4 py-3 text-center">Risk Score</th>
                <th className="px-4 py-3 text-center">Risk Level</th>
                <th className="px-4 py-3 text-center">Model</th>
                <th className="px-4 py-3 text-left">Timestamp</th>
                <th className="px-4 py-3 text-center">Actions</th>
              </tr>
            </thead>
            <tbody>
              {sortedRecords.map((record, idx) => (
                <tr
                  key={idx}
                  className={`border-b ${
                    idx % 2 === 0 ? 'bg-gray-50' : 'bg-white'
                  } hover:bg-medical-light transition-colors`}
                >
                  <td className="px-4 py-3 text-sm font-mono text-gray-600">
                    {record.patientId}
                  </td>
                  <td className="px-4 py-3 text-sm font-medium text-medical-navy">
                    {record.patientName}
                  </td>
                  <td className="px-4 py-3 text-sm text-center">
                    {record.prediction.cvdPredictions?.map((c) => {
                      const prob = c.probability || 0;
                      const pct = `${(prob * 100).toFixed(1)}%`;
                      const cls = prob >= 0.2
                        ? 'inline-block px-3 py-1 rounded-full text-sm font-semibold bg-red-100 text-red-800 mr-2'
                        : 'inline-block px-3 py-1 rounded-full text-sm font-semibold bg-green-100 text-green-800 mr-2';
                      return (
                        <span key={c.condition} className={cls} title={`${c.condition} ${pct}`}>
                          {c.condition.split(' ').slice(0,2).map(w=>w[0]).join('')}: {pct}
                        </span>
                      );
                    })}
                  </td>
                  <td className="px-4 py-3 text-sm text-center font-bold text-medical-emerald">
                    {(record.prediction.riskScore * 100).toFixed(1)}%
                  </td>
                  <td className="px-4 py-3 text-sm text-center">
                    <span className={getRiskBadgeClass(record.prediction.riskLevel)}>
                      {record.prediction.riskLevel}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-sm text-center text-gray-600">
                    {record.prediction.model}
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-600">
                    {new Date(record.timestamp).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-sm text-center">
                    <button
                      onClick={() => onDelete?.(record.id)}
                      className="text-red-600 hover:text-red-900 font-medium"
                      title="Delete record"
                    >
                      🗑️
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Data Security Notice */}
      <div className="mt-6 bg-green-50 border border-green-200 rounded-lg p-4">
        <p className="text-sm text-green-900">
          <strong>Data Security:</strong> All prediction records are securely
          stored and encrypted. Only authorized healthcare professionals have
          access. Regular backups ensure data integrity and compliance with
          HIPAA regulations.
        </p>
      </div>
    </div>
  );
};

export default PredictionHistory;
