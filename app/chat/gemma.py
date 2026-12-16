"""Stream local Gemma answers as JSON lines and keep ten messages on disk."""
import ctypes
import http.client
import json
import os
from pathlib import Path
import select
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

HOME = Path(os.getenv("YUKINO_GEMMA_DIR", Path.home() / "Documents/ChatGPT/New project/gemma-4-26b"))
MODEL = "Huihui-gemma-4-26B-A4B-it-abliterated.i1-IQ3_S.gguf"
IDLE_SECONDS = 300
CONTEXT = 16384
MAX_REPLY = 1024


def emit(**event):
    print(json.dumps(event), flush=True)


def open_memory():
    folder = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share") / "yukino-pet-chat"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "memory.sqlite3")
    db.execute("PRAGMA secure_delete = ON")
    db.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, role TEXT, content TEXT)")
    return db


def history(db):
    return [dict(role=role, content=text) for role, text in
            db.execute("SELECT role, content FROM messages ORDER BY id")]


def remember(db, question, reply):
    # A failed generation never leaves a dangling question in the next prompt.
    with db:
        db.executemany("INSERT INTO messages(role, content) VALUES (?, ?)",
                       [("user", question), ("assistant", reply)])
        db.execute("DELETE FROM messages WHERE id NOT IN (SELECT id FROM messages ORDER BY id DESC LIMIT 10)")


class LocalHTTP(http.client.HTTPConnection):
    def __init__(self, path, timeout=120):
        super().__init__("localhost", timeout=timeout)
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


def start(path):
    # SIGKILL may have left a socket from this helper's previous idle cycle.
    Path(path).unlink(missing_ok=True)
    model = HOME / "downloads" / MODEL
    if not model.is_file():
        raise RuntimeError("Не найден файл Gemma. Проверьте путь YUKINO_GEMMA_DIR.")
    runtime = HOME / "runtime"
    env = {k: v for k, v in os.environ.items() if not k.startswith("LLAMA_")}
    if (runtime / "cuda/llama-server").is_file() and Path("/dev/nvidia0").exists():
        runtime /= "cuda"
        placement = ["--fit", "on", "--fit-target", "1024"]
        env["LD_LIBRARY_PATH"] = str(runtime / "nvidia") + (
            ":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
    else:
        runtime /= "cpu"
        placement = ["--device", "none"]

    # Linux: the private model must also exit if Quickshell kills the helper.
    parent = os.getpid()
    def bind_lifetime():
        if ctypes.CDLL(None).prctl(1, signal.SIGKILL, 0, 0, 0) or os.getppid() != parent:
            os._exit(1)

    return subprocess.Popen([
        runtime / "llama-server", "--model", model, "--alias", "gemma-4-26b",
        "--host", path, "--offline", "--no-webui", "--log-disable",
        "--threads", "6", "--ctx-size", str(CONTEXT), "--parallel", "1",
        "--batch-size", "256", "--ubatch-size", "128", "--reasoning", "off",
        *placement], env=env, preexec_fn=bind_lifetime, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wait_ready(server, path):
    until = time.monotonic() + 180
    while server.poll() is None and time.monotonic() < until:
        conn = LocalHTTP(path, 2)
        try:
            conn.request("GET", "/health")
            if conn.getresponse().status == 200:
                return
        except (OSError, http.client.HTTPException):
            pass
        finally:
            conn.close()
        time.sleep(.3)
    raise RuntimeError("Не удалось загрузить Gemma. Проверьте доступную память и llama-server.")


def post(conn, endpoint, **data):
    conn.request("POST", endpoint, json.dumps(data), {"Content-Type": "application/json"})
    response = conn.getresponse()
    if response.status != 200:
        raise RuntimeError(f"Gemma отклонила запрос (код {response.status}).")
    return response


def messages(conn, request, previous):
    context = [{"role": "system", "content": request["prompt"]}, *previous,
               {"role": "user", "content": request["text"]}]
    # Count with Gemma's own template and tokenizer before discarding any turns.
    while True:
        rendered = json.load(post(conn, "/apply-template", messages=context))["prompt"]
        size = len(json.load(post(conn, "/tokenize", content=rendered, add_special=True,
                                  parse_special=True))["tokens"])
        if size + MAX_REPLY <= CONTEXT:
            return context
        if len(context) == 2:
            raise ValueError("Слишком длинный запрос. Сократите сообщение или промпт.")
        del context[1:3]


def stream(response):
    reply = ""
    for line in response:
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if data == b"[DONE]":
            if not reply.strip():
                raise RuntimeError("Gemma вернула пустой ответ.")
            return reply
        chunk = json.loads(data)
        if "error" in chunk:
            raise RuntimeError("Gemma прервала ответ.")
        event = {}
        if timing := chunk.get("timings"):
            event["tokens"] = (timing["cache_n"] + timing["prompt_n"] + timing["predicted_n"])
            event["speed"] = timing["predicted_per_second"]
        if usage := chunk.get("usage"):
            event["tokens"] = usage["total_tokens"]
        for choice in chunk["choices"]:
            text = choice["delta"].get("content")
            if text:
                reply += text
                event["delta"] = text
        if event:
            emit(**event)
    raise RuntimeError("Связь с Gemma прервалась.")


def answer(path, request, previous):
    conn = LocalHTTP(path)
    try:
        context = messages(conn, request, previous)
        response = post(conn, "/v1/chat/completions", model="gemma-4-26b", messages=context,
                        stream=True, max_tokens=MAX_REPLY, timings_per_token=True,
                        stream_options={"include_usage": True})
        return stream(response)
    finally:
        conn.close()


def stop(server):
    if server is not None and server.poll() is None:
        server.terminate()
        try:
            server.wait(timeout=3)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()


def serve(path, db):
    emit(history=history(db), limit=CONTEXT)
    server = None
    try:
        while True:
            if server and not select.select([sys.stdin], [], [], IDLE_SECONDS)[0]:
                stop(server)
                server = None
            line = sys.stdin.readline()
            if not line:
                break
            try:
                request = json.loads(line)
                if not server or server.poll() is not None:
                    emit(status="Загружаю Gemma…")
                    server = start(path)
                    wait_ready(server, path)
                emit(status="Думаю…")
                reply = answer(path, request, history(db))
                remember(db, request["text"], reply)
                emit(done=True)
            except sqlite3.Error:
                emit(error="Не удалось сохранить переписку в SQLite.")
            except ValueError as exc:
                emit(error=str(exc))
            except (OSError, RuntimeError, http.client.HTTPException) as exc:
                stop(server)
                server = None
                emit(error=str(exc) if isinstance(exc, RuntimeError) else
                     "Ошибка локальной Gemma. Проверьте llama-server и повторите запрос.")
    finally:
        stop(server)


if __name__ == "__main__":
    os.umask(0o077)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        database = open_memory()
        with tempfile.TemporaryDirectory(prefix="yukino-", dir="/tmp") as directory:
            serve(directory + "/gemma.sock", database)
    except (OSError, sqlite3.Error):
        emit(error="Не удалось открыть память SQLite. Проверьте доступ к каталогу данных.")
