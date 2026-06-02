import httpx
import asyncio
import json
import uuid
import time
from typing import List, Dict, Optional
from pathlib import Path
import random
from app.config import settings
import os

class ComfyUIClient:
    """Full ComfyUI API client for local instance."""
    
    def __init__(self):
        self.host = settings.COMFYUI_HOST
        self.client_id = str(uuid.uuid4())
    
    async def is_connected(self) -> bool:
        """Check if ComfyUI server is reachable."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.host}/system_stats")
                return resp.status_code == 200
        except:
            return False
    
    async def upload_image(self, image_path: str) -> str:
        """Upload an image to ComfyUI for use in workflows."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                with open(image_path, "rb") as f:
                    files = {"image": (Path(image_path).name, f, "image/png")}
                    data = {"type": "input", "overwrite": "true"}
                    resp = await client.post(f"{self.host}/upload/image", data=data, files=files)
                    result = resp.json()
                    return result.get("name", Path(image_path).name)
        except Exception as e:
            print(f"Image upload error: {e}")
            return Path(image_path).name
    
    async def queue_prompt(self, workflow: dict) -> Optional[str]:
        """Submit workflow to ComfyUI queue. Returns prompt_id."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                payload = {"prompt": workflow, "client_id": self.client_id}
                resp = await client.post(f"{self.host}/prompt", json=payload)
                result = resp.json()
                return result.get("prompt_id")
        except Exception as e:
            print(f"Queue prompt error: {e}")
            return None
    
    async def get_history(self, prompt_id: str) -> Optional[dict]:
        """Get execution history for a prompt."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{self.host}/history/{prompt_id}")
                return resp.json()
        except Exception as e:
            print(f"Get history error: {e}")
            return None
    
    async def get_image(self, filename: str, subfolder: str = "", folder_type: str = "output") -> Optional[bytes]:
        """Download generated image from ComfyUI."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                params = {"filename": filename, "subfolder": subfolder, "type": folder_type}
                resp = await client.get(f"{self.host}/view", params=params)
                if resp.status_code == 200:
                    return resp.content
            return None
        except Exception as e:
            print(f"Get image error: {e}")
            return None
    
    async def wait_for_completion(self, prompt_id: str, timeout: int = 300) -> Optional[dict]:
        """Poll history until prompt completes or timeout."""
        start_time = time.time()
        while time.time() - start_time < timeout:
            history = await self.get_history(prompt_id)
            if history and prompt_id in history:
                prompt_data = history[prompt_id]
                status = prompt_data.get("status", {})
                if status.get("completed"):
                    return prompt_data
                if status.get("status_str") == "error":
                    print(f"ComfyUI execution error: {prompt_data}")
                    return None
            await asyncio.sleep(1)
        print(f"ComfyUI timeout after {timeout}s")
        return None


class VisualsService:
    def __init__(self):
        self.pixabay_key = settings.PIXABAY_API_KEY
        self.comfyui = ComfyUIClient()
        self.workflows_dir = settings.WORKFLOWS_DIR
        self.lora_dir = settings.LORA_DIR
    
    def _load_workflow(self, filename: str) -> dict:
        """Load workflow JSON from file."""
        workflow_path = self.workflows_dir / filename
        with open(workflow_path, "r") as f:
            return json.load(f)
    
    def _inject_lora(self, workflow: dict, lora_name: str, strength: float = 0.8) -> dict:
        """Dynamically insert LoRA nodes into workflow if LoRA file exists."""
        if not lora_name:
            return workflow
        
        lora_path = self.lora_dir / lora_name
        if not lora_path.exists():
            print(f"LoRA not found: {lora_name}, using base model")
            return workflow
        
        # Find nodes to modify
        workflow = json.loads(json.dumps(workflow))  # Deep copy
        
        # Check if workflow already has LoraLoader nodes
        lora_nodes = {k: v for k, v in workflow.items() if v.get("class_type") == "LoraLoader"}
        
        if not lora_nodes:
            # Insert LoraLoader between UNETLoader and ModelSamplingAuraFlow
            # and between CLIPLoader and CLIPTextEncode
            
            # Find the UNETLoader output connection
            unet_loader_id = None
            clip_loader_id = None
            model_sampling_id = None
            clip_text_id = None
            
            for node_id, node in workflow.items():
                if node.get("class_type") == "UNETLoader":
                    unet_loader_id = node_id
                elif node.get("class_type") == "CLIPLoader":
                    clip_loader_id = node_id
                elif node.get("class_type") == "ModelSamplingAuraFlow":
                    model_sampling_id = node_id
                elif node.get("class_type") == "CLIPTextEncode":
                    if clip_text_id is None:
                        clip_text_id = node_id
            
            if unet_loader_id and model_sampling_id:
                # Create LoraLoader node
                lora_id = f"{unet_loader_id}_lora"
                workflow[lora_id] = {
                    "inputs": {
                        "lora_name": lora_name,
                        "strength_model": strength,
                        "strength_clip": strength,
                        "model": [unet_loader_id, 0],
                        "clip": [clip_loader_id, 0]
                    },
                    "class_type": "LoraLoader",
                    "_meta": {"title": f"Load LoRA: {lora_name}"}
                }
                
                # Redirect ModelSamplingAuraFlow input
                workflow[model_sampling_id]["inputs"]["model"] = [lora_id, 0]
                
                # Redirect CLIPTextEncode input
                if clip_text_id:
                    workflow[clip_text_id]["inputs"]["clip"] = [lora_id, 1]
        else:
            # Update existing LoraLoader
            for node_id, node in lora_nodes.items():
                node["inputs"]["lora_name"] = lora_name
                node["inputs"]["strength_model"] = strength
                node["inputs"]["strength_clip"] = strength
                node["_meta"]["title"] = f"Load LoRA: {lora_name}"
        
        return workflow
    
    async def generate_ai_image(self, prompt: str, width: int = 1080, height: int = 1920,
                                 style: str = "", lora_strength: float = 0.8,
                                 seed: int = None) -> Optional[str]:
        """Generate image using Z-Image Turbo with optional LoRA."""
        
        # Check ComfyUI connection
        if not await self.comfyui.is_connected():
            print("ComfyUI not connected")
            return None
        
        # Load base workflow
        workflow = self._load_workflow("image_gen_z_turbo.json")
        
        # Determine LoRA file from style
        lora_name = None
        if style and style != "none" and style != "custom":
            lora_name = settings.STYLE_LORAS.get(style.lower().replace(" ", "_"))
        
        # Inject LoRA if specified and exists
        if lora_name:
            workflow = self._inject_lora(workflow, lora_name, lora_strength)
        
        # Replace template variables
        workflow_str = json.dumps(workflow)
        workflow_str = workflow_str.replace("{{PROMPT}}", prompt)
        workflow_str = workflow_str.replace("{{WIDTH}}", str(width))
        workflow_str = workflow_str.replace("{{HEIGHT}}", str(height))
        workflow_str = workflow_str.replace("{{SEED}}", str(seed if seed is not None else random.randint(0, 2**32)))
        workflow = json.loads(workflow_str)
        
        # Queue prompt
        prompt_id = await self.comfyui.queue_prompt(workflow)
        if not prompt_id:
            return None
        
        # Wait for completion
        result = await self.comfyui.wait_for_completion(prompt_id, timeout=300)
        if not result:
            return None
        
        # Extract output image
        outputs = result.get("outputs", {})
        for node_id, node_output in outputs.items():
            if "images" in node_output:
                for image_data in node_output["images"]:
                    filename = image_data["filename"]
                    subfolder = image_data.get("subfolder", "")
                    
                    # Download image
                    image_bytes = await self.comfyui.get_image(filename, subfolder)
                    if image_bytes:
                        return image_bytes
        
        return None
    
    async def generate_ai_video(self, image_path: str, prompt: str = "", 
                                 seed: int = None) -> Optional[bytes]:
        """Generate video from image using LTX Video."""
        
        if not await self.comfyui.is_connected():
            print("ComfyUI not connected")
            return None
        
        # Upload image to ComfyUI
        image_name = await self.comfyui.upload_image(image_path)
        
        # Load workflow
        workflow = self._load_workflow("video_gen_ltx.json")
        
        # Replace template variables
        workflow_str = json.dumps(workflow)
        workflow_str = workflow_str.replace("{{INPUT_IMAGE}}", image_name)
        workflow_str = workflow_str.replace("{{PROMPT}}", prompt or "cinematic motion, smooth camera movement")
        workflow_str = workflow_str.replace("{{SEED}}", str(seed if seed is not None else random.randint(0, 2**32)))
        workflow = json.loads(workflow_str)
        
        # Queue prompt
        prompt_id = await self.comfyui.queue_prompt(workflow)
        if not prompt_id:
            return None
        
        # Wait for completion (video takes longer)
        result = await self.comfyui.wait_for_completion(prompt_id, timeout=600)
        if not result:
            return None
        
        # Extract output video
        outputs = result.get("outputs", {})
        for node_id, node_output in outputs.items():
            if "gifs" in node_output or "videos" in node_output:
                items = node_output.get("gifs", []) or node_output.get("videos", [])
                for item_data in items:
                    filename = item_data["filename"]
                    subfolder = item_data.get("subfolder", "")
                    
                    # Download video
                    video_bytes = await self.comfyui.get_image(filename, subfolder)
                    if video_bytes:
                        return video_bytes
        
        return None
    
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
            "orientation": "vertical"
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(url, params=params)
                data = resp.json()
                hits = data.get("hits", [])
                results = []
                for hit in hits:
                    videos = hit.get("videos", {})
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
        """Search Pixabay for free stock images."""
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
    
    async def find_or_generate_visuals(self, scenes: List[Dict], visual_type: str = "stock_footage",
                                       project_dir: Path = None, style: str = "", 
                                       lora_strength: float = 0.8) -> List[Dict]:
        """For each scene, find stock footage or generate AI visuals."""
        assets = []
        if project_dir is None:
            project_dir = settings.PROJECTS_DIR / "temp"
            project_dir.mkdir(parents=True, exist_ok=True)
        
        for i, scene in enumerate(scenes):
            desc = scene.get("visual_description", scene.get("narration_text", ""))
            duration = scene.get("duration_seconds", 8)
            
            if visual_type == "stock_footage":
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
                # Generate image with ComfyUI
                img_filename = f"scene_{i+1:02d}_ai.png"
                img_path = project_dir / img_filename
                
                image_bytes = await self.generate_ai_image(
                    prompt=desc,
                    width=1080,
                    height=1920,
                    style=style,
                    lora_strength=lora_strength
                )
                
                if image_bytes:
                    img_path.write_bytes(image_bytes)
                    assets.append({
                        "scene_index": i,
                        "type": "image",
                        "source": "comfyui",
                        "source_url": "",
                        "local_path": str(img_path),
                        "description": desc
                    })
                    continue
            
            # Fallback
            assets.append({
                "scene_index": i,
                "type": "placeholder",
                "source": "none",
                "source_url": "",
                "local_path": "",
                "description": desc
            })
        
        return assets
    
    def get_available_loras(self) -> List[str]:
        """List available LoRA files."""
        if not self.lora_dir.exists():
            return []
        return [f.stem for f in self.lora_dir.glob("*.safetensors")]
    
    def get_available_styles(self) -> List[Dict]:
        """Get styles with availability status."""
        available_loras = set(self.get_available_loras())
        styles = []
        for style_key, lora_file in settings.STYLE_LORAS.items():
            styles.append({
                "id": style_key,
                "name": style_key.replace("_", " ").title(),
                "lora_file": lora_file,
                "available": lora_file.replace(".safetensors", "") in available_loras or lora_file in available_loras
            })
        return styles

visuals_service = VisualsService()
