const { app, BrowserWindow, ipcMain } = require("electron");
const { spawn } = require("node:child_process");
const path = require("node:path");
const readline = require("node:readline");

const ROOT = path.resolve(__dirname, "..", "..", "..");
const BACKEND_ENTRY = path.join(ROOT, "src", "backend", "main.py");
const DEV_SERVER_URL = process.env.VITE_DEV_SERVER_URL || "";

class PythonBackend {
  constructor() {
    this.child = null;
    this.pending = new Map();
    this.nextId = 1;
    this.startPromise = null;
    this.stderrTail = "";
  }

  async request(method, params) {
    await this.ensureStarted();
    return this.writeTo(this.child, method, params);
  }

  async ensureStarted() {
    if (this.child && this.child.exitCode === null) {
      return;
    }
    if (!this.startPromise) {
      this.startPromise = this.startWithFallback().catch((error) => {
        this.startPromise = null;
        throw error;
      });
    }
    await this.startPromise;
  }

  async startWithFallback() {
    const candidates = [process.env.ARMY_PYTHON, "python", "python3"].filter(Boolean);
    let lastError = null;
    for (const command of candidates) {
      try {
        await this.trySpawn(command);
        return;
      } catch (error) {
        lastError = error;
      }
    }
    throw lastError || new Error("No Python interpreter found. Install Python 3.12+ or set ARMY_PYTHON.");
  }

  trySpawn(command) {
    return new Promise((resolve, reject) => {
      const child = spawn(command, ["-u", BACKEND_ENTRY, "serve"], {
        cwd: ROOT,
        stdio: ["pipe", "pipe", "pipe"],
        windowsHide: true,
      });
      let settled = false;
      this.stderrTail = "";

      const fail = (error) => {
        if (settled) {
          return;
        }
        settled = true;
        this.rejectAllPending(error);
        if (this.child === child) {
          this.child = null;
        }
        try {
          child.kill();
        } catch {
          /* the process is already gone */
        }
        reject(error);
      };

      child.once("error", (error) => {
        fail(new Error(`Could not start "${command}": ${error.message}`));
      });
      child.once("exit", (code, signal) => {
        if (!settled) {
          fail(
            new Error(
              `Backend exited early (code ${code}, signal ${signal}). ${this.stderrTail}`.trim(),
            ),
          );
          return;
        }
        if (this.child === child) {
          this.child = null;
          this.startPromise = null;
          this.rejectAllPending(new Error("Backend process exited."));
        }
      });
      child.stderr.on("data", (chunk) => {
        this.stderrTail = (this.stderrTail + chunk.toString("utf8")).slice(-2000);
      });
      const lines = readline.createInterface({ input: child.stdout });
      lines.on("line", (line) => this.handleLine(line));

      this.child = child;
      this.writeTo(child, "describe", {}).then(
        () => {
          if (!settled) {
            settled = true;
            resolve();
          }
        },
        (error) => fail(error),
      );
    });
  }

  writeTo(child, method, params) {
    return new Promise((resolve, reject) => {
      if (!child || !child.stdin || !child.stdin.writable) {
        reject(new Error("Backend is not running."));
        return;
      }
      const id = this.nextId++;
      this.pending.set(id, { resolve, reject });
      child.stdin.write(JSON.stringify({ id, method, params: params || {} }) + "\n", (error) => {
        if (error) {
          this.pending.delete(id);
          reject(error);
        }
      });
    });
  }

  handleLine(line) {
    const trimmed = line.trim();
    if (!trimmed) {
      return;
    }
    let message;
    try {
      message = JSON.parse(trimmed);
    } catch {
      return;
    }
    if (message.id === undefined || message.id === null) {
      return;
    }
    const entry = this.pending.get(message.id);
    if (!entry) {
      return;
    }
    this.pending.delete(message.id);
    if (message.ok) {
      entry.resolve(message.result);
    } else {
      entry.reject(new Error(message.error?.message || "Backend request failed."));
    }
  }

  rejectAllPending(error) {
    for (const entry of this.pending.values()) {
      entry.reject(error);
    }
    this.pending.clear();
  }

  stop() {
    if (this.child) {
      try {
        this.child.kill();
      } catch {
        /* the process is already gone */
      }
      this.child = null;
    }
    this.startPromise = null;
  }
}

const backend = new PythonBackend();

function createWindow() {
  const win = new BrowserWindow({
    width: 1180,
    height: 860,
    minWidth: 880,
    minHeight: 640,
    backgroundColor: "#0b1016",
    title: "PoE 2 Conquerors Army Builder",
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });
  if (DEV_SERVER_URL) {
    win.loadURL(DEV_SERVER_URL);
  } else {
    win.loadFile(path.join(__dirname, "..", "dist", "index.html"));
  }
}

ipcMain.handle("army:request", async (_event, method, params) => {
  try {
    const result = await backend.request(method, params);
    return { ok: true, result };
  } catch (error) {
    return { ok: false, error: error instanceof Error ? error.message : String(error) };
  }
});

app.whenReady().then(() => {
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on("window-all-closed", () => {
  backend.stop();
  if (process.platform !== "darwin") {
    app.quit();
  }
});

app.on("before-quit", () => backend.stop());
