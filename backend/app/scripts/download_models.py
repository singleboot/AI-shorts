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

# Create directories
for d in [CHECKPOINTS_DIR, VAE_DIR, LORA_DIR]:
    d.mkdir(parents=True, exist_ok=True)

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
    
    return 0  # Unknown / CPU only

def download_file(url: str, dest: Path, desc: str = ""):
    """Download a file with progress."""
    print(f"Downloading {desc or dest.name}...")
    print(f"  From: {url}")
    print(f"  To: {dest}")
    
    try:
        urllib.request.urlretrieve(url, dest)
        print(f"  ✅ Done ({dest.stat().st_size / (1024**2):.1f} MB)")
        return True
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False

def download_from_hf(repo_id: str, filename: str, dest: Path, subfolder: str = ""):
    """Download from HuggingFace hub."""
    if subfolder:
        url = f"https://huggingface.co/{repo_id}/resolve/main/{subfolder}/{filename}"
    else:
        url = f"https://huggingface.co/{repo_id}/resolve/main/{filename}"
    return download_file(url, dest, f"{repo_id}/{filename}")

def main():
    print("=" * 60)
    print("AI Shorts Creator - Model Downloader")
    print("=" * 60)
    
    vram = get_vram_gb()
    print(f"\nDetected GPU VRAM: {vram:.1f} GB")
    
    # Determine model tier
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
    
    print(f"\nModel directories:")
    print(f"  Checkpoints: {CHECKPOINTS_DIR}")
    print(f"  VAE: {VAE_DIR}")
    print(f"  LoRAs: {LORA_DIR}")
    
    # === DOWNLOAD CHECKPOINTS ===
    print("\n" + "=" * 60)
    print("DOWNLOADING CHECKPOINTS")
    print("=" * 60)
    
    # Z-Image Turbo (always download - primary model)
    z_image_path = CHECKPOINTS_DIR / "z_image_turbo_bf16.safetensors"
    if not z_image_path.exists():
        print("\n1. Z-Image Turbo (BF16)")
        # Note: This is a placeholder URL - user needs to provide actual model location
        # or we download from their specified source
        print("   ⚠️  Z-Image Turbo model needs to be placed manually at:")
        print(f"      {z_image_path}")
        print("   Please download from your source and place it there.")
    else:
        print(f"\n1. Z-Image Turbo ✅ (already exists)")
    
    # LTX Video model
    ltx_path = CHECKPOINTS_DIR / "ltx-video-2b-v2.3.safetensors"
    if not ltx_path.exists():
        print("\n2. LTX Video 2.3")
        # Download from Lightricks HuggingFace
        success = download_from_hf(
            "Lightricks/LTX-Video",
            "ltx-video-2b-v2.3.safetensors",
            ltx_path
        )
        if not success:
            print("   ⚠️  Failed to download LTX Video. Please download manually from:")
            print("      https://huggingface.co/Lightricks/LTX-Video")
    else:
        print(f"\n2. LTX Video 2.3 ✅ (already exists)")
    
    # === DOWNLOAD VAE ===
    print("\n" + "=" * 60)
    print("DOWNLOADING VAE")
    print("=" * 60)
    
    vae_path = VAE_DIR / "ae.safetensors"
    if not vae_path.exists():
        print("\n1. Autoencoder (ae.safetensors)")
        # For Z-Image Turbo, this might be bundled or need separate download
        print("   ⚠️  VAE 'ae.safetensors' needs to be placed manually at:")
        print(f"      {vae_path}")
        print("   This is typically bundled with the Z-Image Turbo model.")
    else:
        print(f"\n1. Autoencoder ✅ (already exists)")
    
    # === DOWNLOAD LoRAs ===
    print("\n" + "=" * 60)
    print("DOWNLOADING STYLE LoRAs")
    print("=" * 60)
    
    # Popular style LoRAs from CivitAI / HuggingFace
    # Note: These are example URLs - in production, we'd use actual download links
    loras_to_download = {
        "Studio_Ghibli.safetensors": None,  # User needs to provide
        "Cinematic.safetensors": None,
        "Anime.safetensors": None,
        "Realistic.safetensors": None,
        "Cyberpunk.safetensors": None,
        "Comic.safetensors": None,
        "Horror.safetensors": None,
        "Documentary.safetensors": None,
    }
    
    print("\nLoRAs are user-provided style files.")
    print("Please place your .safetensors LoRA files in:")
    print(f"  {LORA_DIR}")
    print("\nExpected LoRA files:")
    for name in loras_to_download.keys():
        path = LORA_DIR / name
        status = "✅" if path.exists() else "❌ (missing)"
        print(f"  {status} {name}")
    
    # === SUMMARY ===
    print("\n" + "=" * 60)
    print("DOWNLOAD SUMMARY")
    print("=" * 60)
    
    all_good = True
    
    if not z_image_path.exists():
        print("❌ Z-Image Turbo: MISSING")
        all_good = False
    else:
        print("✅ Z-Image Turbo")
    
    if not ltx_path.exists():
        print("❌ LTX Video: MISSING")
        all_good = False
    else:
        print("✅ LTX Video")
    
    if not vae_path.exists():
        print("❌ VAE (ae.safetensors): MISSING")
        all_good = False
    else:
        print("✅ VAE")
    
    lora_count = len(list(LORA_DIR.glob("*.safetensors")))
    print(f"📦 LoRAs: {lora_count} found")
    
    if all_good:
        print("\n✅ All essential models ready!")
    else:
        print("\n⚠️  Some models are missing. Please download them manually.")
    
    # Save manifest
    manifest = {
        "tier": tier,
        "vram_gb": round(vram, 1),
        "models": {
            "z_image_turbo": str(z_image_path),
            "ltx_video": str(ltx_path),
            "vae": str(vae_path),
        },
        "loras": [str(f) for f in LORA_DIR.glob("*.safetensors")],
        "checkpoints_dir": str(CHECKPOINTS_DIR),
        "vae_dir": str(VAE_DIR),
        "lora_dir": str(LORA_DIR),
    }
    
    manifest_path = MODELS_DIR / ".manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\nManifest saved to: {manifest_path}")
    print("Done!")
    
    return 0 if all_good else 1

if __name__ == "__main__":
    sys.exit(main())
