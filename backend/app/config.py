from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    APP_NAME: str = "AI Shorts Creator"
    DEBUG: bool = True
    
    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    STORAGE_DIR: Path = BASE_DIR / "storage"
    PROJECTS_DIR: Path = STORAGE_DIR / "projects"
    COMFYUI_DIR: Path = STORAGE_DIR / "comfyui"
    DB_PATH: Path = STORAGE_DIR / "db.sqlite3"
    
    # API
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8002
    FRONTEND_URL: str = "http://localhost:5173"
    
    # External Services
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1"
    COMFYUI_HOST: str = "http://127.0.0.1:8188"
    PIXABAY_API_KEY: str = ""  # User fills in settings
    
    # YouTube
    YOUTUBE_CLIENT_SECRETS_FILE: Path = STORAGE_DIR / "client_secrets.json"
    YOUTUBE_CREDENTIALS_FILE: Path = STORAGE_DIR / "youtube_credentials.json"
    
    # Video Defaults
    DEFAULT_WIDTH: int = 1080
    DEFAULT_HEIGHT: int = 1920
    DEFAULT_FPS: int = 30
    DEFAULT_DURATION: int = 45  # seconds
    
    class Config:
        env_file = ".env"

settings = Settings()
