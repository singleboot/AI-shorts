import os
import subprocess
from pathlib import Path
from typing import List, Dict
from app.config import settings
import moviepy
import random

class VideoService:
    def __init__(self):
        self.width = settings.DEFAULT_WIDTH
        self.height = settings.DEFAULT_HEIGHT
        self.fps = settings.DEFAULT_FPS
    
    def assemble_video(self, visual_assets: List[Dict], audio_assets: List[Dict],
                       caption_settings: Dict, output_path: Path,
                       scenes: List[Dict] = None, total_duration: int = 45) -> bool:
        """Assemble final video from visuals, audio, and captions."""
        try:
            clips = []
            
            # Calculate duration per scene
            if scenes:
                scene_durations = [s.get("duration_seconds", 8) for s in scenes]
            else:
                scene_durations = [total_duration // max(len(visual_assets), 1)] * len(visual_assets)
            
            # Build visual clips
            for i, asset in enumerate(visual_assets):
                local_path = asset.get("local_path", "")
                duration = scene_durations[i] if i < len(scene_durations) else 5
                
                if not local_path or not Path(local_path).exists():
                    # Placeholder: colored background
                    clip = moviepy.ColorClip(size=(self.width, self.height), 
                                   color=(random.randint(20,40), random.randint(20,40), random.randint(40,80)),
                                   duration=duration)
                elif local_path.endswith((".mp4", ".mov", ".webm")):
                    try:
                        clip = moviepy.VideoFileClip(local_path)
                        # Resize to 9:16
                        clip = self._resize_to_vertical(clip)
                        clip = clip.with_duration(duration)
                    except:
                        clip = moviepy.ColorClip(size=(self.width, self.height), color=(20,20,40), duration=duration)
                elif local_path.endswith((".jpg", ".jpeg", ".png", ".webp")):
                    try:
                        clip = moviepy.ImageClip(local_path)
                        clip = self._resize_to_vertical(clip)
                        clip = clip.with_duration(duration)
                    except:
                        clip = moviepy.ColorClip(size=(self.width, self.height), color=(20,20,40), duration=duration)
                else:
                    clip = moviepy.ColorClip(size=(self.width, self.height), color=(20,20,40), duration=duration)
                
                # Add fade transition
                if len(clips) > 0:
                    clip = clip.with_effects([moviepy.vfx.FadeIn(0.5)])
                clips.append(clip)
            
            # Concatenate visual clips
            if not clips:
                return False
            
            video = moviepy.concatenate_videoclips(clips, method="compose")
            
            # Add captions if we have scenes and audio
            if scenes and audio_assets:
                video = self._add_captions(video, scenes, audio_assets, caption_settings)
            
            # Add audio
            final_audio = None
            if audio_assets:
                audio_clips = []
                current_time = 0
                for i, aa in enumerate(audio_assets):
                    apath = aa.get("local_path", "")
                    if apath and Path(apath).exists():
                        try:
                            aud = moviepy.AudioFileClip(apath)
                            dur = scene_durations[i] if i < len(scene_durations) else aud.duration
                            aud = aud.with_start(current_time).with_duration(dur)
                            audio_clips.append(aud)
                            current_time += dur
                        except:
                            pass
                
                if audio_clips:
                    final_audio = moviepy.concatenate_audioclips(audio_clips)
            
            if final_audio:
                video = video.with_audio(final_audio)
            
            # Write final video
            video.write_videofile(
                str(output_path),
                fps=self.fps,
                codec="libx264",
                audio_codec="aac",
                threads=4,
                preset="fast"
            )
            
            # Clean up
            video.close()
            for c in clips:
                c.close()
            
            return True
            
        except Exception as e:
            print(f"Video assembly error: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _resize_to_vertical(self, clip):
        """Resize any clip to 1080x1920 (9:16) using cover strategy."""
        target_ratio = self.width / self.height
        current_ratio = clip.w / clip.h
        
        if current_ratio > target_ratio:
            # Too wide, crop width
            new_w = int(clip.h * target_ratio)
            crop = moviepy.vfx.Crop(x_center=clip.w/2, y_center=clip.h/2, width=new_w, height=clip.h)
            clip = clip.with_effects([crop])
        else:
            # Too tall, crop height
            new_h = int(clip.w / target_ratio)
            crop = moviepy.vfx.Crop(x_center=clip.w/2, y_center=clip.h/2, width=clip.w, height=new_h)
            clip = clip.with_effects([crop])
        
        resize = moviepy.vfx.Resize(width=self.width, height=self.height)
        return clip.with_effects([resize])
    
    def _add_captions(self, video, scenes, audio_assets, caption_settings):
        """Add styled captions to video."""
        style = caption_settings.get("style", "standard")
        font = caption_settings.get("font", "Arial-Bold")
        font_size = caption_settings.get("font_size", 48)
        color = caption_settings.get("color", "#FFFFFF")
        stroke_color = caption_settings.get("stroke_color", "#000000")
        stroke_width = caption_settings.get("stroke_width", 3)
        
        caption_clips = []
        current_time = 0
        
        for i, scene in enumerate(scenes):
            text = scene.get("narration_text", "")
            duration = scene.get("duration_seconds", 8)
            
            if not text:
                current_time += duration
                continue
            
            # Word-by-word or line animation
            words = text.split()
            if len(words) > 0 and caption_settings.get("animation") == "word_by_word":
                word_duration = duration / len(words)
                for j, word in enumerate(words):
                    txt_clip = moviepy.TextClip(
                        text=word,
                        font_size=font_size,
                        font=font,
                        color=color,
                        stroke_color=stroke_color,
                        stroke_width=stroke_width,
                        size=(self.width - 100, None),
                        method="caption",
                        text_align="center"
                    ).with_start(current_time + j * word_duration).with_duration(word_duration)
                    txt_clip = txt_clip.with_position(("center", self.height - 200))
                    caption_clips.append(txt_clip)
            else:
                # Full line caption
                txt_clip = moviepy.TextClip(
                    text=text,
                    font_size=font_size,
                    font=font,
                    color=color,
                    stroke_color=stroke_color,
                    stroke_width=stroke_width,
                    size=(self.width - 100, None),
                    method="caption",
                    text_align="center"
                ).with_start(current_time).with_duration(duration)
                txt_clip = txt_clip.with_position(("center", self.height - 200))
                caption_clips.append(txt_clip)
            
            current_time += duration
        
        return moviepy.CompositeVideoClip([video] + caption_clips)
    
    def create_thumbnail(self, video_path: Path, output_path: Path, text: str = "") -> bool:
        """Create a thumbnail from the first frame of the video."""
        try:
            clip = moviepy.VideoFileClip(str(video_path))
            frame = clip.get_frame(0.5)  # 0.5 seconds in
            from PIL import Image
            img = Image.fromarray(frame)
            img.save(str(output_path))
            clip.close()
            return True
        except Exception as e:
            print(f"Thumbnail error: {e}")
            return False

video_service = VideoService()
