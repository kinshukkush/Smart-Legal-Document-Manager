"""
main.py
-------
FastAPI application entry point for Smart Legal Document Manager.

Registers all routers, configures CORS, and verifies the MongoDB
connection on startup. Serves a rich HTML landing page at /.

Run with:
    uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.openapi.utils import get_openapi

from app.database import ping_database
from app.routes import document, version, compare, metadata


# ---------------------------------------------------------------------------
# Lifespan — startup / shutdown logic
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("=" * 60)
    print("  Smart Legal Document Manager — Starting Up")
    print("=" * 60)
    connected = await ping_database()
    if connected:
        print("[OK] MongoDB Atlas connection verified.")
    else:
        print("[WARNING] Could not reach MongoDB — some routes will fail.")
    yield
    print("[INFO] Shutting down Smart Legal Document Manager.")


# ---------------------------------------------------------------------------
# App instance
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Smart Legal Document Manager",
    description=(
        "A FastAPI + MongoDB Atlas backend for managing legal documents with "
        "version control, intelligent text diff (added/removed/changed), "
        "smart background notifications, and metadata management."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url=None,   # Disabled — we serve our own /redoc below (CDN-resilient)
)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(document.router)
app.include_router(version.router)
app.include_router(compare.router)
app.include_router(metadata.router)


# ---------------------------------------------------------------------------
# HTML Landing Page
# ---------------------------------------------------------------------------

LANDING_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Smart Legal Document Manager</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet"/>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --bg: #0d1117;
      --surface: #161b22;
      --surface2: #21262d;
      --border: #30363d;
      --accent: #58a6ff;
      --accent2: #bc8cff;
      --green: #3fb950;
      --yellow: #d29922;
      --red: #f85149;
      --text: #e6edf3;
      --muted: #8b949e;
    }

    body {
      font-family: 'Inter', sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
    }

    /* ---- HERO ---- */
    .hero {
      background: linear-gradient(135deg, #0d1117 0%, #161b36 50%, #0d1117 100%);
      border-bottom: 1px solid var(--border);
      padding: 72px 24px 60px;
      text-align: center;
      position: relative;
      overflow: hidden;
    }
    .hero::before {
      content: '';
      position: absolute;
      inset: 0;
      background: radial-gradient(ellipse 60% 40% at 50% 0%, rgba(88,166,255,.12), transparent);
      pointer-events: none;
    }
    .badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: rgba(88,166,255,.12);
      border: 1px solid rgba(88,166,255,.3);
      color: var(--accent);
      font-size: 12px;
      font-weight: 600;
      letter-spacing: .5px;
      text-transform: uppercase;
      padding: 4px 12px;
      border-radius: 20px;
      margin-bottom: 20px;
    }
    .hero h1 {
      font-size: clamp(28px, 5vw, 52px);
      font-weight: 700;
      letter-spacing: -1px;
      line-height: 1.1;
      background: linear-gradient(135deg, #e6edf3 30%, #58a6ff 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }
    .hero p {
      margin-top: 16px;
      color: var(--muted);
      font-size: 17px;
      max-width: 560px;
      margin-inline: auto;
      line-height: 1.6;
    }
    .hero-btns {
      display: flex;
      gap: 12px;
      justify-content: center;
      flex-wrap: wrap;
      margin-top: 32px;
    }
    .btn {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 11px 24px;
      border-radius: 8px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      transition: transform .15s, box-shadow .15s;
    }
    .btn:hover { transform: translateY(-1px); box-shadow: 0 6px 20px rgba(0,0,0,.4); }
    .btn-primary {
      background: var(--accent);
      color: #0d1117;
    }
    .btn-secondary {
      background: var(--surface2);
      color: var(--text);
      border: 1px solid var(--border);
    }

    /* ---- STATS BAR ---- */
    .stats {
      display: flex;
      justify-content: center;
      gap: 0;
      flex-wrap: wrap;
      border-top: 1px solid var(--border);
      border-bottom: 1px solid var(--border);
      background: var(--surface);
    }
    .stat {
      flex: 1;
      min-width: 120px;
      padding: 20px 24px;
      text-align: center;
      border-right: 1px solid var(--border);
    }
    .stat:last-child { border-right: none; }
    .stat-value { font-size: 26px; font-weight: 700; color: var(--accent); }
    .stat-label { font-size: 12px; color: var(--muted); margin-top: 4px; }

    /* ---- MAIN ---- */
    .container { max-width: 1100px; margin: 0 auto; padding: 56px 24px; }

    /* ---- FEATURES ---- */
    .section-title {
      font-size: 22px;
      font-weight: 700;
      margin-bottom: 8px;
    }
    .section-sub {
      color: var(--muted);
      font-size: 14px;
      margin-bottom: 32px;
    }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 20px; }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 24px;
      transition: border-color .2s, transform .2s;
    }
    .card:hover { border-color: var(--accent); transform: translateY(-2px); }
    .card-icon {
      width: 44px; height: 44px;
      border-radius: 10px;
      display: flex; align-items: center; justify-content: center;
      font-size: 20px;
      margin-bottom: 14px;
    }
    .card h3 { font-size: 15px; font-weight: 600; margin-bottom: 8px; }
    .card p { font-size: 13px; color: var(--muted); line-height: 1.6; }

    /* ---- API TABLE ---- */
    .api-section { margin-top: 60px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    thead tr { background: var(--surface2); }
    th, td { padding: 10px 16px; text-align: left; border-bottom: 1px solid var(--border); }
    th { color: var(--muted); font-weight: 600; font-size: 11px; text-transform: uppercase; letter-spacing: .5px; }
    tr:hover { background: var(--surface2); }
    .method {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: .3px;
    }
    .get  { background: rgba(63,185,80,.15);  color: var(--green); }
    .post { background: rgba(88,166,255,.15); color: var(--accent); }
    .put  { background: rgba(210,153,34,.15); color: var(--yellow); }
    .del  { background: rgba(248,81,73,.15);  color: var(--red); }
    code {
      background: var(--surface2);
      border: 1px solid var(--border);
      padding: 1px 6px;
      border-radius: 4px;
      font-size: 12px;
      font-family: 'SF Mono', 'Fira Code', monospace;
    }

    /* ---- DIFF LEGEND ---- */
    .diff-box {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 24px;
      margin-top: 32px;
    }
    .diff-box h3 { font-size: 15px; font-weight: 600; margin-bottom: 16px; }
    .diff-line {
      display: flex;
      align-items: flex-start;
      gap: 12px;
      padding: 8px 12px;
      border-radius: 6px;
      margin-bottom: 6px;
      font-size: 13px;
      font-family: 'SF Mono', 'Fira Code', monospace;
    }
    .diff-added   { background: rgba(63,185,80,.1);  border-left: 3px solid var(--green); }
    .diff-removed { background: rgba(248,81,73,.1);  border-left: 3px solid var(--red); }
    .diff-changed { background: rgba(210,153,34,.1); border-left: 3px solid var(--yellow); }
    .diff-unchanged { background: transparent; border-left: 3px solid var(--border); color: var(--muted); }
    .diff-tag { font-size: 11px; font-weight: 700; min-width: 70px; padding-top: 1px; }

    /* ---- FOOTER ---- */
    footer {
      border-top: 1px solid var(--border);
      padding: 24px;
      text-align: center;
      color: var(--muted);
      font-size: 13px;
    }
    footer a { color: var(--accent); text-decoration: none; }
  </style>
</head>
<body>

<!-- HERO -->
<section class="hero">
  <div class="badge">⚖️ FastAPI + MongoDB Atlas</div>
  <h1>Smart Legal<br>Document Manager</h1>
  <p>Version-controlled legal documents with intelligent diff comparison, background notifications, and safe delete — built for lawyers.</p>
  <div class="hero-btns">
    <a class="btn btn-primary" href="/docs">📄 Swagger UI</a>
    <a class="btn btn-secondary" href="/redoc">📘 ReDoc</a>
  </div>
</section>

<!-- STATS -->
<div class="stats">
  <div class="stat"><div class="stat-value">4</div><div class="stat-label">Feature Modules</div></div>
  <div class="stat"><div class="stat-value">12</div><div class="stat-label">API Endpoints</div></div>
  <div class="stat"><div class="stat-value">3</div><div class="stat-label">DB Collections</div></div>
  <div class="stat"><div class="stat-value">100%</div><div class="stat-label">Crash-Safe Writes</div></div>
</div>

<!-- MAIN -->
<div class="container">

  <!-- FEATURES -->
  <div class="section-title">What It Does</div>
  <div class="section-sub">Four core modules, each solving a real lawyer workflow problem</div>
  <div class="grid">
    <div class="card">
      <div class="card-icon" style="background:rgba(88,166,255,.1)">📝</div>
      <h3>Document Management</h3>
      <p>Create documents with title, content, and author. Every save automatically creates Version 1. Old content is <strong>never overwritten</strong>.</p>
    </div>
    <div class="card">
      <div class="card-icon" style="background:rgba(63,185,80,.1)">🔄</div>
      <h3>Version Control</h3>
      <p>Upload new versions at any time. Version numbers auto-increment. Full history is preserved with author and timestamp forever.</p>
    </div>
    <div class="card">
      <div class="card-icon" style="background:rgba(188,140,255,.1)">🔍</div>
      <h3>Smart Comparison</h3>
      <p>Line-by-line diff using Python difflib. Each line is tagged <em>added</em>, <em>removed</em>, <em>changed</em>, or <em>unchanged</em> with Before/After shown clearly.</p>
    </div>
    <div class="card">
      <div class="card-icon" style="background:rgba(210,153,34,.1)">🔔</div>
      <h3>Background Notifications</h3>
      <p>When a new version differs by ≥ 40%, a notification fires in the background via BackgroundTasks. The upload returns instantly — users never wait.</p>
    </div>
  </div>

  <!-- DIFF LEGEND -->
  <div class="diff-box" style="margin-top:48px">
    <h3>🔍 How the Comparison Output Looks</h3>
    <div class="diff-line diff-added">
      <span class="diff-tag" style="color:var(--green)">+ ADDED</span>
      <span>The parties agree to the revised payment terms of 30 days.</span>
    </div>
    <div class="diff-line diff-removed">
      <span class="diff-tag" style="color:var(--red)">− REMOVED</span>
      <span>The parties agree to payment terms of 60 days.</span>
    </div>
    <div class="diff-line diff-changed">
      <span class="diff-tag" style="color:var(--yellow)">~ CHANGED</span>
      <span><strong>Before:</strong> This agreement is governed by the laws of Delhi.<br><strong>After: &nbsp;</strong> This agreement is governed by the laws of Maharashtra.</span>
    </div>
    <div class="diff-line diff-unchanged">
      <span class="diff-tag">= SAME</span>
      <span>Both parties have agreed to these terms in good faith.</span>
    </div>
  </div>

  <!-- API TABLE -->
  <div class="api-section">
    <div class="section-title">API Endpoints</div>
    <div class="section-sub">All endpoints return JSON. Use <a href="/docs" style="color:var(--accent)">Swagger UI</a> to try them live.</div>
    <table>
      <thead>
        <tr><th>Method</th><th>Path</th><th>Description</th></tr>
      </thead>
      <tbody>
        <tr><td><span class="method post">POST</span></td><td><code>/documents/</code></td><td>Create a document + auto Version 1</td></tr>
        <tr><td><span class="method get">GET</span></td><td><code>/documents/</code></td><td>List all active documents</td></tr>
        <tr><td><span class="method get">GET</span></td><td><code>/documents/{id}</code></td><td>Get one document</td></tr>
        <tr><td><span class="method del">DELETE</span></td><td><code>/documents/{id}</code></td><td>Soft-delete a document</td></tr>
        <tr><td><span class="method del">DELETE</span></td><td><code>/documents/{id}/hard</code></td><td>Hard-delete document + all versions</td></tr>
        <tr><td><span class="method post">POST</span></td><td><code>/versions/{doc_id}</code></td><td>Upload new version (triggers notify)</td></tr>
        <tr><td><span class="method get">GET</span></td><td><code>/versions/{doc_id}</code></td><td>List all versions of a document</td></tr>
        <tr><td><span class="method get">GET</span></td><td><code>/versions/{doc_id}/{ver_no}</code></td><td>Get a specific version</td></tr>
        <tr><td><span class="method del">DELETE</span></td><td><code>/versions/{ver_id}</code></td><td>Soft-delete a single version</td></tr>
        <tr><td><span class="method get">GET</span></td><td><code>/compare?version1=&version2=</code></td><td>Line-by-line diff of two versions</td></tr>
        <tr><td><span class="method put">PUT</span></td><td><code>/document/{id}/title</code></td><td>Update title only (no new version)</td></tr>
        <tr><td><span class="method get">GET</span></td><td><code>/</code></td><td>This page / health check</td></tr>
      </tbody>
    </table>
  </div>

</div>

<footer>
  Smart Legal Document Manager &mdash; FastAPI + MongoDB Atlas &mdash;
  <a href="/docs">API Docs</a> &middot; <a href="/redoc">ReDoc</a>
</footer>

</body>
</html>"""


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def landing_page():
    """Serve the HTML landing page / health check."""
    return HTMLResponse(content=LANDING_HTML, status_code=200)


# ---------------------------------------------------------------------------
# Custom ReDoc — CDN-resilient (uses unpkg instead of jsdelivr)
# ---------------------------------------------------------------------------

REDOC_HTML = """
<!DOCTYPE html>
<html>
  <head>
    <title>Smart Legal Document Manager – API Reference</title>
    <meta charset="utf-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
      body { margin: 0; padding: 0; font-family: sans-serif; }
      #loading {
        display: flex; align-items: center; justify-content: center;
        height: 100vh; flex-direction: column; gap: 16px;
        background: #1a1a2e; color: #e2e8f0; font-size: 16px;
      }
      .spinner {
        width: 40px; height: 40px;
        border: 4px solid rgba(255,255,255,.2);
        border-top-color: #58a6ff;
        border-radius: 50%;
        animation: spin 0.8s linear infinite;
      }
      @keyframes spin { to { transform: rotate(360deg); } }
    </style>
  </head>
  <body>
    <div id="loading">
      <div class="spinner"></div>
      <span>Loading API Reference...</span>
    </div>
    <div id="redoc-container"></div>
    <script>
      // Try unpkg first (more globally reliable), fall back to cdnjs
      function loadScript(src, onload, onerror) {
        const s = document.createElement('script');
        s.src = src; s.onload = onload; s.onerror = onerror;
        document.head.appendChild(s);
      }
      function initRedoc() {
        document.getElementById('loading').style.display = 'none';
        Redoc.init(
          '/api-json',
          {
            theme: {
              colors: { primary: { main: '#58a6ff' } },
              typography: { fontFamily: 'Inter, sans-serif' },
              sidebar: { backgroundColor: '#0d1117', textColor: '#e6edf3' },
              rightPanel: { backgroundColor: '#161b22' },
            },
            hideDownloadButton: false,
            expandResponses: '200,201',
          },
          document.getElementById('redoc-container')
        );
      }
      function tryFallback() {
        loadScript(
          'https://cdnjs.cloudflare.com/ajax/libs/redoc/2.1.3/bundles/redoc.standalone.min.js',
          initRedoc,
          function() {
            document.getElementById('loading').innerHTML =
              '<p style="color:#f85149">Could not load ReDoc (no internet access).<br>' +
              '<a href="/docs" style="color:#58a6ff">Use Swagger UI instead →</a></p>';
          }
        );
      }
      loadScript(
        'https://unpkg.com/redoc@2.1.3/bundles/redoc.standalone.js',
        initRedoc,
        tryFallback
      );
    </script>
  </body>
</html>
"""


@app.get("/redoc", response_class=HTMLResponse, include_in_schema=False)
async def custom_redoc():
    """CDN-resilient ReDoc API reference page."""
    return HTMLResponse(content=REDOC_HTML)


@app.get("/api-json", include_in_schema=False)
async def openapi_json():
    """Expose the raw OpenAPI JSON schema (used by /redoc)."""
    return JSONResponse(app.openapi())
