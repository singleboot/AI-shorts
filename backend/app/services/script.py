import json
from typing import List, Dict
from app.config import settings
from app.services.research import research_service

class ScriptService:
    def __init__(self):
        self.ollama_host = settings.OLLAMA_HOST
        self.model = settings.OLLAMA_MODEL
    
    async def generate_script(self, topic: str, category: str, context: str, 
                              duration: int = 45, style: str = "engaging") -> Dict:
        """Generate a full script with scenes using Ollama."""
        
        system_prompt = f"""You are an expert YouTube Shorts scriptwriter. You create scripts that are:
- Highly engaging and hook viewers in the first 3 seconds
- Factually accurate based on provided research
- Optimized for 30-60 second videos
- Split into visual scenes for easy video production
- Written in a conversational, energetic tone"""
        
        prompt = f"""Write a YouTube Shorts script about: {topic}
Category: {category}
Target Duration: {duration} seconds
Style: {style}

Research Context:
{context}

Requirements:
1. Start with an attention-grabbing HOOK (first 3 seconds)
2. Include 4-6 scenes, each 5-10 seconds
3. Each scene must have: scene_number, visual_description (detailed, for finding stock footage or AI generation), narration_text (what the voiceover says), duration_seconds
4. Total narration should take approximately {duration} seconds when read aloud
5. End with a strong call-to-action (like, subscribe, comment)
6. Also generate: a catchy title (max 60 chars), 10 relevant hashtags, a 2-sentence description

Respond ONLY in valid JSON format like this:
{{
  "title": "...",
  "description": "...",
  "hashtags": ["#tag1", "#tag2", ...],
  "hook": "...",
  "scenes": [
    {{"scene_number": 1, "visual_description": "...", "narration_text": "...", "duration_seconds": 8}},
    ...
  ],
  "call_to_action": "..."
}}"""
        
        response = await research_service._ollama_generate(prompt, system_prompt)
        
        # Try to parse JSON from response
        try:
            # Sometimes LLM wraps in markdown code blocks
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
            
            script_data = json.loads(response)
            return script_data
        except json.JSONDecodeError:
            # Fallback: return raw text structured manually
            return self._fallback_parse_script(response, topic)
    
    async def split_script_into_scenes(self, script_text: str) -> List[Dict]:
        """Split an existing script into scenes."""
        prompt = f"""Split the following script into 4-6 visual scenes.
For each scene, provide:
- visual_description: detailed description for finding stock footage
- narration_text: the voiceover text for that scene
- duration_seconds: estimated time

Script:
{script_text}

Respond in JSON array format."""
        
        response = await research_service._ollama_generate(prompt)
        try:
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
            return json.loads(response)
        except:
            return [{"scene_number": 1, "visual_description": script_text, "narration_text": script_text, "duration_seconds": 45}]
    
    async def generate_seo_metadata(self, topic: str, category: str, script_content: str) -> Dict:
        """Generate YouTube SEO metadata."""
        prompt = f"""Generate SEO-optimized YouTube metadata for this Shorts video:
Topic: {topic}
Category: {category}
Script: {script_content[:2000]}

Create:
1. Title: catchy, includes keywords, under 60 characters
2. Description: 2-3 sentences with keywords and call-to-action
3. Tags: 15 relevant tags (comma separated)
4. Hashtags: 10 trending hashtags

Respond in JSON format with keys: title, description, tags, hashtags"""
        
        response = await research_service._ollama_generate(prompt)
        try:
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
            return json.loads(response)
        except:
            return {
                "title": f"Amazing Facts About {topic}",
                "description": f"Discover amazing facts about {topic}. Like and subscribe for more!",
                "tags": topic.split() + [category, "shorts", "facts"],
                "hashtags": ["#shorts", "#facts", f"#{category}", "#viral", "#trending"]
            }
    
    def _fallback_parse_script(self, text: str, topic: str) -> Dict:
        """Fallback if JSON parsing fails."""
        lines = text.strip().split('\n')
        return {
            "title": topic,
            "description": f"Learn about {topic} in this amazing short video!",
            "hashtags": ["#shorts", f"#{topic.replace(' ', '')}", "#facts"],
            "hook": lines[0] if lines else topic,
            "scenes": [
                {"scene_number": 1, "visual_description": topic, "narration_text": text, "duration_seconds": 45}
            ],
            "call_to_action": "Like and subscribe for more!"
        }

script_service = ScriptService()
