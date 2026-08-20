import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
} from 'recharts';
import type { ModelMetrics } from '../utils/types';

interface ModelComparisonProps {
  metrics: ModelMetrics[];
}

const ModelComparison: React.FC<ModelComparisonProps> = ({ metrics }) => {
  // Prepare data for different chart types
  const metricsComparison = metrics.map((m) => ({
    model: m.model,
    accuracy: m.accuracy * 100,
    auc: m.auc * 100,
    precision: m.precision * 100,
    recall: m.recall * 100,
    f1: m.f1Score * 100,
  }));

  const metricKeyMap: Record<string, keyof typeof metricsComparison[0]> = {
    Accuracy: 'accuracy',
    'AUC-OC': 'auc',
    Precision: 'precision',
    Recall: 'recall',
    'F1 Score': 'f1',
  };

  // Data for radar chart
  const radarData = metrics.map((m) => ({
    metric: m.model,
    accuracy: m.accuracy * 100,
    auc: m.auc * 100,
    precision: m.precision * 100,
    recall: m.recall * 100,
  }));

  return (
    <div className="bg-white rounded-lg shadow-lg p-8">
      <h2 className="section-title">Model Performance Comparison</h2>
      <p className="text-gray-600 mb-8">
        Comparing BEHRT with traditional ML algorithms across key
        evaluation metrics
      </p>

      {/* Metrics Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
        {[
          { label: 'Accuracy', color: 'bg-blue-100 text-blue-900' },
          { label: 'AUC-OC', color: 'bg-green-100 text-green-900' },
          { label: 'Precision', color: 'bg-orange-100 text-orange-900' },
          { label: 'Recall', color: 'bg-purple-100 text-purple-900' },
          { label: 'F1 Score', color: 'bg-pink-100 text-pink-900' },
        ].map((metric) => {
          const behrtMetric = metrics.find((m) => m.model === 'BEHRT');
          const metricKey = metricKeyMap[metric.label] ?? 'accuracy';
          const value =
            (behrtMetric as any)?.[metricKey]?.toFixed(3) || 'N/A';

          return (
            <div
              key={metric.label}
              className={`${metric.color} rounded-lg p-4 text-center`}
            >
              <p className="text-xs font-semibold uppercase opacity-75 mb-2">
                {metric.label}
              </p>
              <p className="text-2xl font-bold">{value}</p>
            </div>
          );
        })}
      </div>

      {/* Bar Chart Comparison */}
      <div className="bg-medical-neutral rounded-lg p-6 mb-8">
        <h3 className="subsection-title">Performance Metrics Comparison</h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart
            data={metricsComparison}
            margin={{ top: 20, right: 30, left: 20, bottom: 20 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis dataKey="model" />
            <YAxis domain={[0, 100]} />
            <Tooltip
              formatter={(value: any) => [(value as number).toFixed(2) + '%', '']}
              contentStyle={{
                backgroundColor: '#fff',
                border: '1px solid #e5e7eb',
                borderRadius: '8px',
              }}
            />
            <Legend />
            <Bar dataKey="accuracy" fill="#3b82f6" />
            <Bar dataKey="auc" fill="#10b981" />
            <Bar dataKey="precision" fill="#f97316" />
            <Bar dataKey="recall" fill="#8b5cf6" />
            <Bar dataKey="f1" fill="#ec4899" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Radar Chart */}
      <div className="bg-medical-neutral rounded-lg p-6 mb-8">
        <h3 className="subsection-title">Multi-Metric Performance Profile</h3>
        <ResponsiveContainer width="100%" height={400}>
          <RadarChart data={radarData}>
            <PolarGrid stroke="#e5e7eb" />
            <PolarAngleAxis dataKey="metric" />
            <PolarRadiusAxis angle={90} domain={[0, 100]} />
            <Radar
              name="BEHRT"
              dataKey="accuracy"
              stroke="#3b82f6"
              fill="#3b82f6"
              fillOpacity={0.1}
            />
            <Radar
              name="Logistic Regression"
              dataKey="auc"
              stroke="#10b981"
              fill="#10b981"
              fillOpacity={0.1}
            />
            <Legend />
            <Tooltip
              contentStyle={{
                backgroundColor: '#fff',
                border: '1px solid #e5e7eb',
                borderRadius: '8px',
              }}
            />
          </RadarChart>
        </ResponsiveContainer>
      </div>

      {/* Detailed Metrics Table */}
      <div className="overflow-x-auto">
        <table className="w-full border-collapse">
          <thead>
            <tr className="bg-medical-navy text-white">
              <th className="px-4 py-3 text-left">Model</th>
              <th className="px-4 py-3 text-center">Accuracy</th>
              <th className="px-4 py-3 text-center">AUC-OC</th>
              <th className="px-4 py-3 text-center">Precision</th>
              <th className="px-4 py-3 text-center">Recall</th>
              <th className="px-4 py-3 text-center">F1 Score</th>
            </tr>
          </thead>
          <tbody>
            {metrics.map((metric, idx) => (
              <tr
                key={idx}
                className={`border-b ${
                  idx % 2 === 0 ? 'bg-gray-50' : 'bg-white'
                } hover:bg-medical-light transition-colors`}
              >
                <td className="px-4 py-3 font-semibold text-medical-navy">
                  {metric.model === 'BEHRT' && (
                    <span className="inline-block mr-2 px-2 py-1 bg-medical-clinical text-white rounded text-xs">
                      ⭐ Best
                    </span>
                  )}
                  {metric.model}
                </td>
                <td className="px-4 py-3 text-center text-sm font-medium">
                  {(metric.accuracy * 100).toFixed(2)}%
                </td>
                <td className="px-4 py-3 text-center text-sm font-medium">
                  {metric.auc.toFixed(4)}
                </td>
                <td className="px-4 py-3 text-center text-sm font-medium">
                  {(metric.precision * 100).toFixed(2)}%
                </td>
                <td className="px-4 py-3 text-center text-sm font-medium">
                  {(metric.recall * 100).toFixed(2)}%
                </td>
                <td className="px-4 py-3 text-center text-sm font-medium">
                  {(metric.f1Score * 100).toFixed(2)}%
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Key Findings */}
      <div className="mt-6 bg-green-50 border border-green-200 rounded-lg p-4">
        <p className="text-sm text-green-900">
          <strong>Key Finding:</strong> BEHRT outperforms traditional ML
          approaches with 90.04% accuracy and 79.17% AUC-OC, demonstrating the
          effectiveness of transformer-based architectures for EHR sequence
          analysis. The model maintains high recall (92.1%) crucial for
          identifying at-risk patients.
        </p>
      </div>
    </div>
  );
};

export default ModelComparison;
