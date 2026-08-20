import type { Prediction } from '../utils/types';

interface ClinicalExplainabilityPanelProps {
  prediction: Prediction | null;
}

const ClinicalExplainabilityPanel: React.FC<ClinicalExplainabilityPanelProps> = ({ prediction }) => {
  if (!prediction) {
    return (
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="section-title">Clinical Explainability</h2>
        <p className="text-gray-600 mb-6">
          This panel surfaces SHAP-driven clinical evidence for the most recent prediction.
          Generate a risk assessment to see the top contributing factors.
        </p>
        <div className="space-y-4">
          <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
            <p className="font-semibold text-blue-900">Top contributing factors</p>
            <p className="text-sm text-gray-600 mt-2">Risk factors appear here once a prediction is available.</p>
          </div>
          <div className="bg-gray-50 border border-gray-200 rounded-xl p-4">
            <p className="font-semibold text-slate-900">Clinical support guidance</p>
            <p className="text-sm text-gray-600 mt-2">The right panel will display a concise SHAP summary for clinician review.</p>
          </div>
        </div>
      </div>
    );
  }

  const sortedFactors = [...prediction.shapValues]
    .sort((a, b) => Math.abs(b.impact) - Math.abs(a.impact))
    .slice(0, 5);

  const getImpactLabel = (impact: number) => {
    const absImpact = Math.abs(impact);
    if (absImpact >= 0.2) return 'High impact';
    if (absImpact >= 0.12) return 'Medium impact';
    return 'Low impact';
  };

  const getBarWidth = (impact: number) => {
    return `${Math.min(100, Math.max(20, Math.round(Math.abs(impact) * 320)))}px`;
  };

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <h2 className="section-title">Clinical Explainability (SHAP Interpretation)</h2>
      <p className="text-gray-600 mb-6">
        Top risk factors and their estimated contribution to the cardiovascular risk prediction.
      </p>

      <div className="space-y-4">
        {sortedFactors.map((factor, idx) => (
          <div key={idx} className="rounded-xl border border-slate-200 p-4 bg-slate-50">
            <div className="flex justify-between items-start gap-4">
              <div>
                <p className="font-semibold text-slate-900">{factor.feature}</p>
                <p className="text-sm text-gray-600 mt-1">{getImpactLabel(factor.impact)}</p>
              </div>
              <div className="text-right">
                <p className="text-sm text-slate-700 font-semibold">{factor.direction === 'positive' ? 'Risk ↑' : 'Risk ↓'}</p>
                <p className="text-sm text-gray-500">{factor.impact.toFixed(3)}</p>
              </div>
            </div>
            <div className="mt-3 h-3 rounded-full bg-slate-200 overflow-hidden">
              <div
                className={`h-3 rounded-full ${factor.direction === 'positive' ? 'bg-red-500' : 'bg-emerald-500'}`}
                style={{ width: getBarWidth(factor.impact) }}
              />
            </div>
          </div>
        ))}
      </div>

      <div className="mt-6 bg-blue-50 border border-blue-200 rounded-lg p-4">
        <p className="text-sm text-blue-900">
          This explainability panel is intended to support clinical review of the AI risk output.
          Review the highest impact factors before making care decisions.
        </p>
      </div>
    </div>
  );
};

export default ClinicalExplainabilityPanel;
