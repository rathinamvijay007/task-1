export default {
  outputDir: "./test-results/browser",
  testDir: "./tests",
  timeout: 90000,
  use: { baseURL: "http://127.0.0.1:18127" },
  webServer: {
    command:
      process.platform === "win32"
        ? ".venv\\Scripts\\python -m tests.browser_server"
        : "python -m tests.browser_server",
    url: "http://127.0.0.1:18127",
    timeout: 120000,
  },
};
