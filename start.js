module.exports = {
  daemon: true,
  run: [
    {
      method: "shell.run",
      params: {
        message: [
          "uvicorn app.main:app --host 127.0.0.1 --port 8002"
        ],
        venv: "venv",
        path: "backend",
        on: [{
          event: "/(http:\\/\\/127\\.0\\.0\\.1:\\d+)/",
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
