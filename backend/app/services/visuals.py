import httpx
import asyncio
from typing import List, Dict, Optional
from pathlib import Path
import random
from app.config import settings
import requests

class VisualsService:
    def __init__(self):
        self.pixabay_key = settings.PIXABAY_API_KEY
        self.comfyui_host = settings.COMFYUI_HOST
    
    async def search_stock_videos(self, query: str, per_page: int = 5) -> List[Dict]:
        """Search Pixabay for free stock videos."""
        if not self.pixabay_key:
            return []
        
        url = "https://pixabay.com/api/videos/"
        params = {
            "key": self.pixabay_key,
            "q": query,
            "per_page": per_page,
            "safesearch": "true",
            "orientation": "vertical"  # 9:16 for Shorts
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(url, params=params)
                data = resp.json()
                hits = data.get("hits", [])
                results = []
                for hit in hits:
                    videos = hit.get("videos", {})
                    # Prefer smallest vertical size suitable for shorts
                    size_order = ["small", "medium", "large", "tiny"]
                    video_url = None
                    for size in size_order:
                        if size in videos:
                            video_url = videos[size].get("url")
                            if video_url:
                                break
                    if video_url:
                        results.append({
                            "id": hit["id"],
                            "url": video_url,
                            "thumbnail": hit.get("videos", {}).get("medium", {}).get("thumbnail", hit.get("pageURL", "")),
                            "duration": hit.get("duration", 10),
                            "tags": hit.get("tags", ""),
                            "source": "pixabay"
                        })
                return results
        except Exception as e:
            print(f"Pixabay video search error: {e}")
            return []
    
    async def search_stock_images(self, query: str, per_page: int = 5) -> List[Dict]:
        """Search Pixabay for free stock images (can be animated later)."""
        if not self.pixabay_key:
            return []
        
        url = "https://pixabay.com/api/"
        params = {
            "key": self.pixabay_key,
            "q": query,
            "per_page": per_page,
            "safesearch": "true",
            "orientation": "vertical"
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(url, params=params)
                data = resp.json()
                hits = data.get("hits", [])
                return [{
                    "id": h["id"],
                    "url": h.get("largeImageURL", h.get("webformatURL", "")),
                    "thumbnail": h.get("previewURL", ""),
                    "source": "pixabay"
                } for h in hits]
        except Exception as e:
            print(f"Pixabay image search error: {e}")
            return []
    
    async def download_media(self, url: str, output_path: Path) -> bool:
        """Download media file to local storage."""
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    output_path.write_bytes(resp.content)
                    return True
            return False
        except Exception as e:
            print(f"Download error: {e}")
            return False
    
    async def generate_ai_image(self, prompt: str, width: int = 1080, height: int = 1920) -> Optional[str]:
        """Generate image via ComfyUI API."""
        # This requires a ComfyUI workflow to be set up
        # For now, return None and let the caller handle fallback to stock
        # Full implementation would queue a prompt and retrieve the image
        try:
            # Simple health check
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{self.comfyui_host}/system_stats")
                if resp.status_code != 200:
                    print("ComfyUI not reachable")
                    return None
            
            # TODO: Implement actual ComfyUI workflow submission
            # This requires a specific workflow JSON for text-to-image
            print(f"ComfyUI image generation requested for: {prompt}")
            return None
        except Exception as e:
            print(f"ComfyUI error: {e}")
            return None
    
    async def find_or_generate_visuals(self, scenes: List[Dict], visual_type: str = "stock_footage",
                                       project_dir: Path = None) -> List[Dict]:
        """For each scene, find stock footage or generate AI visuals."""
        assets = []
        if project_dir is None:
            project_dir = settings.PROJECTS_DIR / "temp"
            project_dir.mkdir(parents=True, exist_ok=True)
        
        for i, scene in enumerate(scenes):
            desc = scene.get("visual_description", scene.get("narration_text", ""))
            
            if visual_type == "stock_footage":
                # Search Pixabay
                results = await self.search_stock_videos(desc)
                if not results:
                    results = await self.search_stock_images(desc)
                
                if results:
                    chosen = random.choice(results)
                    ext = ".mp4" if chosen["source"] == "pixabay" and "url" in chosen else ".jpg"
                    filename = f"scene_{i+1:02d}{ext}"
                    local_path = project_dir / filename
                    
                    success = await self.download_media(chosen["url"], local_path)
                    if success:
                        assets.append({
                            "scene_index": i,
                            "type": "video" if ext == ".mp4" else "image",
                            "source": "pixabay",
                            "source_url": chosen["url"],
                            "local_path": str(local_path),
                            "description": desc
                        })
                        continue
            
            elif visual_type == "ai_generated":
                # Try ComfyUI
                ai_path = await self.generate_ai_image(desc)
                if ai_path:
                    assets.append({
                        "scene_index": i,
                        "type": "image",
                        "source": "comfyui",
                        "source_url": "",
                        "local_path": ai_path,
                        "description": desc
                    })
                    continue
            
            # Fallback: empty asset
            assets.append({
                "scene_index": i,
                "type": "placeholder",
                "source": "none",
                "source_url": "",
                "local_path": "",
                "description": desc
            })
        
        return assets

visuals_service = VisualsService()
