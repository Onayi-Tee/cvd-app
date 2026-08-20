from flask import Blueprint, jsonify

router = Blueprint('metrics', __name__, url_prefix='/metrics')

# Mock model metrics data
MOCK_METRICS = {
    'BEHRT': {
        'accuracy': 0.87,
        'auc': 0.91,
        'precision': 0.89,
        'recall': 0.84,
        'f1Score': 0.86
    },
    'RNN': {
        'accuracy': 0.85,
        'auc': 0.89,
        'precision': 0.87,
        'recall': 0.82,
        'f1Score': 0.84
    },
    'LSTM': {
        'accuracy': 0.90,
        'auc': 0.91,
        'precision': 0.89,
        'recall': 0.87,
        'f1Score': 0.88
    },
    'LogisticRegression': {
        'accuracy': 0.82,
        'auc': 0.86,
        'precision': 0.84,
        'recall': 0.79,
        'f1Score': 0.81
    }
}


@router.route('/all', methods=['GET'])
def get_all_metrics():
    metrics = []
    for model_name, model_metrics in MOCK_METRICS.items():
        metrics.append({
            'model': model_name,
            'accuracy': model_metrics['accuracy'],
            'auc': model_metrics['auc'],
            'precision': model_metrics['precision'],
            'recall': model_metrics['recall'],
            'f1Score': model_metrics['f1Score']
        })
    return jsonify(metrics)


@router.route('/comparison', methods=['GET'])
def get_model_comparison():
    metrics = []
    for model_name, model_metrics in MOCK_METRICS.items():
        metrics.append({
            'model': model_name,
            'accuracy': model_metrics['accuracy'],
            'auc': model_metrics['auc'],
            'precision': model_metrics['precision'],
            'recall': model_metrics['recall'],
            'f1Score': model_metrics['f1Score']
        })

    return jsonify({
        'models': metrics,
        'comparison': {
            'bestAccuracy': max(metrics, key=lambda x: x['accuracy'])['model'],
            'bestAUC': max(metrics, key=lambda x: x['auc'])['model'],
            'bestPrecision': max(metrics, key=lambda x: x['precision'])['model'],
            'bestRecall': max(metrics, key=lambda x: x['recall'])['model'],
        }
    })


@router.route('/<model_name>', methods=['GET'])
def get_model_metrics(model_name: str):
    if model_name not in MOCK_METRICS:
        return jsonify({'error': 'Model not found'}), 404
    metrics = MOCK_METRICS[model_name]
    return jsonify({
        'model': model_name,
        'accuracy': metrics['accuracy'],
        'auc': metrics['auc'],
        'precision': metrics['precision'],
        'recall': metrics['recall'],
        'f1Score': metrics['f1Score']
    })
