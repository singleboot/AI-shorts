from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app import models
from app.services.scheduler import scheduler_service
import json

router = APIRouter(prefix="/projects", tags=["projects"])

@router.get("/", response_model=list)
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(models.Project).all()
    return [_project_to_dict(p) for p in projects]

@router.post("/", response_model=dict)
def create_project(project_data: dict, db: Session = Depends(get_db)):
    project = models.Project(
        name=project_data.get("name", "New Project"),
        source_type=project_data.get("source_type", "auto_research"),
        source_value=project_data.get("source_value", ""),
        category=project_data.get("category", "tech"),
        subcategory=project_data.get("subcategory", ""),
        visual_type=project_data.get("visual_type", "stock_footage"),
        visual_settings=json.dumps(project_data.get("visual_settings", {})),
        audio_settings=json.dumps(project_data.get("audio_settings", {})),
        caption_settings=json.dumps(project_data.get("caption_settings", {})),
        schedule_settings=json.dumps(project_data.get("schedule_settings", {})),
        seo_settings=json.dumps(project_data.get("seo_settings", {}))
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return _project_to_dict(project)

@router.get("/{project_id}", response_model=dict)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return _project_to_dict(project)

@router.put("/{project_id}", response_model=dict)
def update_project(project_id: int, project_data: dict, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    for key, value in project_data.items():
        if hasattr(project, key):
            if key in ["visual_settings", "audio_settings", "caption_settings", "schedule_settings", "seo_settings"]:
                setattr(project, key, json.dumps(value) if isinstance(value, dict) else value)
            else:
                setattr(project, key, value)
    
    db.commit()
    db.refresh(project)
    return _project_to_dict(project)

@router.delete("/{project_id}", response_model=dict)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(project)
    db.commit()
    return {"status": "deleted"}

@router.post("/{project_id}/batch", response_model=dict)
def trigger_batch(project_id: int, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return scheduler_service.trigger_batch_now(project_id)

@router.get("/{project_id}/scripts", response_model=list)
def list_project_scripts(project_id: int, db: Session = Depends(get_db)):
    scripts = db.query(models.Script).filter(models.Script.project_id == project_id).all()
    return [
        {
            "id": s.id,
            "project_id": s.project_id,
            "title": s.title,
            "content": s.content,
            "scenes": json.loads(s.scenes) if isinstance(s.scenes, str) else s.scenes,
            "hashtags": s.hashtags,
            "status": s.status,
            "created_at": s.created_at.isoformat() if s.created_at else None
        }
        for s in scripts
    ]

@router.get("/{project_id}/jobs", response_model=list)
def list_project_jobs(project_id: int, db: Session = Depends(get_db)):
    jobs = db.query(models.Job).filter(models.Job.project_id == project_id).order_by(models.Job.created_at.desc()).all()
    return [
        {
            "id": j.id,
            "project_id": j.project_id,
            "job_type": j.job_type,
            "status": j.status,
            "progress": j.progress,
            "logs": j.logs,
            "created_at": j.created_at.isoformat() if j.created_at else None,
            "completed_at": j.completed_at.isoformat() if j.completed_at else None
        }
        for j in jobs
    ]

@router.get("/{project_id}/uploads", response_model=list)
def list_project_uploads(project_id: int, db: Session = Depends(get_db)):
    uploads = db.query(models.Upload).filter(models.Upload.project_id == project_id).order_by(models.Upload.scheduled_for.desc()).all()
    return [
        {
            "id": u.id,
            "project_id": u.project_id,
            "script_id": u.script_id,
            "video_path": u.video_path,
            "scheduled_for": u.scheduled_for.isoformat() if u.scheduled_for else None,
            "youtube_video_id": u.youtube_video_id,
            "status": u.status,
            "title": u.title,
            "description": u.description,
            "tags": u.tags
        }
        for u in uploads
    ]

def _project_to_dict(project):
    return {
        "id": project.id,
        "name": project.name,
        "status": project.status,
        "source_type": project.source_type,
        "source_value": project.source_value,
        "category": project.category,
        "subcategory": project.subcategory,
        "visual_type": project.visual_type,
        "visual_settings": json.loads(project.visual_settings) if isinstance(project.visual_settings, str) else project.visual_settings,
        "audio_settings": json.loads(project.audio_settings) if isinstance(project.audio_settings, str) else project.audio_settings,
        "caption_settings": json.loads(project.caption_settings) if isinstance(project.caption_settings, str) else project.caption_settings,
        "schedule_settings": json.loads(project.schedule_settings) if isinstance(project.schedule_settings, str) else project.schedule_settings,
        "seo_settings": json.loads(project.seo_settings) if isinstance(project.seo_settings, str) else project.seo_settings,
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "updated_at": project.updated_at.isoformat() if project.updated_at else None
    }
