module.exports = {
  run: [
    {
      method: "shell.run",
      params: {
        message: [
          "git pull || echo 'no git'"
        ],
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
        message: [
          "pip install -r backend/requirements.txt --upgrade"
        ],
        venv: "backend/venv",
        path: "."
      }
    }
  ]
}
