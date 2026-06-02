import asyncio
import edge_tts
from pathlib import Path
from typing import List, Dict
from app.config import settings
import subprocess

class AudioService:
    def __init__(self):
        self.voices_cache = None
    
    async def list_voices(self) -> List[Dict]:
        """List all available Edge-TTS voices."""
        if self.voices_cache is None:
            voices = await edge_tts.list_voices()
            self.voices_cache = voices
        return self.voices_cache
    
    async def generate_voiceover(self, text: str, voice_id: str, output_path: Path,
                                  rate: str = "+0%", pitch: str = "+0Hz") -> bool:
        """Generate voiceover using Edge-TTS."""
        try:
            communicate = edge_tts.Communicate(text, voice_id, rate=rate, pitch=pitch)
            await communicate.save(str(output_path))
            return True
        except Exception as e:
            print(f"TTS error: {e}")
            return False
    
    async def generate_scene_voiceovers(self, scenes: List[Dict], voice_id: str,
                                        project_dir: Path) -> List[Dict]:
        """Generate voiceover for each scene and return audio assets."""
        audio_assets = []
        
        for i, scene in enumerate(scenes):
            text = scene.get("narration_text", "")
            if not text:
                continue
            
            output_path = project_dir / f"voice_{i+1:02d}.mp3"
            success = await self.generate_voiceover(text, voice_id, output_path)
            
            if success:
                audio_assets.append({
                    "scene_index": i,
                    "type": "audio",
                    "source": "edge_tts",
                    "local_path": str(output_path),
                    "text": text,
                    "voice_id": voice_id
                })
        
        return audio_assets
    
    async def get_background_music(self, genre: str = "ambient", output_path: Path = None) -> str:
        """Download background music from Pixabay or use placeholder."""
        # For MVP, we'll use a simple approach:
        # If user has Pixabay key, search music. Otherwise return None.
        # In a full implementation, this would cache music tracks.
        
        # For now, return a path to a default silent/ambient track or None
        # The video service can skip music if not found
        if output_path and output_path.exists():
            return str(output_path)
        return None
    
    async def mix_audio(self, voiceover_path: Path, music_path: Path, 
                        output_path: Path, music_volume: float = 0.15,
                        voice_volume: float = 1.0) -> bool:
        """Mix voiceover with background music using ffmpeg."""
        try:
            cmd = [
                "ffmpeg", "-y",
                "-i", str(voiceover_path),
                "-i", str(music_path),
                "-filter_complex",
                f"[0:a]volume={voice_volume}[v];[1:a]volume={music_volume}[m];[v][m]amix=inputs=2:duration=first:dropout_transition=2[out]",
                "-map", "[out]",
                "-c:a", "libmp3lame", "-q:a", "4",
                str(output_path)
            ]
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            return True
        except Exception as e:
            print(f"Audio mixing error: {e}")
            # Fallback: just copy voiceover
            try:
                import shutil
                shutil.copy(voiceover_path, output_path)
                return True
            except:
                return False

audio_service = AudioService()
