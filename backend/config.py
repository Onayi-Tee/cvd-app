import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    # dotenv not installed or .env missing — proceed with environment variables
    pass

class Settings:
    # Database
    DATABASE_URL = os.getenv("DATABASE_URL")
    if not DATABASE_URL:
        db_host = os.getenv("DB_HOST")
        db_name = os.getenv("DB_NAME")
        if db_host and db_name:
            db_driver = os.getenv("DB_DRIVER", "mysql+mysqlconnector")
            db_port = os.getenv("DB_PORT", "3306")
            db_user = os.getenv("DB_USER", "root")
            db_password = os.getenv("DB_PASSWORD", "Onayi123")
            DATABASE_URL = (
                f"{db_driver}://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
            )
        else:
            DATABASE_URL = "sqlite:///./test.db"
    
    # API
    API_TITLE = "CVD Risk Prediction API"
    API_VERSION = "1.0.0"
    API_DESCRIPTION = "Backend API for CVD Risk Prediction System"
    
    # CORS
    CORS_ORIGINS = [
        "http://localhost:5173",  # Vite dev server
        "http://localhost:3000",
        "http://localhost:5000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        os.getenv("FRONTEND_URL", "http://localhost:5173")
    ]
    
    # Model paths
    MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "src", "utils")
    BEHRT_MODEL_PATH = os.path.join(MODELS_DIR, "behrt_model.pth")
    BEHRT_OPTIMIZER_PATH = os.path.join(MODELS_DIR, "behrt_optimizer.pth")
    RNN_MODEL_PATH = os.path.join(MODELS_DIR, "rnn_model.pth")
    LSTM_MODEL_PATH = os.path.join(MODELS_DIR, "lstm_model.pth")
    
    # Scaler and vocabulary paths
    SCALER_PATH = os.getenv("SCALER_PATH", os.path.join(MODELS_DIR, "scaler.pkl"))
    # Use 'vocab.pkl' which exists in src/utils; fallback to environment var if provided
    VOCAB_PATH = os.getenv("VOCAB_PATH", os.path.join(MODELS_DIR, "vocab.pkl"))
    
    # JWT settings
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
    JWT_ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30

settings = Settings()
