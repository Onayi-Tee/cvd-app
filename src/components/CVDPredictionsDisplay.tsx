import type { CVDPrediction } from '../utils/types';

interface CVDPredictionsDisplayProps {
  predictions: CVDPrediction[];
}

const getRiskColor = (
  level: string
): { bg: string; text: string; border: string; icon: string } => {
  switch (level) {
    case 'Critical':
      return {
        bg: 'bg-red-50',
        text: 'text-red-900',
        border: 'border-red-300',
        icon: '🔴',
      };
    case 'High':
      return {
        bg: 'bg-orange-50',
        text: 'text-orange-900',
        border: 'border-orange-300',
        icon: '🟠',
      };
    case 'Medium':
      return {
        bg: 'bg-yellow-50',
        text: 'text-yellow-900',
        border: 'border-yellow-300',
        icon: '🟡',
      };
    case 'Low':
      return {
        bg: 'bg-green-50',
        text: 'text-green-900',
        border: 'border-green-300',
        icon: '🟢',
      };
    default:
      return {
        bg: 'bg-gray-50',
        text: 'text-gray-900',
        border: 'border-gray-300',
        icon: '⚪',
      };
  }
};

const CVDPredictionsDisplay: React.FC<CVDPredictionsDisplayProps> = ({ predictions }) => {
  if (!predictions || predictions.length === 0) {
    return null;
  }

  return (
    <div className="mt-8">
      <h3 className="subsection-title mb-6">Risk Assessment by CVD Type</h3>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {predictions.map((pred, idx) => {
          const colors = getRiskColor(pred.riskLevel);
          const probPercent = (pred.probability * 100).toFixed(1);
          const confPercent = (pred.confidence * 100).toFixed(0);

          return (
            <div
              key={idx}
              className={`${colors.bg} border-2 ${colors.border} rounded-lg p-6 ${colors.text} shadow-md hover:shadow-lg transition-shadow`}
            >
              <div className="flex items-center mb-3">
                <span className="text-3xl mr-3">{colors.icon}</span>
                <div className="flex-1">
                  <h4 className="font-bold text-sm">{pred.condition}</h4>
                  <p className="text-xs opacity-75">{pred.riskLevel} Risk</p>
                </div>
              </div>

              <div className="space-y-3">
                {/* Probability Bar */}
                <div>
                  <div className="flex justify-between items-center mb-1">
                    <label className="text-xs font-semibold">Probability</label>
                    <span className="text-sm font-bold">{probPercent}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className={`h-2 rounded-full transition-all ${
                        pred.riskLevel === 'Critical'
                          ? 'bg-red-500'
                          : pred.riskLevel === 'High'
                            ? 'bg-orange-500'
                            : pred.riskLevel === 'Medium'
                              ? 'bg-yellow-500'
                              : 'bg-green-500'
                      }`}
                      style={{ width: `${pred.probability * 100}%` }}
                    />
                  </div>
                </div>

                {/* Confidence */}
                <div className="text-xs">
                  <span className="font-semibold">Confidence: </span>
                  <span>{confPercent}%</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Summary */}
      <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <p className="text-sm text-blue-900">
          <strong>Note:</strong> These predictions represent 12-month risk assessments
          for heart failure and ischemic heart disease. The overall risk score reflects
          the combined cardiovascular disease probability. Consultation with healthcare
          professionals is recommended for clinical decision-making.
        </p>
      </div>
    </div>
  );
};

export default CVDPredictionsDisplay;
