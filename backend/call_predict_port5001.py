import requests

url = 'http://127.0.0.1:5001/api/predict-patient'
payload = {
    'patient_code': 'PAT-0001',
    'clinician_id': 1,
    'save_to_db': True,
    'save_plots': False,
    'top_k': 10
}
try:
    r = requests.post(url, json=payload, timeout=15)
    print('STATUS', r.status_code)
    try:
        print(r.json())
    except Exception as e:
        print('No JSON response', e)
except Exception as e:
    print('Request failed', e)
