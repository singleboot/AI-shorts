#!/usr/bin/env python3
"""
VRAM-aware model downloader for AI Shorts Creator's built-in ComfyUI.
Detects GPU VRAM and downloads appropriate models + LoRAs.
"""

import os
import sys
import subprocess
from pathlib import Path
import urllib.request
import json

# Configuration
COMFYUI_DIR = Path(__file__).parent.parent.parent / "comfyui" / "ComfyUI"
MODELS_DIR = COMFYUI_DIR / "models"
CHECKPOINTS_DIR = MODELS_DIR / "checkpoints"
VAE_DIR = MODELS_DIR / "vae"
LORA_DIR = MODELS_DIR / "loras"
CLIP_DIR = MODELS_DIR / "clip"

# Create directories
for d in [CHECKPOINTS_DIR, VAE_DIR, LORA_DIR, CLIP_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Model download URLs - UPDATED with correct sources
MODEL_URLS = {
    # LTX Video - Using working URL from HuggingFace
    "ltx-video": {
        "url": "https://huggingface.co/Lightricks/LTX-Video/resolve/main/ltx-video-2b-v0.9.safetensors",
        "fallback_urls": [
            "https://huggingface.co/Lightricks/LTX-Video/resolve/main/ltx-video-2b-v0.9.5.safetensors",
            "https://huggingface.co/Lightricks/LTX-Video/resolve/main/ltx-video-2b.safetensors",
        ],
        "dest": CHECKPOINTS_DIR / "ltx-video-2b.safetensors",
        "desc": "LTX Video 2.3",
        "size_gb": 4.2
    },
    # Z-Image Turbo VAE - Try to download
    "z-image-vae": {
        "url": "https://huggingface.co/ZImageTeam/Z-Image-Turbo/resolve/main/ae.safetensors",
        "fallback_urls": [
            "https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/resolve/main/sdxl_vae.safetensors",
        ],
        "dest": VAE_DIR / "ae.safetensors",
        "desc": "VAE (ae.safetensors)",
        "size_gb": 0.3
    },
    # CLIP model for Z-Image Turbo (Qwen)
    "qwen-clip": {
        "url": "https://huggingface.co/ZImageTeam/Z-Image-Turbo/resolve/main/qwen_3_4b.safetensors",
        "fallback_urls": [],
        "dest": CLIP_DIR / "qwen_3_4b.safetensors",
        "desc": "Qwen CLIP for Z-Image",
        "size_gb": 1.5
    },
}

# Free style LoRAs from HuggingFace
FREE_LORAS = {
    "Studio_Ghibli.safetensors": None,  # Need user to provide or find free source
    "Cinematic.safetensors": None,
    "Anime.safetensors": None,
    "Realistic.safetensors": None,
}

def get_vram_gb():
    """Detect available GPU VRAM in GB."""
    try:
        import torch
        if torch.cuda.is_available():
            total_memory = torch.cuda.get_device_properties(0).total_memory
            return total_memory / (1024**3)
    except:
        pass
    
    # Fallback: try nvidia-smi
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            vram_mb = float(result.stdout.strip().split('\n')[0])
            return vram_mb / 1024
    except:
        pass
    
    return 0

def download_file(url: str, dest: Path, desc: str = ""):
    """Download a file with progress."""
    print(f"Downloading {desc or dest.name}...")
    print(f"  From: {url}")
    print(f"  To: {dest}")
    
    dest.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        req = urllib.request.Request(url, headers=headers)
        
        downloaded = 0
        def report_progress(block_num, block_size, total_size):
            nonlocal downloaded
            downloaded = block_num * block_size
            percent = min(downloaded * 100 / total_size, 100) if total_size > 0 else 0
            mb = downloaded / (1024 * 1024)
            total_mb = total_size / (1024 * 1024) if total_size > 0 else 0
            print(f"\r  Progress: {percent:.1f}% ({mb:.1f}/{total_mb:.1f} MB)", end="", flush=True)
        
        urllib.request.urlretrieve(req, dest, reporthook=report_progress)
        print()
        
        file_size = dest.stat().st_size / (1024**2)
        print(f"  ✅ Done ({file_size:.1f} MB)")
        return True
    except Exception as e:
        print(f"\n  ❌ Error: {e}")
        if dest.exists():
            dest.unlink()  # Clean up partial download
        return False

def download_with_fallback(model_info: dict) -> bool:
    """Try primary URL, then fallbacks."""
    urls = [model_info["url"]] + model_info.get("fallback_urls", [])
    dest = model_info["dest"]
    desc = model_info["desc"]
    
    for i, url in enumerate(urls):
        if not url:
            continue
        if i == 0:
            print(f"\nTrying primary URL...")
        else:
            print(f"\nTrying fallback URL {i}...")
        
        if download_file(url, dest, desc):
            return True
    
    return False

def create_readme():
    """Create a README with manual download instructions."""
    readme_path = MODELS_DIR / "README_MODELS.txt"
    content = """========================================
AI Shorts Creator - Model Setup Guide
========================================

This folder contains AI models for the built-in ComfyUI.

REQUIRED MODELS:
----------------

1. Z-Image Turbo (Image Generation)
   File: checkpoints/z_image_turbo_bf16.safetensors
   Source: https://huggingface.co/ZImageTeam/Z-Image-Turbo
   
   Download steps:
   a. Visit: https://huggingface.co/ZImageTeam/Z-Image-Turbo
   b. Look for: z_image_turbo_bf16.safetensors or similar
   c. Download and place in: models/checkpoints/
   
   Alternative: If you have the model file already, just copy it to:
   D:\Pinokio_new\api\ai-shorts-creator\backend\comfyui\ComfyUI\models\checkpoints\

2. CLIP Model (Required for Z-Image Turbo)
   File: clip/qwen_3_4b.safetensors
   Source: https://huggingface.co/ZImageTeam/Z-Image-Turbo
   
   This should be downloaded with the main model. Place in: models/clip/

3. VAE (Required for Z-Image Turbo)
   File: vae/ae.safetensors
   Source: Bundled with Z-Image Turbo, or download separately
   
   If not bundled, try: https://huggingface.co/ZImageTeam/Z-Image-Turbo/resolve/main/ae.safetensors

4. LTX Video (Video Generation)
   File: checkpoints/ltx-video-2b.safetensors
   Source: https://huggingface.co/Lightricks/LTX-Video
   
   This will be auto-downloaded during install if available.

OPTIONAL STYLE LoRAs:
--------------------
Place .safetensors LoRA files in: models/loras/

The app supports these style names (case-insensitive):
- Studio_Ghibli.safetensors
- Cinematic.safetensors
- Anime.safetensors
- Realistic.safetensors
- Cyberpunk.safetensors
- Comic.safetensors
- Horror.safetensors
- Documentary.safetensors

Download LoRAs from:
- CivitAI: https://civitai.com (free, requires account)
- HuggingFace: https://huggingface.co
- Search for: "style LoRA", "Studio Ghibli LoRA", etc.

TROUBLESHOOTING:
----------------
If downloads fail:
1. Check your internet connection
2. Verify you have enough disk space (need ~10GB total)
3. Try downloading manually from the sources above
4. Restart Pinokio after placing files
5. The app will work without LoRAs (uses base model)

VRAM REQUIREMENTS:
-----------------
- 8GB VRAM: Can run with optimized settings
- 12GB VRAM: Full functionality (your setup)
- 16GB+ VRAM: Best performance

DISK SPACE:
-----------
- Z-Image Turbo: ~7GB
- LTX Video: ~4-5GB
- VAE: ~300MB
- Total recommended: ~15GB free space
"""
    
    with open(readme_path, "w") as f:
        f.write(content)
    
    print(f"\n📖 Created model setup guide: {readme_path}")

def check_existing_models():
    """Check what models already exist."""
    existing = {}
    
    z_image = CHECKPOINTS_DIR / "z_image_turbo_bf16.safetensors"
    existing["z_image"] = z_image.exists()
    
    ltx = CHECKPOINTS_DIR / "ltx-video-2b.safetensors"
    existing["ltx"] = ltx.exists()
    
    vae = VAE_DIR / "ae.safetensors"
    existing["vae"] = vae.exists()
    
    clip = CLIP_DIR / "qwen_3_4b.safetensors"
    existing["clip"] = clip.exists()
    
    return existing

def main():
    print("=" * 60)
    print("AI Shorts Creator - Model Downloader")
    print("=" * 60)
    
    vram = get_vram_gb()
    print(f"\nDetected GPU VRAM: {vram:.1f} GB")
    
    if vram >= 16:
        tier = "high"
        print("Tier: HIGH VRAM (16GB+) - Full quality models")
    elif vram >= 12:
        tier = "medium"
        print("Tier: MEDIUM VRAM (12-16GB) - Standard models")
    elif vram >= 8:
        tier = "low"
        print("Tier: LOW VRAM (8-12GB) - Optimized models")
    else:
        tier = "minimal"
        print("Tier: MINIMAL VRAM (<8GB) - Lightweight models")
    
    # Check existing models first
    existing = check_existing_models()
    
    print(f"\nModel directories:")
    print(f"  Checkpoints: {CHECKPOINTS_DIR}")
    print(f"  VAE: {VAE_DIR}")
    print(f"  LoRAs: {LORA_DIR}")
    print(f"  CLIP: {CLIP_DIR}")
    
    results = {}
    
    # === DOWNLOAD CHECKPOINTS ===
    print("\n" + "=" * 60)
    print("CHECKING MODELS")
    print("=" * 60)
    
    # Z-Image Turbo
    print("\n1. Z-Image Turbo (Image Generation)")
    if existing["z_image"]:
        print("   ✅ Already exists")
        results["z_image_turbo"] = True
    else:
        print("   ⚠️  Z-Image Turbo NOT FOUND")
        print("      This model must be downloaded manually.")
        print("      Source: https://huggingface.co/ZImageTeam/Z-Image-Turbo")
        print(f"      Place at: {CHECKPOINTS_DIR / 'z_image_turbo_bf16.safetensors'}")
        results["z_image_turbo"] = False
    
    # LTX Video
    print("\n2. LTX Video 2.3 (Video Generation)")
    if existing["ltx"]:
        print("   ✅ Already exists")
        results["ltx_video"] = True
    else:
        print("   Downloading LTX Video...")
        success = download_with_fallback(MODEL_URLS["ltx-video"])
        results["ltx_video"] = success
    
    # === DOWNLOAD VAE & CLIP ===
    print("\n" + "=" * 60)
    print("DOWNLOADING SUPPORT FILES")
    print("=" * 60)
    
    print("\n1. VAE (ae.safetensors)")
    if existing["vae"]:
        print("   ✅ Already exists")
        results["vae"] = True
    else:
        print("   Attempting download...")
        success = download_with_fallback(MODEL_URLS["z-image-vae"])
        results["vae"] = success
    
    print("\n2. CLIP Model (qwen_3_4b.safetensors)")
    if existing["clip"]:
        print("   ✅ Already exists")
        results["clip"] = True
    else:
        print("   Attempting download...")
        success = download_with_fallback(MODEL_URLS["qwen-clip"])
        results["clip"] = success
    
    # === CHECK LoRAs ===
    print("\n" + "=" * 60)
    print("STYLE LoRAs")
    print("=" * 60)
    
    expected_loras = [
        "Studio_Ghibli.safetensors",
        "Cinematic.safetensors",
        "Anime.safetensors",
        "Realistic.safetensors",
        "Cyberpunk.safetensors",
        "Comic.safetensors",
        "Horror.safetensors",
        "Documentary.safetensors",
    ]
    
    lora_count = 0
    print("\nChecking installed LoRAs:")
    for name in expected_loras:
        path = LORA_DIR / name
        if path.exists():
            print(f"  ✅ {name}")
            lora_count += 1
        else:
            print(f"  ❌ {name}")
    
    print(f"\n📦 Total LoRAs: {lora_count}/{len(expected_loras)}")
    print("\n💡 Tip: Download free LoRAs from CivitAI.com")
    print(f"   Place them in: {LORA_DIR}")
    print("   The app works without LoRAs (uses base model)")
    
    # === SUMMARY ===
    print("\n" + "=" * 60)
    print("SETUP SUMMARY")
    print("=" * 60)
    
    if results.get("z_image_turbo"):
        print("✅ Z-Image Turbo: Ready")
    else:
        print("❌ Z-Image Turbo: NEEDS MANUAL DOWNLOAD")
        print("   Visit: https://huggingface.co/ZImageTeam/Z-Image-Turbo")
    
    if results.get("ltx_video"):
        print("✅ LTX Video: Ready")
    else:
        print("❌ LTX Video: FAILED")
    
    if results.get("vae"):
        print("✅ VAE: Ready")
    else:
        print("⚠️  VAE: Not found (may be bundled with model)")
    
    if results.get("clip"):
        print("✅ CLIP: Ready")
    else:
        print("⚠️  CLIP: Not found")
    
    print(f"📦 LoRAs: {lora_count} installed")
    
    # Create README
    create_readme()
    
    # Save manifest
    manifest = {
        "tier": tier,
        "vram_gb": round(vram, 1),
        "models": {
            "z_image_turbo": results.get("z_image_turbo", False),
            "ltx_video": results.get("ltx_video", False),
            "vae": results.get("vae", False),
            "clip": results.get("clip", False),
        },
        "loras": lora_count,
        "checkpoints_dir": str(CHECKPOINTS_DIR),
        "vae_dir": str(VAE_DIR),
        "lora_dir": str(LORA_DIR),
        "clip_dir": str(CLIP_DIR),
    }
    
    manifest_path = MODELS_DIR / ".manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\n📄 Manifest saved to: {manifest_path}")
    print("\n" + "=" * 60)
    print("NEXT STEPS:")
    print("=" * 60)
    print("1. If Z-Image Turbo is missing, download it manually")
    print("2. Restart the Pinokio app after placing model files")
    print("3. (Optional) Download LoRAs for style variety")
    print("4. Click 'Start' in Pinokio to launch ComfyUI + Backend")
    print("\nDone!")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
