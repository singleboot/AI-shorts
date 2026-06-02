module.exports = {
  run: [
    {
      method: "shell.run",
      params: {
        message: [
          "rm -rf backend/venv || rmdir /s /q backend/venv"
        ]
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "rm -rf frontend/node_modules || rmdir /s /q frontend/node_modules",
          "rm -rf frontend/dist || rmdir /s /q frontend/dist"
        ]
      }
    },
    {
      method: "shell.run",
      params: {
        message: [
          "rm -rf storage/projects/* || rmdir /s /q storage/projects/*",
          "del /q storage\*.sqlite3 2>nul || rm -f storage/*.sqlite3"
        ]
      }
    }
  ]
}
