import asyncio
from datetime import datetime, timedelta
from typing import List
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from app.config import settings
from app.database import SessionLocal
from app import models
from app.services.research import research_service
from app.services.script import script_service
from app.services.visuals import visuals_service
from app.services.audio import audio_service
from app.services.video import video_service
from app.services.youtube import youtube_service

class SchedulerService:
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.scheduler.start()
        self._register_default_jobs()
    
    def _register_default_jobs(self):
        """Register the daily research job."""
        # Daily research at midnight
        self.scheduler.add_job(
            self._daily_research_job,
            CronTrigger(hour=0, minute=0),
            id="daily_research",
            replace_existing=True
        )
        
        # Upload checker every 15 minutes
        self.scheduler.add_job(
            self._process_upload_queue,
            "interval",
            minutes=15,
            id="upload_queue",
            replace_existing=True
        )
    
    def _daily_research_job(self):
        """Run research for all active projects with auto_generate enabled."""
        db = SessionLocal()
        try:
            projects = db.query(models.Project).filter(
                models.Project.status == "active"
            ).all()
            
            for project in projects:
                import json
                schedule_settings = json.loads(project.schedule_settings) if isinstance(project.schedule_settings, str) else project.schedule_settings
                if schedule_settings.get("auto_generate"):
                    # Create a job for batch generation
                    job = models.Job(
                        project_id=project.id,
                        job_type="batch",
                        status="queued"
                    )
                    db.add(job)
            
            db.commit()
            
            # Process queued jobs
            self._process_job_queue()
            
        finally:
            db.close()
    
    def _process_job_queue(self):
        """Process queued generation jobs."""
        db = SessionLocal()
        try:
            jobs = db.query(models.Job).filter(
                models.Job.status == "queued",
                models.Job.job_type.in_(["batch", "generate"])
            ).limit(3).all()
            
            for job in jobs:
                job.status = "running"
                db.commit()
                
                try:
                    self._run_generation_job(db, job)
                    job.status = "completed"
                except Exception as e:
                    job.status = "failed"
                    job.logs += f"\nError: {str(e)}"
                
                db.commit()
                
        finally:
            db.close()
    
    def _run_generation_job(self, db, job):
        """Run the full generation pipeline for a project."""
        import json
        import asyncio as aio
        
        def run_async(coro):
            try:
                loop = aio.get_event_loop()
                if loop.is_running():
                    import concurrent.futures
                    with concurrent.futures.ThreadPoolExecutor() as pool:
                        future = pool.submit(aio.run, coro)
                        return future.result()
                else:
                    return loop.run_until_complete(coro)
            except RuntimeError:
                return aio.run(coro)
        
        project = db.query(models.Project).get(job.project_id)
        if not project:
            return
        
        schedule_settings = json.loads(project.schedule_settings) if isinstance(project.schedule_settings, str) else project.schedule_settings
        
        # 1. Research topic
        research = run_async(research_service.research_topic(
            f"{project.category} {project.subcategory}",
            project.category
        ))
        
        topic = research["topic"]
        
        # 2. Generate script
        script_data = run_async(script_service.generate_script(
            topic=topic,
            category=project.category,
            context=research["context"],
            duration=schedule_settings.get("total_duration", 45)
        ))
        
        # 3. Save script
        script = models.Script(
            project_id=project.id,
            title=script_data.get("title", topic),
            content=script_data.get("hook", "") + "\n\n" + "\n".join([s["narration_text"] for s in script_data.get("scenes", [])]),
            scenes=script_data.get("scenes", []),
            hashtags=",".join(script_data.get("hashtags", [])),
            status="approved"
        )
        db.add(script)
        db.commit()
        
        # 4. Generate visuals
        project_dir = settings.PROJECTS_DIR / str(project.id) / str(script.id)
        project_dir.mkdir(parents=True, exist_ok=True)
        
        # Extract visual settings for AI generation
        visual_settings = json.loads(project.visual_settings) if isinstance(project.visual_settings, str) else project.visual_settings
        
        visual_assets = run_async(visuals_service.find_or_generate_visuals(
            script_data.get("scenes", []),
            visual_type=project.visual_type,
            project_dir=project_dir,
            style=visual_settings.get("ai_style", ""),
            lora_strength=visual_settings.get("lora_strength", 0.8)
        ))
        
        # Save asset records
        for asset in visual_assets:
            db.add(models.Asset(
                project_id=project.id,
                script_id=script.id,
                scene_index=asset["scene_index"],
                asset_type=asset["type"],
                source=asset["source"],
                source_url=asset.get("source_url", ""),
                local_path=asset.get("local_path", "")
            ))
        
        # 5. Generate audio
        audio_settings = json.loads(project.audio_settings) if isinstance(project.audio_settings, str) else project.audio_settings
        audio_assets = run_async(audio_service.generate_scene_voiceovers(
            script_data.get("scenes", []),
            voice_id=audio_settings.get("voice_id", "en-US-AriaNeural"),
            project_dir=project_dir
        ))
        
        for asset in audio_assets:
            db.add(models.Asset(
                project_id=project.id,
                script_id=script.id,
                scene_index=asset["scene_index"],
                asset_type="audio",
                source="edge_tts",
                local_path=asset["local_path"]
            ))
        
        db.commit()
        
        # 6. Assemble video
        output_path = project_dir / "final_video.mp4"
        caption_settings = json.loads(project.caption_settings) if isinstance(project.caption_settings, str) else project.caption_settings
        
        success = video_service.assemble_video(
            visual_assets=visual_assets,
            audio_assets=audio_assets,
            caption_settings=caption_settings,
            output_path=output_path,
            scenes=script_data.get("scenes", [])
        )
        
        if success:
            # 7. Generate SEO metadata
            seo = run_async(script_service.generate_seo_metadata(
                topic=topic,
                category=project.category,
                script_content=script.content
            ))
            
            # 8. Schedule upload
            next_slot = self._get_next_upload_slot(project)
            upload = models.Upload(
                project_id=project.id,
                script_id=script.id,
                video_path=str(output_path),
                scheduled_for=next_slot,
                status="queued",
                title=seo.get("title", script.title),
                description=seo.get("description", ""),
                tags=",".join(seo.get("tags", [])[:15])
            )
            db.add(upload)
            db.commit()
    
    def _process_upload_queue(self):
        """Process uploads that are scheduled for now or past."""
        db = SessionLocal()
        try:
            now = datetime.utcnow()
            uploads = db.query(models.Upload).filter(
                models.Upload.status == "queued",
                models.Upload.scheduled_for <= now
            ).limit(5).all()
            
            for upload in uploads:
                upload.status = "processing"
                db.commit()
                
                try:
                    result = youtube_service.upload_video(
                        video_path=upload.video_path,
                        title=upload.title,
                        description=upload.description,
                        tags=upload.tags.split(",") if upload.tags else [],
                        privacy_status="private",
                        publish_at=upload.scheduled_for.isoformat() + "Z" if upload.scheduled_for else None,
                        thumbnail_path=upload.thumbnail_path
                    )
                    
                    if result["status"] == "success":
                        upload.status = "done"
                        upload.youtube_video_id = result["video_id"]
                        upload.uploaded_at = datetime.utcnow()
                    else:
                        upload.status = "failed"
                        
                except Exception as e:
                    upload.status = "failed"
                
                db.commit()
                
        finally:
            db.close()
    
    def _get_next_upload_slot(self, project) -> datetime:
        """Calculate the next available upload slot based on project schedule."""
        import json
        schedule_settings = json.loads(project.schedule_settings) if isinstance(project.schedule_settings, str) else project.schedule_settings
        
        days = schedule_settings.get("days", ["monday"])
        times = schedule_settings.get("times", ["09:00"])
        
        now = datetime.utcnow()
        day_map = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, 
                   "friday": 4, "saturday": 5, "sunday": 6}
        day_nums = [day_map.get(d.lower(), 0) for d in days]
        
        # Find next available day
        for i in range(8):
            check_day = now + timedelta(days=i)
            if check_day.weekday() in day_nums:
                # Use first time slot
                hour, minute = map(int, times[0].split(":"))
                slot = check_day.replace(hour=hour, minute=minute, second=0, microsecond=0)
                if slot > now:
                    return slot
        
        return now + timedelta(days=1)
    
    def trigger_batch_now(self, project_id: int):
        """Manually trigger batch generation for a project."""
        db = SessionLocal()
        try:
            job = models.Job(
                project_id=project_id,
                job_type="batch",
                status="queued"
            )
            db.add(job)
            db.commit()
            
            # Run immediately in background
            self.scheduler.add_job(
                self._process_job_queue,
                "date",
                run_date=datetime.utcnow() + timedelta(seconds=5),
                id=f"manual_batch_{project_id}",
                replace_existing=True
            )
            
            return {"status": "success", "job_id": job.id}
        finally:
            db.close()

scheduler_service = SchedulerService()
