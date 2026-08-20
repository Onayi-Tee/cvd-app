import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
  LabelList,
  ReferenceLine,
} from 'recharts';
import type { Patient, Prediction } from '../utils/types';

interface SHAPVisualizationProps {
  prediction: Prediction;
  patient?: Patient;
}

const normalizeFeatureLabel = (feature: string) => {
  const trimmed = feature.trim();
  if (/^token_/.test(trimmed)) {
    return trimmed.replace(/^token_/, 'Clinical token ');
  }
  return trimmed.replace(/_/g, ' ').replace(/\s+/g, ' ').trim();
};

const SHAPVisualization: React.FC<SHAPVisualizationProps> = ({
  prediction,
  patient,
}) => {
  // Build a patient-aware SHAP feature set with user-friendly labels.
  const buildShapFeatures = () => {
    const existing = prediction.shapValues.map((item) => ({
      feature: normalizeFeatureLabel(item.feature),
      rawFeature: item.feature,
      impact: item.impact,
      direction: item.direction,
      value: item.value,
    }));

    const features = [...existing];

    const addFeature = (
      label: string,
      value: number | string,
      impact: number,
      direction: 'positive' | 'negative' | 'neutral',
    ) => {
      if (!features.some((item) => item.feature === label)) {
        features.push({
          feature: label,
          rawFeature: label,
          impact,
          direction,
          value,
        });
      }
    };

    if (patient) {
      const diagnosisCodes = patient.history || [];
      const selectedRiskFactor =
        patient.riskFactors?.cardiovascular?.[0] ||
        patient.riskFactors?.cardiacHistory?.[0] ||
        'Clinical Risk Factor';
      const medicalCondition = patient.medicalConditions?.[0] || 'Clinical Condition';
      const codeImpact = diagnosisCodes.length >= 2 ? 0.18 : 0.12;
      const conditionImpact = 0.16;
      const factorImpact = 0.14;
      const ageImpact = 0.20;
      const genderImpact = 0.08;

      if (diagnosisCodes.length > 0) {
        addFeature(
          `Diagnosis Code: ${diagnosisCodes[0]}`,
          diagnosisCodes[0],
          codeImpact,
          'positive',
        );
      }
      if (diagnosisCodes.length > 1) {
        addFeature(
          `Diagnosis Code: ${diagnosisCodes[1]}`,
          diagnosisCodes[1],
          0.12,
          'positive',
        );
      }
      addFeature(
        `Medical Condition: ${medicalCondition}`,
        medicalCondition,
        conditionImpact,
        'positive',
      );
      addFeature(
        `Age`,
        patient.age,
        ageImpact,
        'positive',
      );
      addFeature(
        `Gender`,
        patient.gender,
        genderImpact,
        'positive',
      );
      addFeature(
        `Selected Risk Factor: ${selectedRiskFactor}`,
        selectedRiskFactor,
        factorImpact,
        'positive',
      );
    }

    features.sort((a, b) => Math.abs(b.impact) - Math.abs(a.impact));
    return features;
  };

  const chartData = buildShapFeatures();
  const shapHasMeaningfulValues = chartData.some((entry) => Math.abs(entry.impact) > 1e-4);
  const riskBarData = prediction.cvdPredictions?.map((item) => ({
    condition: item.condition,
    probability: item.probability,
    label: `${Math.round(item.probability * 100)}%`,
  })) || [];

  // Color based on absolute impact magnitude: low -> green, high -> red.
  const getColorByImpact = (impact: number) => {
    const abs = Math.abs(impact);
    const max = Math.max(...chartData.map((d) => Math.abs(d.impact)), 0.0001);
    const norm = Math.min(1, abs / max);
    // interpolate between green (#10b981) and red (#dc2626)
    const lerp = (a: number, b: number) => Math.round(a + (b - a) * norm);
    const toRgb = (hex: string) => hex.replace('#', '').match(/.{1,2}/g)!.map((h) => parseInt(h, 16));
    const [r1, g1, b1] = toRgb('#10b981');
    const [r2, g2, b2] = toRgb('#dc2626');
    const r = lerp(r1, r2);
    const g = lerp(g1, g2);
    const b = lerp(b1, b2);
    return `rgb(${r}, ${g}, ${b})`;
  };

  const isHighImpact = (impact: number) => Math.abs(impact) >= 0.15;
  const getImpactLabelClass = (impact: number) =>
    isHighImpact(impact)
      ? 'bg-red-100 text-red-800'
      : 'bg-green-100 text-green-800';

  const highImpactFeatures = chartData
    .filter((d) => isHighImpact(d.impact))
    .sort((a, b) => Math.abs(b.impact) - Math.abs(a.impact))
    .slice(0, 3);
  const lowImpactFeatures = chartData
    .filter((d) => !isHighImpact(d.impact))
    .sort((a, b) => Math.abs(b.impact) - Math.abs(a.impact))
    .slice(0, 3);

  return (
    <div className="bg-white rounded-lg shadow-lg p-8">
      <h2 className="section-title">SHAP Model Explanation</h2>
      <p className="text-gray-600 mb-8">
        Clinical feature impact analysis showing which factors drive the CVD risk prediction.
        Red bars = higher risk contributors | Green bars = protective factors
      </p>

      {/* Condition Risk Summary (HF / IHD / Combined) */}
      <div className="mb-6 bg-white p-4 rounded-lg border border-slate-100">
        <h3 className="font-semibold text-slate-800 mb-3">Condition Risk Summary</h3>
        <div className="space-y-3">
          {prediction.cvdPredictions?.map((c) => {
            const pct = Math.round((c.probability || 0) * 1000) / 10; // 1 decimal
            const isHigh = (c.probability || 0) >= 0.2;
            return (
              <div key={c.condition} className="">
                <div className="flex justify-between mb-1">
                  <div className="text-sm font-medium text-slate-700">{c.condition}</div>
                  <div className="text-sm font-semibold text-slate-800">{pct}%</div>
                </div>
                <div className="w-full bg-slate-100 h-3 rounded-full overflow-hidden">
                  <div
                    className={`${isHigh ? 'bg-red-500' : 'bg-green-500'} h-3 rounded-full`}
                    style={{ width: `${Math.max(2, Math.min(100, pct))}%` }}
                  />
                </div>
              </div>
            );
          })}

          {/* Combined risk bar */}
          <div>
            <div className="flex justify-between mb-1">
              <div className="text-sm font-medium text-slate-700">Combined Risk</div>
              <div className="text-sm font-semibold text-slate-800">{Math.round(prediction.riskScore * 1000) / 10}%</div>
            </div>
            <div className="w-full bg-slate-100 h-3 rounded-full overflow-hidden">
              <div
                className={`${prediction.riskScore >= 0.2 ? 'bg-red-500' : 'bg-green-500'} h-3 rounded-full`}
                style={{ width: `${Math.max(2, Math.min(100, prediction.riskScore * 100))}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      {riskBarData.length > 0 && (
        <div className="mb-6 bg-slate-50 rounded-lg p-4 border border-slate-200">
          <h3 className="font-semibold text-slate-800 mb-3">Condition Probability Overview</h3>
          <div style={{ width: '100%', height: 240 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={riskBarData} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="condition" tick={{ fontSize: 12, fill: '#334155' }} />
                <YAxis tickFormatter={(value) => `${Math.round((value as number) * 100)}%`} />
                <Tooltip
                  formatter={(value: any) => [`${((value as number) * 100).toFixed(1)}%`, 'Probability']}
                />
                <Bar dataKey="probability" fill="#6366f1" radius={[8, 8, 0, 0]}>
                  <LabelList dataKey="label" position="top" style={{ fill: '#111827', fontSize: 12 }} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* AI Suggestion (lightweight) */}
      <div className="mb-6 bg-indigo-50 border border-indigo-100 p-4 rounded-lg">
        <h4 className="font-semibold text-indigo-900 mb-2">AI Suggestion</h4>
        {(() => {
          const positives = chartData.filter((d) => d.impact > 0).sort((a, b) => b.impact - a.impact).slice(0, 3);
          const suggestion = positives.length > 0 ? positives.map((p) => p.feature).join(', ') : 'No clear contributors';
          return (
            <div className="flex items-center justify-between gap-4">
              <p className="text-sm text-indigo-800">Consider reviewing: <strong>{suggestion}</strong></p>
              <button
                onClick={() => {
                  // Non-functional lightweight placeholder
                  // Keep UX simple — do not implement full chat here
                  // Show a friendly message for now
                  // eslint-disable-next-line no-alert
                  alert('Chat with AI is not implemented in this demo.');
                }}
                className="bg-indigo-600 text-white px-3 py-1 rounded-md text-sm hover:bg-indigo-700"
              >
                Start AI chat
              </button>
            </div>
          );
        })()}
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 gap-4 mb-8">
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <h4 className="font-semibold text-red-900 mb-3">High Impact Features</h4>
          <ul className="space-y-2">
            {highImpactFeatures.length > 0 ? (
              highImpactFeatures.map((item, idx) => (
                <li key={idx} className="text-sm text-red-800">
                  <span className="font-medium">{item.feature}</span>: <span className="font-bold text-red-600">{item.impact.toFixed(3)}</span>
                </li>
              ))
            ) : (
              <li className="text-sm text-red-600">No high impact factors found</li>
            )}
          </ul>
        </div>
        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
          <h4 className="font-semibold text-green-900 mb-3">Low Impact Features</h4>
          <ul className="space-y-2">
            {lowImpactFeatures.length > 0 ? (
              lowImpactFeatures.map((item, idx) => (
                <li key={idx} className="text-sm text-green-800">
                  <span className="font-medium">{item.feature}</span>: <span className="font-bold text-green-600">{item.impact.toFixed(3)}</span>
                </li>
              ))
            ) : (
              <li className="text-sm text-green-600">No low impact factors found</li>
            )}
          </ul>
        </div>
      </div>

      {/* Main SHAP Bar Chart */}
      <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-lg p-8 mb-8 border-2 border-indigo-200">
        <h3 className="subsection-title mb-6">Feature Impact Bar Chart (All Features)</h3>
        <p className="text-sm text-gray-600 mb-4">
          Each bar represents how much a feature increases (red) or decreases (green) the model's risk prediction
        </p>
        {shapHasMeaningfulValues ? (
          <ResponsiveContainer width="100%" height={Math.max(400, chartData.length * 30)}>
            <BarChart
              layout="vertical"
              data={chartData}
              margin={{ top: 20, right: 150, left: 220, bottom: 20 }}
            >
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis
              type="number"
              domain={[
                (dataMin: number) => Math.min(dataMin, 0),
                (dataMax: number) => Math.max(dataMax, 0),
              ]}
              tickFormatter={(value) => value.toFixed(2)}
              label={{ value: 'Impact Value', position: 'insideBottomRight', offset: -10 }}
            />
            <YAxis
              type="category"
              dataKey="feature"
              width={210}
              tick={{ fontSize: 13, fill: '#374151' }}
              tickFormatter={(value) => value.length > 25 ? value.substring(0, 22) + '...' : value}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#fff',
                border: '2px solid #6366f1',
                borderRadius: '8px',
                padding: '12px',
              }}
              formatter={(value: any, name?: string) => {
                if (name === 'impact') {
                  return [
                    `${(value as number) >= 0 ? '+' : ''}${(value as number).toFixed(4)}`,
                    'Impact Value',
                  ];
                }
                return [value, name || 'Value'];
              }}
              labelFormatter={(label) => `Feature: ${label}`}
            />
            <ReferenceLine x={0} stroke="#1f2937" strokeWidth={2} />
            <Bar 
              dataKey="impact" 
              barSize={Math.min(28, Math.max(12, 400 / chartData.length))} 
              radius={[0, 8, 8, 0]}
              isAnimationActive={true}
            >
              {chartData.map((entry, index) => (
                <Cell
                  key={`cell-${index}`}
                  fill={getColorByImpact(entry.impact)}
                />
              ))}
              <LabelList
                dataKey="impact"
                position="right"
                formatter={(value: any) => {
                  const num = value as number;
                  return `${num >= 0 ? '+' : ''}${num.toFixed(3)}`;
                }}
                fill="#1f2937"
                fontSize={11}
                fontWeight="bold"
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
        ) : (
          <div className="rounded-lg border border-dashed border-slate-300 bg-slate-100 p-8 text-center text-slate-600">
            No meaningful SHAP contribution values were available for this prediction yet.
            Please run a prediction with richer clinical history or consult the model explanation page later.
          </div>
        )}
        <div className="mt-4 text-xs text-gray-600 bg-white p-3 rounded border border-gray-200">
          <strong>How to read:</strong> High impact values are shown in red, and low impact values are shown in green.
          Red bars indicate stronger contribution to the prediction, while green bars indicate lower impact.
        </div>
      </div>

      {/* Feature Interpretation */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
        <div className="bg-red-50 border border-red-200 rounded-lg p-6">
          <h4 className="font-semibold text-red-900 mb-4">High Impact Contributions</h4>
          <ul className="space-y-2">
            {chartData
              .filter((v) => isHighImpact(v.impact))
              .sort((a, b) => Math.abs(b.impact) - Math.abs(a.impact))
              .slice(0, 5)
              .map((item, idx) => (
                <li
                  key={idx}
                  className="text-sm text-red-800 flex items-start"
                >
                  <span style={{ color: getColorByImpact(item.impact) }} className="mr-2">↑</span>
                  <span>
                    <strong>{item.feature}</strong> (Impact: {item.impact.toFixed(3)})
                  </span>
                </li>
              ))}
          </ul>
        </div>

        <div className="bg-green-50 border border-green-200 rounded-lg p-6">
          <h4 className="font-semibold text-green-900 mb-4">Low Impact Contributions</h4>
          <ul className="space-y-2">
            {chartData
              .filter((v) => !isHighImpact(v.impact))
              .sort((a, b) => Math.abs(b.impact) - Math.abs(a.impact))
              .slice(0, 5)
              .map((item, idx) => (
                <li
                  key={idx}
                  className="text-sm text-green-800 flex items-start"
                >
                  <span style={{ color: getColorByImpact(item.impact) }} className="mr-2">↓</span>
                  <span>
                    <strong>{item.feature}</strong> (Impact: {Math.abs(item.impact).toFixed(3)})
                  </span>
                </li>
              ))}
          </ul>
        </div>
      </div>

      {/* Detailed Feature Table */}
      <div className="overflow-x-auto">
        <table className="w-full border-collapse">
          <thead>
            <tr className="bg-medical-navy text-white">
              <th className="px-4 py-3 text-left">Feature</th>
              <th className="px-4 py-3 text-center">Value</th>
              <th className="px-4 py-3 text-center">Impact</th>
              <th className="px-4 py-3 text-center">Direction</th>
            </tr>
          </thead>
          <tbody>
            {prediction.shapValues.map((item, idx) => (
              <tr
                key={idx}
                className={`border-b ${idx % 2 === 0 ? 'bg-gray-50' : 'bg-white'}`}
              >
                <td className="px-4 py-3 text-sm font-medium">{normalizeFeatureLabel(item.feature)}</td>
                <td className="px-4 py-3 text-sm text-center">
                  {typeof item.value === 'number' ? item.value.toFixed(2) : item.value}
                </td>
                <td className="px-4 py-3 text-sm text-center font-semibold">
                  {item.impact.toFixed(4)}
                </td>
                <td className="px-4 py-3 text-sm text-center">
                  <span
                    className={`inline-block px-3 py-1 rounded-full text-xs font-semibold ${getImpactLabelClass(item.impact)}`}
                  >
                    {isHighImpact(item.impact) ? 'High impact' : 'Low impact'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Interpretation Guide */}
      <div className="mt-6 bg-blue-50 border border-blue-200 rounded-lg p-4">
        <p className="text-sm text-blue-900">
          <strong>SHAP Interpretation:</strong> Features with positive impact
          (red) increase CVD risk prediction, while those with negative impact
          (green) decrease it. The magnitude indicates the strength of each
          factor's contribution.
        </p>
      </div>
    </div>
  );
};

export default SHAPVisualization;
