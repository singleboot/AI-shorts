module.exports = {
  daemon: true,
  run: [
    {
      method: "local.set",
      params: {
        comfyui_port: "{{port}}"
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "python main.py --port {{local.comfyui_port}} --listen 127.0.0.1"
        ],
        venv: "../venv",
        path: "backend/comfyui/ComfyUI",
        on: [{
          event: "/(http:\\/\\/127\\.0\\.0\\.1:\\d+)/",
          done: true
        }]
      }
    },
    {
      method: "local.set",
      params: {
        comfyui_url: "{{input.event[1]}}"
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "uvicorn app.main:app --host 127.0.0.1 --port 8002"
        ],
        venv: "venv",
        path: "backend",
        env: {
          COMFYUI_HOST: "{{local.comfyui_url}}",
          COMFYUI_PORT: "{{local.comfyui_port}}"
        },
        on: [{
          event: "/(http:\\/\\/127\\.0\\.0\\.1:8002)/",
          done: true
        }]
      }
    },
    {
      method: "local.set",
      params: {
        url: "{{input.event[1]}}"
      }
    }
  ]
}
