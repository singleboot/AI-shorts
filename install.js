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
          "npm install",
          "npm run build"
        ],
        path: "frontend"
      }
    },
    {
      method: "shell.run",
      params: {
        message: "python -c \"import app.main\"",
        venv: "venv",
        path: "backend"
      }
    }
  ]
}
