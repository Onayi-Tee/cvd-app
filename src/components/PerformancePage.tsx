import type { Prediction, ModelMetrics } from '../utils/types';
import SHAPVisualization from './SHAPVisualization';
import ModelComparison from './ModelComparison';

interface PerformancePageProps {
  prediction: Prediction | null;
  modelMetrics: ModelMetrics[];
}

const PerformancePage: React.FC<PerformancePageProps> = ({
  prediction,
  modelMetrics,
}) => {
  return (
    <div className="space-y-12">
      {/* Page Header */}
      <div className="bg-gradient-to-r from-blue-50 to-emerald-50 rounded-lg p-8 border-l-4 border-emerald-500">
        <h1 className="text-3xl font-bold text-blue-900 mb-2">
          Performance & Explainability
        </h1>
        <p className="text-gray-600">
          Comprehensive analysis of CardiRisk Assist model performance and SHAP-based explanation of clinical factors driving the prediction.
        </p>
      </div>

      {/* Performance Metrics Section */}
      <div>
        <div className="mb-6">
          <h2 className="text-2xl font-bold text-blue-900 mb-2">
            📊 Model Performance Comparison
          </h2>
          <p className="text-gray-600">
            CardiRisk Assist compared against RNN (LSTM) and traditional Logistic Regression models across key
            evaluation metrics: Accuracy, AUC-OC, Precision, Recall, and F1-Score.
          </p>
        </div>
        <ModelComparison metrics={modelMetrics} />
      </div>

      {/* Key Performance Insights */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="card-medical p-6">
          <div className="flex items-start gap-4">
            <div className="text-3xl">🎯</div>
            <div className="flex-1">
              <h3 className="font-semibold text-blue-900 mb-2">Why CardiRisk Assist?</h3>
              <p className="text-sm text-gray-600">
                CardiRisk Assist leverages transformer-based clinical modeling to capture complex medical relationships,
                helping clinicians identify elevated cardiovascular risk with greater precision.
              </p>
            </div>
          </div>
        </div>

        <div className="card-medical p-6">
          <div className="flex items-start gap-4">
            <div className="text-3xl">📈</div>
            <div className="flex-1">
              <h3 className="font-semibold text-blue-900 mb-2">Better Metrics</h3>
              <p className="text-sm text-gray-600">
                CardiRisk Assist consistently outperforms RNN and Logistic Regression on AUC-OC and sensitivity,
                helping reduce missed high-risk cases in clinical practice.
              </p>
            </div>
          </div>
        </div>

        <div className="card-medical p-6">
          <div className="flex items-start gap-4">
            <div className="text-3xl">🔍</div>
            <div className="flex-1">
              <h3 className="font-semibold text-blue-900 mb-2">Explainability</h3>
              <p className="text-sm text-gray-600">
                SHAP values decode which clinical factors most influenced the prediction,
                building clinician trust and enabling evidence-based decision-making.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* SHAP Explanation Section */}
      {prediction ? (
        <div>
          <div className="mb-6">
            <h2 className="text-2xl font-bold text-blue-900 mb-2">
              🔬 SHAP Explainability Analysis
            </h2>
            <p className="text-gray-600">
              Breakdown of clinical factors driving the current prediction. Red arrows (↑) indicate
              factors increasing CVD risk, while green arrows (↓) indicate protective factors.
            </p>
          </div>
          <SHAPVisualization prediction={prediction} />
        </div>
      ) : (
        <div className="bg-blue-50 border-l-4 border-blue-500 rounded-lg p-8">
          <h3 className="text-lg font-semibold text-blue-900 mb-2">⚠️ No Prediction Available</h3>
          <p className="text-gray-700">
            Please go to the <strong>Home</strong> page to enter patient data and generate a prediction.
            Once a prediction is generated, detailed SHAP explanations will appear here.
          </p>
        </div>
      )}

      {/* Clinical Guidance Section */}
      <div className="bg-emerald-50 rounded-lg p-8 border-l-4 border-emerald-500">
        <h3 className="text-xl font-bold text-emerald-900 mb-4">📋 Clinical Guidance</h3>
        <div className="space-y-3 text-gray-700">
          <p>
            <strong>Interpreting SHAP Values:</strong> SHAP (SHapley Additive exPlanations) values
            quantify each feature's contribution to pushing the prediction away from the base value
            (average prediction across dataset).
          </p>
          <p>
            <strong>High-Risk Factors:</strong> Review red (risk-increasing) factors carefully.
            These are clinical indicators that significantly elevated the CVD risk score.
          </p>
          <p>
            <strong>Model Comparison:</strong> BEHRT achieves 90.04% accuracy with superior recall
            (92.1%), meaning fewer high-risk patients are missed compared to traditional methods.
          </p>
          <p>
            <strong>Clinical Decision-Making:</strong> Use SHAP explanations to understand the
            rationale behind predictions, discuss with patients, and plan preventive interventions.
          </p>
        </div>
      </div>

      {/* Metrics Definition */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg shadow-md p-6">
          <h4 className="font-semibold text-blue-900 mb-4">📐 Performance Metrics</h4>
          <ul className="space-y-2 text-sm text-gray-700">
            <li>
              <strong>Accuracy:</strong> Proportion of correct predictions (both TP & TN)
            </li>
            <li>
              <strong>AUC-OC:</strong> Area under curve; higher = better discrimination between risk
              classes
            </li>
            <li>
              <strong>Precision:</strong> Of predicted high-risk, how many actually are
            </li>
            <li>
              <strong>Recall:</strong> Of actual high-risk patients, how many we catch
            </li>
            <li>
              <strong>F1-Score:</strong> Harmonic mean balancing Precision & Recall
            </li>
          </ul>
        </div>

        <div className="bg-white rounded-lg shadow-md p-6">
          <h4 className="font-semibold text-blue-900 mb-4">🧠 Model Architectures</h4>
          <ul className="space-y-2 text-sm text-gray-700">
            <li>
              <strong>CardiRisk Assist:</strong> Transformer-backed clinical risk model for cardiovascular assessment
            </li>
            <li>
              <strong>RNN (LSTM):</strong> Recurrent neural networks; good for sequential patterns
              but less parallelizable
            </li>
            <li>
              <strong>Logistic Regression:</strong> Classical statistical method; interpretable but
              assumes linear relationships
            </li>
          </ul>
        </div>
      </div>
    </div>
  );
};

export default PerformancePage;
