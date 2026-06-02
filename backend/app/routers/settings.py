from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app import models
from app.services.youtube import youtube_service
from app.services.visuals import visuals_service
from app.services.audio import audio_service
from app.config import settings
import json

router = APIRouter(prefix="/settings", tags=["settings"])

@router.get("/", response_model=dict)
def get_settings(db: Session = Depends(get_db)):
    """Get all application settings."""
    settings_dict = {}
    rows = db.query(models.Setting).all()
    for row in rows:
        try:
            settings_dict[row.key] = json.loads(row.value) if row.value else None
        except:
            settings_dict[row.key] = row.value
    
    # Include defaults
    settings_dict.setdefault("ollama_host", settings.OLLAMA_HOST)
    settings_dict.setdefault("ollama_model", settings.OLLAMA_MODEL)
    settings_dict.setdefault("comfyui_host", settings.COMFYUI_HOST)
    settings_dict.setdefault("pixabay_api_key", settings.PIXABAY_API_KEY)
    
    return settings_dict

@router.put("/", response_model=dict)
def update_settings(data: dict, db: Session = Depends(get_db)):
    """Update application settings."""
    for key, value in data.items():
        setting = db.query(models.Setting).filter(models.Setting.key == key).first()
        if setting:
            setting.value = json.dumps(value) if isinstance(value, (dict, list)) else str(value)
        else:
            setting = models.Setting(key=key, value=json.dumps(value) if isinstance(value, (dict, list)) else str(value))
            db.add(setting)
    db.commit()
    return {"status": "success"}

@router.get("/youtube/status", response_model=dict)
def youtube_auth_status():
    """Check YouTube authentication status."""
    if settings.YOUTUBE_CREDENTIALS_FILE.exists():
        return {"status": "authenticated"}
    return {"status": "not_authenticated"}

@router.post("/youtube/auth", response_model=dict)
def youtube_auth(data: dict = None):
    """Start or complete YouTube OAuth."""
    auth_code = data.get("code") if data else None
    result = youtube_service.authenticate(auth_code=auth_code)
    return result

@router.post("/youtube/revoke", response_model=dict)
def youtube_revoke():
    """Revoke YouTube authentication."""
    return youtube_service.revoke_auth()

@router.get("/youtube/channel", response_model=dict)
def youtube_channel():
    """Get connected YouTube channel info."""
    return youtube_service.get_channel_info()

@router.get("/voices", response_model=list)
async def list_voices():
    """List available TTS voices."""
    voices = await audio_service.list_voices()
    # Filter to common languages, return simplified list
    result = []
    for v in voices:
        result.append({
            "name": v.get("Name", ""),
            "display_name": v.get("FriendlyName", v.get("Name", "")),
            "locale": v.get("Locale", ""),
            "gender": v.get("Gender", ""),
            "suggested": v.get("Locale", "").startswith("en-")
        })
    return result

@router.get("/comfyui/status", response_model=dict)
async def comfyui_status():
    """Check ComfyUI connection status."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{settings.COMFYUI_HOST}/system_stats")
            if resp.status_code == 200:
                return {"status": "connected", "info": resp.json()}
    except:
        pass
    return {"status": "disconnected", "host": settings.COMFYUI_HOST}
