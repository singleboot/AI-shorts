module.exports = {
  requires: {
    bundle: "ai"
  },
  run: [
    {
      method: "shell.run",
      params: {
        message: [
          "python -m venv backend/venv"
        ],
        path: "."
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "pip install -r backend/requirements.txt"
        ],
        venv: "backend/venv",
        path: "."
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "git clone https://github.com/comfyanonymous/ComfyUI.git backend/comfyui/ComfyUI"
        ],
        path: "."
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "pip install -r backend/comfyui/ComfyUI/requirements.txt"
        ],
        venv: "backend/venv",
        path: "."
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "git clone https://github.com/ltdrdata/ComfyUI-Manager.git backend/comfyui/ComfyUI/custom_nodes/ComfyUI-Manager",
          "git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git backend/comfyui/ComfyUI/custom_nodes/ComfyUI-VideoHelperSuite",
          "git clone https://github.com/ltdrdata/ComfyUI-Impact-Pack.git backend/comfyui/ComfyUI/custom_nodes/ComfyUI-Impact-Pack"
        ],
        path: "."
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "python backend/app/scripts/download_models.py"
        ],
        venv: "backend/venv",
        path: "."
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "npm install",
          "npm run build"
        ],
        path: "frontend"
      }
    }
  ]
}
