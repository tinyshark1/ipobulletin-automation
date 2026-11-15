"""
Local OpenAPI tool server for Open WebUI.
Exposes real capabilities as REST endpoints; Open WebUI auto-discovers them
from the OpenAPI spec and hands them to the model as callable tools.

Run: uvicorn toolserver:app --host 127.0.0.1 --port 8000
"""
import os
import re
import sys
import shutil
import datetime
import subprocess
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException, Header, Query, Request, Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

WORKSPACE = Path(os.path.expanduser("~")) / "ai-workspace"
WORKSPACE.mkdir(parents=True, exist_ok=True)

AUDIT_LOG = WORKSPACE / "audit.log"
KEY_FILE = WORKSPACE / ".toolserver_key"

def _get_or_create_api_key() -> str:
    env_key = os.environ.get("TOOLSERVER_API_KEY")
    if env_key:
        return env_key.strip()
    if KEY_FILE.exists():
        key = KEY_FILE.read_text(encoding="utf-8").strip()
        if key:
            return key
    default_key = "toolserver-raj-2026-secret"
    KEY_FILE.write_text(default_key, encoding="utf-8")
    return default_key

API_KEY = _get_or_create_api_key()

app = FastAPI(
    title="Local Tools",
    description="Filesystem, web fetch, search, pdf, and safe terminal execution tools for Open WebUI.",
    version="1.1.0",
)

def _safe(p: str) -> Path:
    """Resolve a path but refuse to escape the workspace."""
    target = (WORKSPACE / p).resolve() if not os.path.isabs(p) else Path(p).resolve()
    try:
        target.relative_to(WORKSPACE.resolve())
    except ValueError:
        raise HTTPException(400, f"Path outside workspace: {p}")
    return target

def _audit_log(event_type: str, details: str, status_str: str):
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    entry = f"[{ts}] [{event_type}] [{status_str}] {details}\n"
    try:
        with open(AUDIT_LOG, "a", encoding="utf-8") as f:
            f.write(entry)
    except Exception:
        pass

async def verify_api_key(
    request: Request,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    authorization: Optional[str] = Header(None),
    api_key: Optional[str] = Query(None),
):
    # Allow unauthenticated health check
    if request.url.path in ("/health", "/docs", "/openapi.json", "/redoc"):
        return True

    provided_key = None
    if x_api_key:
        provided_key = x_api_key.strip()
    elif authorization and authorization.lower().startswith("bearer "):
        provided_key = authorization[7:].strip()
    elif api_key:
        provided_key = api_key.strip()

    if not provided_key or provided_key != API_KEY:
        _audit_log("AUTH", f"Rejected unauthenticated request to {request.url.path}", "401_DENIED")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized: valid API key required (use X-API-Key header, Bearer token, or ?api_key= query parameter)",
        )
    return True

# Apply authentication to all endpoints via dependency
app.router.dependencies.append(Depends(verify_api_key))


class PathReq(BaseModel):
    path: str = "."


class WriteReq(BaseModel):
    path: str
    content: str


class UrlReq(BaseModel):
    url: str


class SearchReq(BaseModel):
    query: str
    max_results: int = 5


class RunReq(BaseModel):
    command: str


class ScreenshotReq(BaseModel):
    filename: str = "screenshot.png"


@app.get("/health", summary="Service health status (unauthenticated)")
def health_check():
    return {"status": "ok", "service": "toolserver", "version": "1.1.0"}


@app.get("/time", summary="Current date and time")
def get_time(timezone: str = "Asia/Kolkata"):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    try:
        now = datetime.now(ZoneInfo(timezone))
    except Exception:
        now = datetime.now()
    return {"datetime": now.isoformat(), "timezone": timezone, "weekday": now.strftime("%A")}


@app.get("/files", summary="List files in a workspace directory")
def list_files(path: str = "."):
    target = _safe(path)
    if not target.exists():
        raise HTTPException(404, "not found")
    if target.is_file():
        return {"path": str(target), "size": target.stat().st_size}
    entries = []
    for e in sorted(target.iterdir())[:200]:
        entries.append({
            "name": e.name,
            "type": "dir" if e.is_dir() else "file",
            "size": e.stat().st_size if e.is_file() else None,
        })
    return {"path": str(target), "count": len(entries), "entries": entries}


@app.post("/read", summary="Read a text file from the workspace")
def read_file(req: PathReq):
    target = _safe(req.path)
    if not target.is_file():
        raise HTTPException(404, "not a file")
    data = target.read_text(encoding="utf-8", errors="replace")
    return {"path": str(target), "chars": len(data), "content": data[:20000]}


@app.post("/write", summary="Write a text file into the workspace")
def write_file(req: WriteReq):
    target = _safe(req.path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(req.content, encoding="utf-8")
    return {"path": str(target), "bytes": target.stat().st_size, "ok": True}


@app.post("/pdf", summary="Extract text from a PDF file in the workspace")
def extract_pdf(req: PathReq):
    target = _safe(req.path)
    if not target.is_file():
        raise HTTPException(404, "file not found")
    if target.suffix.lower() != ".pdf":
        raise HTTPException(400, "target file must be a .pdf")
    try:
        import pypdf
        reader = pypdf.PdfReader(str(target))
        text_pages = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text:
                text_pages.append(f"--- Page {i + 1} ---\n{page_text}")
        full_text = "\n\n".join(text_pages)
        return {
            "path": str(target),
            "pages": len(reader.pages),
            "chars": len(full_text),
            "content": full_text[:25000],
        }
    except Exception as e:
        return {"path": str(target), "ok": False, "error": f"Failed to parse PDF: {str(e)}"}


@app.post("/screenshot", summary="Capture screen viewport and save into workspace")
def capture_screenshot(req: ScreenshotReq):
    target = _safe(req.filename)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import ImageGrab
        img = ImageGrab.grab()
        img.save(str(target))
        return {
            "ok": True,
            "path": str(target),
            "width": img.width,
            "height": img.height,
            "size_bytes": target.stat().st_size,
        }
    except Exception as e:
        return {
            "ok": False,
            "error": f"Screen capture unavailable in current session (e.g. non-interactive/headless): {str(e)}",
        }


@app.post("/fetch", summary="Fetch a web page and return its readable text")
def fetch_url(req: UrlReq):
    if not req.url.startswith(("http://", "https://")):
        raise HTTPException(400, "url must be http(s)")
    try:
        r = httpx.get(
            req.url,
            timeout=25,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; LocalTools/1.0)"},
        )
    except Exception as e:
        raise HTTPException(502, f"fetch failed: {e}")
    html = r.text
    html = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).strip()
    return {"url": str(r.url), "status": r.status_code, "chars": len(text), "content": text[:15000]}


@app.post("/search", summary="Search the web (DuckDuckGo) and return top results")
def search(req: SearchReq):
    try:
        r = httpx.post(
            "https://html.duckduckgo.com/html/",
            data={"q": req.query},
            timeout=25,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; LocalTools/1.0)"},
        )
    except Exception as e:
        raise HTTPException(502, f"search failed: {e}")
    results = []
    for m in re.finditer(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.S):
        url, title = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip()
        if title:
            results.append({"title": title, "url": url})
        if len(results) >= req.max_results:
            break
    return {"query": req.query, "count": len(results), "results": results}


@app.get("/git", summary="Git status / log for the freellmapi repo (safe, no raw exceptions)")
def git_info(command: str = "status"):
    repo = Path(os.path.expanduser("~")) / "freellmapi"
    if command not in ("status", "log", "branch"):
        return {"ok": False, "error": "command must be status, log or branch"}

    git_exe = shutil.which("git") or r"C:\Users\Raj K Verma\AppData\Local\Programs\Git\cmd\git.exe"
    if not os.path.exists(git_exe):
        return {"ok": False, "error": "git executable not found on system"}

    args = [git_exe, "-C", str(repo)] + (
        ["status", "--short"] if command == "status"
        else ["log", "--oneline", "-10"] if command == "log"
        else ["branch", "--show-current"]
    )
    try:
        out = subprocess.run(args, capture_output=True, text=True, timeout=20)
        return {
            "ok": out.returncode == 0,
            "repo": str(repo),
            "command": command,
            "output": (out.stdout or out.stderr)[:4000],
        }
    except Exception as e:
        return {"ok": False, "repo": str(repo), "command": command, "error": str(e)}


@app.post("/run", summary="Safely execute an allowlisted command inside ai-workspace")
def run_command(req: RunReq):
    """
    W1-2: Scoped terminal execution tool.
    - Locked strictly to C:\\Users\\Raj K Verma\\ai-workspace
    - Command allowlist (python, uv, pip, node, npm, pytest, dir, echo, type, findstr, git read-only, gh view/list)
    - Rejects path traversal (..) and absolute paths outside workspace
    - Hard timeout (60s), output capped at 10,000 chars
    - Audited to audit.log
    """
    cmd = req.command.strip()
    if not cmd:
        return {"ok": False, "refusal": "Empty command"}

    # 1. Deny path traversal attempting to escape workspace
    if ".." in cmd or "/.." in cmd or "\\.." in cmd:
        _audit_log("RUN", cmd, "DENIED_TRAVERSAL")
        return {"ok": False, "refusal": "Access denied: Path traversal ('..') is strictly prohibited."}

    # 2. Check for absolute paths outside workspace
    workspace_str = str(WORKSPACE.resolve()).lower()
    abs_drives = re.findall(r'[a-zA-Z]:[\\/][^"\';|&]+', cmd)
    for p in abs_drives:
        if not p.lower().startswith(workspace_str):
            _audit_log("RUN", cmd, "DENIED_PATH_ESCAPE")
            return {"ok": False, "refusal": f"Access denied: Path outside ai-workspace: {p}"}

    # 3. Allowlist validation
    # Extract base command tokens
    parts = cmd.split()
    base_bin = parts[0].lower().replace(".exe", "")

    ALLOWED_BINARIES = {"python", "uv", "pip", "node", "npm", "pytest", "dir", "echo", "type", "findstr", "git", "gh"}

    if base_bin not in ALLOWED_BINARIES:
        _audit_log("RUN", cmd, "DENIED_NOT_IN_ALLOWLIST")
        return {
            "ok": False,
            "refusal": f"Command '{base_bin}' is not permitted by allowlist. Permitted: {sorted(list(ALLOWED_BINARIES))}",
        }

    # Specific subcommand restrictions
    if base_bin == "git":
        subcmd = parts[1].lower() if len(parts) > 1 else ""
        if subcmd not in ("status", "log", "diff", "branch", "rev-parse", "show"):
            _audit_log("RUN", cmd, "DENIED_GIT_MUTATION")
            return {"ok": False, "refusal": f"Git subcommand '{subcmd}' is not allowed. Permitted read-only: status, log, diff, branch, show."}

    if base_bin == "gh":
        subcmd = " ".join(parts[1:3]).lower() if len(parts) > 2 else (parts[1].lower() if len(parts) > 1 else "")
        allowed_gh = ("repo view", "issue list", "pr list", "pr view", "run list", "status")
        if not any(subcmd.startswith(a) for a in allowed_gh):
            _audit_log("RUN", cmd, "DENIED_GH_COMMAND")
            return {"ok": False, "refusal": f"gh command '{subcmd}' not permitted. Permitted: {allowed_gh}"}

    # 4. Scrub sensitive environment variables
    clean_env = os.environ.copy()
    for sensitive_key in list(clean_env.keys()):
        if any(w in sensitive_key.upper() for w in ("WP_", "PASSWORD", "SECRET", "TOKEN", "GEMINI", "ANTHROPIC", "KEY")):
            if sensitive_key != "TOOLSERVER_API_KEY":
                clean_env.pop(sensitive_key, None)

    # 5. Execute with 60s timeout
    try:
        proc = subprocess.run(
            cmd,
            shell=True,
            cwd=str(WORKSPACE),
            env=clean_env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        combined = stdout + (f"\n[STDERR]\n{stderr}" if stderr else "")
        capped_output = combined[:10000]

        _audit_log("RUN", f"exit={proc.returncode} cmd={cmd}", "OK" if proc.returncode == 0 else "FAIL")
        return {
            "ok": proc.returncode == 0,
            "exit_code": proc.returncode,
            "output": capped_output,
            "truncated": len(combined) > 10000,
        }
    except subprocess.TimeoutExpired:
        _audit_log("RUN", f"TIMEOUT cmd={cmd}", "TIMEOUT")
        return {"ok": False, "exit_code": -1, "output": "Execution timed out after 60 seconds."}
    except Exception as e:
        _audit_log("RUN", f"ERROR cmd={cmd} {e}", "EXCEPTION")
        return {"ok": False, "exit_code": -1, "output": f"Execution error: {str(e)}"}
