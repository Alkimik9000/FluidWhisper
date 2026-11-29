"""FluidVoice-faithful 1:1 HTML/CSS/JS UI rendered inside QWebEngineView.

Visual palette, typography, spacing, and layout are derived directly from
FluidVoice's AppTheme.swift, MainSidebarRow.swift, and DashboardView.swift.
"""

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>FluidWhisper</title>
<style>
  :root {
    /* Exact AppTheme.swift dark palette */
    --sidebar-bg: #0f0f0f;          /* rgb(15, 15, 15) */
    --window-bg: #121212;           /* rgb(18, 18, 18) */
    --card-bg: #141414;             /* rgb(20, 20, 20) */
    --content-bg: #171717;          /* rgb(23, 23, 23) */
    --elevated-bg: #1c1c1c;         /* rgb(28, 28, 28) */
    --border: rgba(255, 255, 255, 0.10);
    --border-hover: rgba(255, 255, 255, 0.22);
    --separator: rgba(255, 255, 255, 0.12);
    --text: rgba(255, 255, 255, 0.92);
    --text-secondary: rgba(255, 255, 255, 0.58);
    --text-tertiary: rgba(255, 255, 255, 0.36);
    --accent: #1a75ff;              /* FluidBrandColors.blue */
    --accent-soft: rgba(26, 117, 255, 0.15);
    --success: #34c759;
    --warning: #ff9f0a;
    --danger: #ff453a;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Inter", "Segoe UI", Roboto, sans-serif;
    background: var(--content-bg);
    color: var(--text);
    height: 100vh;
    overflow: hidden;
    display: flex;
    font-size: 14px;
    -webkit-font-smoothing: antialiased;
    user-select: none;
  }

  /* Sidebar — matches MainSidebarRow.swift */
  .sidebar {
    width: 244px;
    background: var(--sidebar-bg);
    border-right: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    padding: 14px 10px 12px 10px;
    flex-shrink: 0;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 6px 10px 14px 10px;
    margin-bottom: 6px;
  }
  .brand-mark {
    width: 26px; height: 26px;
    border-radius: 7px;
    background: var(--accent);
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
  }
  .brand-mark svg { width: 15px; height: 15px; fill: #fff; }
  .brand-name { font-size: 14.5px; font-weight: 600; letter-spacing: -0.2px; color: var(--text); }
  .brand-badge {
    margin-left: auto;
    font-size: 10px;
    font-weight: 600;
    color: var(--text-secondary);
    background: rgba(255,255,255,0.06);
    border: 1px solid var(--border);
    padding: 2px 6px;
    border-radius: 999px;
  }

  .nav-group { display: flex; flex-direction: column; gap: 2px; flex: 1; }
  .nav-section {
    font-size: 11px;
    font-weight: 500;
    color: var(--text-tertiary);
    padding: 12px 10px 4px 10px;
    letter-spacing: 0.2px;
  }
  .nav-row {
    display: flex;
    align-items: center;
    gap: 9px;
    min-height: 34px;
    padding: 0 10px;
    border-radius: 7px;
    font-size: 14px;
    font-weight: 400;
    color: var(--text);
    cursor: pointer;
    transition: background 0.1s ease;
  }
  .nav-row svg {
    width: 17px; height: 17px;
    stroke: var(--text-secondary);
    fill: none;
    stroke-width: 1.8;
    flex-shrink: 0;
  }
  .nav-row:hover { background: rgba(255, 255, 255, 0.07); }
  .nav-row.active {
    background: var(--accent);
    color: #ffffff;
    font-weight: 500;
  }
  .nav-row.active svg { stroke: #ffffff; }

  .sidebar-footer {
    border-top: 1px solid var(--border);
    padding: 10px 10px 2px 10px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .status-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-size: 12px;
    color: var(--text-secondary);
  }
  .status-dot {
    width: 7px; height: 7px; border-radius: 50%;
    background: var(--success);
  }
  .credit { font-size: 11px; color: var(--text-tertiary); }

  /* Main Area */
  .main {
    flex: 1;
    display: flex;
    flex-direction: column;
    background: var(--content-bg);
    overflow: hidden;
  }
  .scroll {
    flex: 1;
    overflow-y: auto;
    padding: 28px 34px 32px 34px;
  }
  .scroll::-webkit-scrollbar { width: 6px; }
  .scroll::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.14); border-radius: 3px; }

  .page { display: none; max-width: 1040px; flex-direction: column; gap: 22px; }
  .page.active { display: flex; }

  /* FluidVoice Typography */
  .greeting {
    font-family: Georgia, "New York", "Times New Roman", serif;
    font-size: 34px;
    font-weight: 400;
    letter-spacing: -0.3px;
    color: var(--text);
  }
  .page-title {
    font-size: 22px;
    font-weight: 700;
    letter-spacing: -0.3px;
    color: var(--text);
  }
  .page-subtitle {
    font-size: 13px;
    color: var(--text-secondary);
    margin-top: 4px;
  }
  .section-heading {
    font-size: 15px;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 10px;
  }

  /* FluidVoice Cards & Dashboard Tiles */
  .tile {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 18px 20px;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.35);
    transition: border-color 0.15s ease;
  }
  .tile-lg { border-radius: 18px; padding: 20px 22px; }
  .tile:hover { border-color: rgba(255, 255, 255, 0.16); }

  .stats-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 20px;
  }
  .stat-label { font-size: 12px; color: var(--text-secondary); margin-bottom: 6px; }
  .stat-val {
    font-size: 27px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.4px;
    line-height: 1.1;
  }
  .stat-detail { font-size: 12px; color: var(--text-secondary); margin-top: 6px; }

  .dash-cols {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 290px;
    gap: 22px;
    align-items: start;
  }
  @media (max-width: 820px) {
    .dash-cols { grid-template-columns: 1fr; }
    .stats-grid { grid-template-columns: repeat(2, 1fr); }
  }

  .card-row-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 12px;
  }
  .muted { font-size: 13px; color: var(--text-secondary); line-height: 1.45; }
  .caption { font-size: 12px; color: var(--text-secondary); }

  /* Segmented / Option Cards (FluidVoice Onboarding/Model style) */
  .option-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }
  .option-card {
    background: var(--elevated-bg);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 12px 14px;
    cursor: pointer;
    transition: all 0.14s ease;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .option-card:hover { border-color: var(--border-hover); background: #222222; }
  .option-card.selected {
    background: var(--accent-soft);
    border-color: var(--accent);
  }
  .option-top { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
  .option-name { font-size: 13.5px; font-weight: 600; color: var(--text); }
  .badge {
    font-size: 10.5px;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.08);
    color: var(--text-secondary);
  }
  .option-card.selected .badge { background: var(--accent); color: #ffffff; }
  .option-sub { font-size: 11.5px; color: var(--text-secondary); }

  /* Form Rows — matches AppTheme.Metrics.FormRow */
  .form-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding: 11px 0;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  }
  .form-row:last-child { border-bottom: none; padding-bottom: 0; }
  .form-row:first-child { padding-top: 0; }
  .form-label { font-size: 13.5px; font-weight: 500; color: var(--text); }
  .form-desc { font-size: 12px; color: var(--text-secondary); margin-top: 2px; }

  .field { display: flex; flex-direction: column; gap: 6px; margin-bottom: 12px; }
  .field:last-child { margin-bottom: 0; }
  .field label { font-size: 12px; font-weight: 500; color: var(--text-secondary); }
  .row { display: flex; align-items: center; gap: 8px; }
  .grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }

  input[type="text"], input[type="password"], input[type="number"], select, textarea {
    width: 100%;
    background: #0f0f0f;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 11px;
    color: var(--text);
    font-size: 13px;
    outline: none;
    font-family: inherit;
    transition: border-color 0.14s;
  }
  input:focus, select:focus, textarea:focus { border-color: var(--accent); }
  textarea { resize: vertical; min-height: 92px; line-height: 1.5; user-select: text; }
  input { user-select: text; }

  /* Native-style macOS/FluidVoice Buttons */
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 7px 13px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 500;
    border: 1px solid transparent;
    cursor: pointer;
    transition: all 0.12s ease;
    white-space: nowrap;
  }
  .btn-primary { background: var(--accent); color: #ffffff; }
  .btn-primary:hover { filter: brightness(1.1); }
  .btn-secondary {
    background: rgba(255, 255, 255, 0.08);
    border-color: var(--border);
    color: var(--text);
  }
  .btn-secondary:hover { background: rgba(255, 255, 255, 0.13); }

  /* macOS-style Switch */
  .switch { position: relative; display: inline-block; width: 38px; height: 22px; flex-shrink: 0; }
  .switch input { opacity: 0; width: 0; height: 0; }
  .slider {
    position: absolute; cursor: pointer; inset: 0;
    background: rgba(255, 255, 255, 0.16);
    border-radius: 999px;
    transition: 0.18s;
  }
  .slider:before {
    content: ""; position: absolute; height: 18px; width: 18px; left: 2px; top: 2px;
    background: #ffffff; border-radius: 50%; transition: 0.18s;
    box-shadow: 0 1px 3px rgba(0,0,0,0.4);
  }
  .switch input:checked + .slider { background: var(--accent); }
  .switch input:checked + .slider:before { transform: translateX(16px); }

  .keycap {
    display: inline-flex;
    align-items: center;
    padding: 3px 8px;
    border-radius: 6px;
    background: var(--elevated-bg);
    border: 1px solid var(--border);
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12px;
    color: var(--text);
  }

  /* Recent / History rows */
  .hist-row {
    padding: 12px 14px;
    border-radius: 10px;
    background: var(--elevated-bg);
    border: 1px solid rgba(255,255,255,0.06);
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .hist-meta {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 11.5px;
    color: var(--text-secondary);
  }
  .hist-text { font-size: 13.5px; color: var(--text); line-height: 1.45; user-select: text; }

  /* Accent color dots */
  .accent-dots { display: flex; gap: 8px; }
  .accent-dot {
    width: 22px; height: 22px; border-radius: 50%;
    cursor: pointer; border: 2px solid transparent;
    transition: transform 0.12s;
  }
  .accent-dot:hover { transform: scale(1.1); }
  .accent-dot.active { border-color: #ffffff; }

  /* Subtle bottom bar */
  .footer {
    height: 48px;
    padding: 0 28px;
    border-top: 1px solid var(--border);
    background: var(--sidebar-bg);
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-shrink: 0;
  }
  #statusText { font-size: 12.5px; color: var(--text-secondary); }
  #statusText.ok { color: var(--success); }
  #statusText.err { color: var(--danger); }
</style>
</head>
<body>
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-mark">
        <svg viewBox="0 0 24 24"><path d="M12 14a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v5a3 3 0 0 0 3 3zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.92V21h2v-3.08A7 7 0 0 0 19 11h-2z"/></svg>
      </div>
      <span class="brand-name">FluidWhisper</span>
      <span class="brand-badge">Linux</span>
    </div>

    <nav class="nav-group">
      <div class="nav-row active" data-tab="dashboard" onclick="switchTab('dashboard')">
        <svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>
        Dashboard
      </div>
      <div class="nav-row" data-tab="stt" onclick="switchTab('stt')">
        <svg viewBox="0 0 24 24"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/></svg>
        Voice Engine
      </div>
      <div class="nav-row" data-tab="cleanup" onclick="switchTab('cleanup')">
        <svg viewBox="0 0 24 24"><path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/></svg>
        AI Settings
      </div>
      <div class="nav-row" data-tab="history" onclick="switchTab('history')">
        <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/></svg>
        History
      </div>

      <div class="nav-section">Preferences</div>
      <div class="nav-row" data-tab="general" onclick="switchTab('general')">
        <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.01a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51h.01a1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.01a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
        Settings
      </div>
    </nav>

    <div class="sidebar-footer">
      <div class="status-pill"><span class="status-dot"></span><span id="sidebarEngine">Local CUDA</span></div>
      <div class="credit">Based on FluidVoice · GPLv3</div>
    </div>
  </aside>

  <main class="main">
    <div class="scroll">
      <!-- DASHBOARD (Matches DashboardView.swift) -->
      <section class="page active" id="tab-dashboard">
        <div class="greeting" id="greetingText">Welcome back.</div>

        <div class="tile tile-lg">
          <div class="stats-grid">
            <div>
              <div class="stat-label">Today</div>
              <div class="stat-val" id="statTodayWords">0</div>
              <div class="stat-detail">words dictated</div>
            </div>
            <div>
              <div class="stat-label">Time saved</div>
              <div class="stat-val" id="statTimeSaved">0m</div>
              <div class="stat-detail">estimated today</div>
            </div>
            <div>
              <div class="stat-label">Dictations</div>
              <div class="stat-val" id="statTotalCount">0</div>
              <div class="stat-detail">recorded total</div>
            </div>
            <div>
              <div class="stat-label">Avg latency</div>
              <div class="stat-val" id="statAvgLatency">—</div>
              <div class="stat-detail">transcribe + cleanup</div>
            </div>
          </div>
        </div>

        <div class="dash-cols">
          <div class="tile">
            <div class="card-row-header">
              <div class="section-heading" style="margin:0;">Recent Dictations</div>
              <button class="btn btn-secondary" style="padding:4px 10px; font-size:12px;" onclick="switchTab('history')">View all</button>
            </div>
            <div id="dashRecentList" style="display:flex; flex-direction:column; gap:8px;">
              <div class="muted">Press your shortcut to start dictating. Your recent transcripts will appear here.</div>
            </div>
          </div>

          <div style="display:flex; flex-direction:column; gap:14px;">
            <div class="tile">
              <div class="card-row-header">
                <div class="section-heading" style="margin:0;">Voice Engine</div>
                <span class="badge" id="dashSttBadge">local_whisper</span>
              </div>
              <div class="muted" id="dashSttDesc" style="margin-bottom:12px;">Local CUDA Whisper</div>
              <div class="row">
                <button class="btn btn-secondary" style="flex:1;" onclick="switchTab('stt')">Configure</button>
                <button class="btn btn-primary" style="flex:1;" onclick="testConnection('stt_active')">Test</button>
              </div>
            </div>

            <div class="tile">
              <div class="card-row-header">
                <div class="section-heading" style="margin:0;">AI Cleanup</div>
                <span class="badge" id="dashLlmBadge">Off</span>
              </div>
              <div class="muted" id="dashLlmDesc" style="margin-bottom:12px;">Raw dictation output</div>
              <button class="btn btn-secondary" style="width:100%;" onclick="switchTab('cleanup')">AI Settings</button>
            </div>

            <div class="tile">
              <div class="card-row-header" style="margin-bottom:6px;">
                <div class="section-heading" style="margin:0;">Dictation Shortcut</div>
                <span class="keycap" id="dashHotkey">ctrl+alt+space</span>
              </div>
              <div class="caption">Automatically uses Ctrl+Shift+V in terminals. Esc cancels.</div>
            </div>
          </div>
        </div>
      </section>

      <!-- VOICE ENGINE (Local Whisper + Cloud STT API Providers) -->
      <section class="page" id="tab-stt">
        <div>
          <div class="page-title">Voice Engine</div>
          <div class="page-subtitle">Run whisper-large-v3-turbo-F16 locally on your GPU or switch to a cloud STT API provider.</div>
        </div>

        <div class="tile">
          <div class="section-heading">Speech Recognition Provider</div>
          <div class="option-grid" id="sttProviderGrid"></div>
        </div>

        <div class="tile" id="localWhisperCard">
          <div class="card-row-header">
            <div>
              <div class="section-heading" style="margin:0;">Local Whisper (whisper.cpp CUDA)</div>
              <div class="caption">Keeps your GGML model warm in GPU VRAM for fast offline transcription.</div>
            </div>
            <button class="btn btn-primary" onclick="testConnection('stt_local')">Warm Up &amp; Test GPU</button>
          </div>
          <div class="field">
            <label>GGML Model File (.bin)</label>
            <div class="row">
              <input type="text" id="localModelPath" placeholder="/home/mark/.local/share/fluidwhisper/models/ggml-large-v3-turbo.bin" />
              <button class="btn btn-secondary" onclick="browseModel()">Browse…</button>
            </div>
          </div>
          <div class="field">
            <label>Discovered Models on Disk</label>
            <div class="row">
              <select id="discoveredModels"></select>
              <button class="btn btn-secondary" onclick="scanModels()">Scan</button>
              <button class="btn btn-secondary" onclick="useDiscoveredModel()">Use</button>
            </div>
          </div>
          <div class="form-row">
            <div>
              <div class="form-label">CUDA GPU Acceleration</div>
              <div class="form-desc">Offload Whisper layers to your NVIDIA GPU</div>
            </div>
            <label class="switch"><input type="checkbox" id="localUseGpu" /><span class="slider"></span></label>
          </div>
          <div class="grid-2" style="margin-top:12px;">
            <div class="field"><label>CPU Threads</label><input type="number" id="localThreads" min="1" max="64" /></div>
            <div class="field"><label>Local Server Port</label><input type="number" id="localPort" min="1024" max="65535" /></div>
          </div>
        </div>

        <div class="tile" id="cloudSttCard" style="display:none;">
          <div class="card-row-header">
            <div>
              <div class="section-heading" style="margin:0;" id="cloudSttTitle">Cloud STT Provider</div>
              <div class="caption">API keys are stored securely in GNOME Keyring.</div>
            </div>
            <button class="btn btn-primary" onclick="testConnection('stt_cloud')">Test Connection</button>
          </div>
          <div class="grid-2">
            <div class="field"><label>Model</label><input type="text" id="cloudSttModel" /></div>
            <div class="field"><label>Base URL</label><input type="text" id="cloudSttUrl" /></div>
          </div>
          <div class="field">
            <label>API Key</label>
            <div class="row">
              <input type="password" id="cloudSttKey" placeholder="Paste API key…" />
              <button class="btn btn-secondary" onclick="toggleSecret('cloudSttKey')">Show</button>
            </div>
          </div>
        </div>

        <div class="tile">
          <div class="section-heading">Recognition Options</div>
          <div class="grid-2">
            <div class="field"><label>Language (auto or ISO code: en, he, es…)</label><input type="text" id="sttLang" /></div>
            <div class="field"><label>Custom Vocabulary / Initial Prompt</label><input type="text" id="sttPrompt" placeholder="Optional names, acronyms, or domain terms" /></div>
          </div>
        </div>
      </section>

      <!-- AI SETTINGS (Cloud & Local LLM Cleanup Providers) -->
      <section class="page" id="tab-cleanup">
        <div>
          <div class="page-title">AI Settings</div>
          <div class="page-subtitle">Optional post-processing to clean up filler words, punctuation, and tone via your own API key or Ollama.</div>
        </div>

        <div class="tile">
          <div class="form-row">
            <div>
              <div class="form-label">Enable AI Text Cleanup</div>
              <div class="form-desc">Automatically polish dictated text before pasting. Falls back to raw text if offline.</div>
            </div>
            <label class="switch"><input type="checkbox" id="cleanupEnabled" /><span class="slider"></span></label>
          </div>
        </div>

        <div class="tile">
          <div class="card-row-header">
            <div class="section-heading" style="margin:0;">AI Provider</div>
            <button class="btn btn-primary" onclick="testConnection('llm')">Test Provider</button>
          </div>
          <div class="option-grid" id="llmProviderGrid" style="margin-bottom:14px;"></div>
          <div class="grid-2">
            <div class="field"><label>Model</label><input type="text" id="llmModel" /></div>
            <div class="field"><label>Base URL</label><input type="text" id="llmUrl" /></div>
          </div>
          <div class="field">
            <label>API Key (leave blank for local Ollama / LM Studio)</label>
            <div class="row">
              <input type="password" id="llmKey" placeholder="Paste API key…" />
              <button class="btn btn-secondary" onclick="toggleSecret('llmKey')">Show</button>
            </div>
          </div>
        </div>

        <div class="tile">
          <div class="section-heading">Cleanup Style</div>
          <div class="field"><label>Preset</label><select id="presetSelect" onchange="onPresetChange()"></select></div>
          <div class="field"><label>System Prompt</label><textarea id="promptEditor"></textarea></div>
        </div>
      </section>

      <!-- HISTORY -->
      <section class="page" id="tab-history">
        <div class="card-row-header" style="margin-bottom:0;">
          <div>
            <div class="page-title">History</div>
            <div class="page-subtitle">Searchable record of your local and cloud dictations.</div>
          </div>
          <button class="btn btn-secondary" onclick="clearHistory()">Clear All</button>
        </div>
        <div class="row">
          <input type="text" id="historySearch" placeholder="Search transcripts…" oninput="refreshHistory()" />
          <button class="btn btn-secondary" onclick="refreshHistory()">Refresh</button>
        </div>
        <div id="historyList" style="display:flex; flex-direction:column; gap:8px;"></div>
      </section>

      <!-- SETTINGS -->
      <section class="page" id="tab-general">
        <div>
          <div class="page-title">Settings</div>
          <div class="page-subtitle">Shortcut, microphone, overlay, paste behavior, and accent color.</div>
        </div>

        <div class="tile">
          <div class="section-heading">Shortcut &amp; Microphone</div>
          <div class="grid-2">
            <div class="field">
              <label>Activation Mode</label>
              <select id="hotkeyMode">
                <option value="push_to_talk">Push-to-Talk (Hold to speak)</option>
                <option value="toggle">Toggle (Press to start / stop)</option>
              </select>
            </div>
            <div class="field"><label>Global Shortcut</label><input type="text" id="hotkeyShortcut" placeholder="ctrl+alt+space or alt_r" /></div>
          </div>
          <div class="field">
            <label>Input Device</label>
            <div class="row">
              <select id="micSelect"></select>
              <button class="btn btn-secondary" onclick="refreshMics()">Refresh</button>
            </div>
          </div>
        </div>

        <div class="tile">
          <div class="section-heading">Overlay &amp; Delivery</div>
          <div class="form-row">
            <div>
              <div class="form-label">Floating Waveform Pill</div>
              <div class="form-desc">Show live audio bars and transcription status on screen</div>
            </div>
            <label class="switch"><input type="checkbox" id="overlayEnabled" /><span class="slider"></span></label>
          </div>
          <div class="form-row">
            <div>
              <div class="form-label">Restore Previous Clipboard</div>
              <div class="form-desc">Keep your prior clipboard content after pasting</div>
            </div>
            <label class="switch"><input type="checkbox" id="restoreClip" /><span class="slider"></span></label>
          </div>
          <div class="grid-2" style="margin-top:12px;">
            <div class="field">
              <label>Overlay Position</label>
              <select id="overlayPosition">
                <option value="bottom">Bottom Center</option>
                <option value="top">Top Center</option>
              </select>
            </div>
            <div class="field"><label>Paste Delay (ms)</label><input type="number" id="pasteDelay" min="10" max="500" /></div>
          </div>
        </div>

        <div class="tile">
          <div class="form-row">
            <div>
              <div class="form-label">Accent Color</div>
              <div class="form-desc">Match your preferred FluidVoice highlight color</div>
            </div>
            <div class="accent-dots" id="accentDots"></div>
          </div>
        </div>
      </section>
    </div>

    <footer class="footer">
      <div id="statusText">Ready</div>
      <button class="btn btn-primary" onclick="saveAll()">Save &amp; Apply</button>
    </footer>
  </main>

<script>/*__QWEBCHANNEL_JS__*/</script>
<script>
const STT_META = [
  { id: "local_whisper", name: "Local Whisper", tag: "CUDA GPU", sub: "whisper-large-v3-turbo-F16" },
  { id: "openai", name: "OpenAI", tag: "API", sub: "gpt-4o-mini-transcribe / whisper-1" },
  { id: "groq", name: "Groq", tag: "Fast API", sub: "whisper-large-v3-turbo" },
  { id: "deepgram", name: "Deepgram", tag: "API", sub: "nova-3 / nova-2" },
  { id: "gemini", name: "Google Gemini", tag: "API", sub: "gemini-2.5-flash" },
  { id: "custom_openai", name: "Custom STT", tag: "OpenAI API", sub: "Self-hosted or compatible URL" },
];

const LLM_META = [
  { id: "openai", name: "OpenAI", tag: "API", sub: "gpt-4o-mini / gpt-4.1" },
  { id: "anthropic", name: "Anthropic", tag: "API", sub: "Claude 3.5 / 4" },
  { id: "gemini", name: "Google Gemini", tag: "API", sub: "gemini-2.5-flash" },
  { id: "groq", name: "Groq", tag: "Fast", sub: "Llama 3.3 70B" },
  { id: "openrouter", name: "OpenRouter", tag: "Multi", sub: "Any hosted model" },
  { id: "custom_openai", name: "Local / Custom", tag: "Ollama", sub: "Ollama / LM Studio / vLLM" },
];

const ACCENTS = [
  { id: "blue", hex: "#1a75ff", soft: "rgba(26, 117, 255, 0.15)" },
  { id: "ice", hex: "#38bdf8", soft: "rgba(56, 189, 248, 0.15)" },
  { id: "green", hex: "#34c759", soft: "rgba(52, 199, 89, 0.15)" },
  { id: "purple", hex: "#8b5cf6", soft: "rgba(139, 92, 246, 0.15)" },
  { id: "amber", hex: "#f59e0b", soft: "rgba(245, 158, 11, 0.15)" },
];

let bridge = null;
let state = null;
let selectedStt = "local_whisper";
let selectedLlm = "openai";
let activeAccent = "ice";
try { activeAccent = localStorage.getItem("fw_accent") || "ice"; } catch (_) {}

function applyAccent(id) {
  const a = ACCENTS.find(x => x.id === id) || ACCENTS[1];
  activeAccent = a.id;
  try { localStorage.setItem("fw_accent", a.id); } catch (_) {}
  document.documentElement.style.setProperty("--accent", a.hex);
  document.documentElement.style.setProperty("--accent-soft", a.soft);
  const wrap = document.getElementById("accentDots");
  if (wrap) {
    wrap.innerHTML = ACCENTS.map(x =>
      `<div class="accent-dot ${x.id === a.id ? "active" : ""}" style="background:${x.hex}" onclick="applyAccent('${x.id}')"></div>`
    ).join("");
  }
}

function setGreeting(name) {
  const h = new Date().getHours();
  const sal = h < 12 ? "Good morning" : (h < 18 ? "Good afternoon" : "Good evening");
  document.getElementById("greetingText").textContent = name ? `${sal}, ${name}.` : `${sal}.`;
}

function switchTab(tab) {
  document.querySelectorAll(".nav-row").forEach(el => el.classList.toggle("active", el.dataset.tab === tab));
  document.querySelectorAll(".page").forEach(el => el.classList.toggle("active", el.id === "tab-" + tab));
  if (tab === "history" || tab === "dashboard") refreshHistory();
}

function setStatus(msg, kind = "") {
  const el = document.getElementById("statusText");
  el.textContent = msg;
  el.className = kind;
}

function toggleSecret(id) {
  const el = document.getElementById(id);
  el.type = el.type === "password" ? "text" : "password";
}

function renderGrids() {
  document.getElementById("sttProviderGrid").innerHTML = STT_META.map(p => `
    <div class="option-card ${p.id === selectedStt ? "selected" : ""}" onclick="selectStt('${p.id}')">
      <div class="option-top"><span class="option-name">${p.name}</span><span class="badge">${p.tag}</span></div>
      <div class="option-sub">${p.sub}</div>
    </div>
  `).join("");

  document.getElementById("llmProviderGrid").innerHTML = LLM_META.map(p => `
    <div class="option-card ${p.id === selectedLlm ? "selected" : ""}" onclick="selectLlm('${p.id}')">
      <div class="option-top"><span class="option-name">${p.name}</span><span class="badge">${p.tag}</span></div>
      <div class="option-sub">${p.sub}</div>
    </div>
  `).join("");
}

function cacheCurrentCloudStt() {
  if (selectedStt !== "local_whisper" && state.config.stt.providers[selectedStt]) {
    state.config.stt.providers[selectedStt].model = document.getElementById("cloudSttModel").value.trim();
    state.config.stt.providers[selectedStt].base_url = document.getElementById("cloudSttUrl").value.trim();
    state.stt_keys[selectedStt] = document.getElementById("cloudSttKey").value;
  }
}

function cacheCurrentLlm() {
  if (state.config.cleanup.providers[selectedLlm]) {
    state.config.cleanup.providers[selectedLlm].model = document.getElementById("llmModel").value.trim();
    state.config.cleanup.providers[selectedLlm].base_url = document.getElementById("llmUrl").value.trim();
    state.llm_keys[selectedLlm] = document.getElementById("llmKey").value;
  }
}

function selectStt(pid) {
  cacheCurrentCloudStt();
  selectedStt = pid;
  renderGrids();
  const isLocal = pid === "local_whisper";
  document.getElementById("localWhisperCard").style.display = isLocal ? "block" : "none";
  document.getElementById("cloudSttCard").style.display = isLocal ? "none" : "block";
  if (!isLocal) {
    const ep = state.config.stt.providers[pid] || { model: "", base_url: "" };
    const meta = STT_META.find(x => x.id === pid);
    document.getElementById("cloudSttTitle").textContent = (meta ? meta.name : pid) + " API Configuration";
    document.getElementById("cloudSttModel").value = ep.model || "";
    document.getElementById("cloudSttUrl").value = ep.base_url || "";
    document.getElementById("cloudSttKey").value = state.stt_keys[pid] || "";
  }
}

function selectLlm(pid) {
  cacheCurrentLlm();
  selectedLlm = pid;
  renderGrids();
  const ep = state.config.cleanup.providers[pid] || { model: "", base_url: "" };
  document.getElementById("llmModel").value = ep.model || "";
  document.getElementById("llmUrl").value = ep.base_url || "";
  document.getElementById("llmKey").value = state.llm_keys[pid] || "";
}

function populateFromState(s) {
  state = s;
  setGreeting(s.user_name || "");
  const c = s.config;
  selectedStt = c.stt.active_provider;
  selectedLlm = c.cleanup.active_provider;

  document.getElementById("localModelPath").value = c.stt.local.model_path || "";
  document.getElementById("localUseGpu").checked = !!c.stt.local.use_gpu;
  document.getElementById("localThreads").value = c.stt.local.threads || 4;
  document.getElementById("localPort").value = c.stt.local.port || 8178;
  document.getElementById("sttLang").value = c.stt.language || "auto";
  document.getElementById("sttPrompt").value = c.stt.initial_prompt || "";

  document.getElementById("cleanupEnabled").checked = !!c.cleanup.enabled;
  const presetSel = document.getElementById("presetSelect");
  presetSel.innerHTML = c.cleanup.presets.map(p => `<option value="${p.id}">${p.name}</option>`).join("");
  presetSel.value = c.cleanup.active_prompt_id;
  onPresetChange();

  document.getElementById("hotkeyMode").value = c.hotkey.mode;
  document.getElementById("hotkeyShortcut").value = c.hotkey.shortcut;
  document.getElementById("overlayEnabled").checked = !!c.overlay.enabled;
  document.getElementById("overlayPosition").value = c.overlay.position;
  document.getElementById("restoreClip").checked = !!c.injection.restore_clipboard;
  document.getElementById("pasteDelay").value = c.injection.paste_delay_ms;

  populateDiscovered(s.discovered_models);
  populateMics(s.mics, c.hotkey.audio_device);
  selectStt(selectedStt);
  selectLlm(selectedLlm);
  updateDashboard();
}

function updateDashboard() {
  const c = state.config;
  const sttMeta = STT_META.find(x => x.id === selectedStt);
  document.getElementById("dashSttBadge").textContent = sttMeta ? sttMeta.name : selectedStt;
  const modelName = selectedStt === "local_whisper"
    ? (c.stt.local.model_path ? c.stt.local.model_path.split("/").pop() : "No model selected")
    : ((c.stt.providers[selectedStt] || {}).model || "");
  document.getElementById("dashSttDesc").textContent =
    selectedStt === "local_whisper" ? `${modelName} · CUDA GPU` : `Cloud API · ${modelName}`;

  document.getElementById("dashLlmBadge").textContent = c.cleanup.enabled ? selectedLlm : "Off";
  document.getElementById("dashLlmDesc").textContent = c.cleanup.enabled
    ? `Polishing with ${(c.cleanup.providers[selectedLlm] || {}).model || selectedLlm}`
    : "Raw dictation output (enable in AI Settings)";

  document.getElementById("dashHotkey").textContent = c.hotkey.shortcut;
  document.getElementById("sidebarEngine").textContent =
    selectedStt === "local_whisper" ? "Local CUDA" : (sttMeta ? sttMeta.name : selectedStt);
}

function populateDiscovered(models) {
  const sel = document.getElementById("discoveredModels");
  if (!models || !models.length) {
    sel.innerHTML = '<option value="">No models auto-detected</option>';
    return;
  }
  sel.innerHTML = models.map(m => `<option value="${m.path}">${m.label}</option>`).join("");
}

function populateMics(mics, current) {
  const sel = document.getElementById("micSelect");
  sel.innerHTML = '<option value="">System Default</option>' +
    (mics || []).map(m => `<option value="${m}">${m}</option>`).join("");
  sel.value = current || "";
}

function onPresetChange() {
  const pid = document.getElementById("presetSelect").value;
  const p = state.config.cleanup.presets.find(x => x.id === pid);
  if (p) document.getElementById("promptEditor").value = p.system_prompt;
}

function collectPayload() {
  cacheCurrentCloudStt();
  cacheCurrentLlm();
  const c = state.config;
  c.stt.active_provider = selectedStt;
  c.stt.language = document.getElementById("sttLang").value.trim() || "auto";
  c.stt.initial_prompt = document.getElementById("sttPrompt").value.trim();
  c.stt.local.model_path = document.getElementById("localModelPath").value.trim();
  c.stt.local.use_gpu = document.getElementById("localUseGpu").checked;
  c.stt.local.threads = parseInt(document.getElementById("localThreads").value || "4", 10);
  c.stt.local.port = parseInt(document.getElementById("localPort").value || "8178", 10);

  c.cleanup.enabled = document.getElementById("cleanupEnabled").checked;
  c.cleanup.active_provider = selectedLlm;
  const presetId = document.getElementById("presetSelect").value || "default";
  c.cleanup.active_prompt_id = presetId;
  const p = c.cleanup.presets.find(x => x.id === presetId);
  if (p) p.system_prompt = document.getElementById("promptEditor").value.trim();

  c.hotkey.mode = document.getElementById("hotkeyMode").value;
  c.hotkey.shortcut = document.getElementById("hotkeyShortcut").value.trim() || "ctrl+alt+space";
  c.hotkey.audio_device = document.getElementById("micSelect").value || null;
  c.overlay.enabled = document.getElementById("overlayEnabled").checked;
  c.overlay.position = document.getElementById("overlayPosition").value;
  c.injection.restore_clipboard = document.getElementById("restoreClip").checked;
  c.injection.paste_delay_ms = parseInt(document.getElementById("pasteDelay").value || "75", 10);

  return { config: c, stt_keys: state.stt_keys, llm_keys: state.llm_keys };
}

function saveAll() {
  if (!bridge) return;
  bridge.saveConfig(JSON.stringify(collectPayload()), resJson => {
    const res = JSON.parse(resJson);
    setStatus(res.message, res.ok ? "ok" : "err");
    updateDashboard();
  });
}

function testConnection(target) {
  if (!bridge) return;
  const payload = collectPayload();
  const realTarget = target === "stt_active"
    ? (selectedStt === "local_whisper" ? "stt_local" : "stt_cloud")
    : target;
  setStatus("Testing connection…");
  bridge.testConnection(realTarget, JSON.stringify(payload));
}

function browseModel() {
  if (!bridge) return;
  bridge.browseModel(document.getElementById("localModelPath").value, path => {
    if (path) document.getElementById("localModelPath").value = path;
  });
}

function scanModels() {
  if (!bridge) return;
  bridge.scanModels(jsonStr => populateDiscovered(JSON.parse(jsonStr)));
}

function useDiscoveredModel() {
  const val = document.getElementById("discoveredModels").value;
  if (val) document.getElementById("localModelPath").value = val;
}

function refreshMics() {
  if (!bridge) return;
  bridge.refreshMics(jsonStr => populateMics(JSON.parse(jsonStr), document.getElementById("micSelect").value));
}

function refreshHistory() {
  if (!bridge) return;
  const q = document.getElementById("historySearch").value || "";
  bridge.listHistory(q, jsonStr => {
    const items = JSON.parse(jsonStr);

    // Update Dashboard stats & recent preview when unfiltered
    if (!q) {
      const todayIso = new Date().toISOString().slice(0, 10);
      let todayWords = 0;
      let latSum = 0;
      items.forEach(it => {
        const w = (it.final_text || "").trim().split(/\s+/).filter(Boolean).length;
        if ((it.created_at || "").startsWith(todayIso)) todayWords += w;
        latSum += it.total_latency_ms || 0;
      });
      document.getElementById("statTodayWords").textContent = todayWords.toLocaleString();
      const mins = Math.round(todayWords / 45);
      document.getElementById("statTimeSaved").textContent = todayWords === 0 ? "0m" : (mins < 1 ? "<1m" : `${mins}m`);
      document.getElementById("statTotalCount").textContent = items.length.toLocaleString();
      document.getElementById("statAvgLatency").textContent =
        items.length ? `${Math.round(latSum / items.length)}ms` : "—";

      const recentWrap = document.getElementById("dashRecentList");
      if (!items.length) {
        recentWrap.innerHTML = '<div class="muted">Press your shortcut to start dictating. Your recent transcripts will appear here.</div>';
      } else {
        recentWrap.innerHTML = items.slice(0, 4).map(it => `
          <div class="hist-row">
            <div class="hist-meta">
              <span>${it.created_at.replace("T", " ").slice(0, 16)} · ${it.stt_provider}</span>
              <span>${Math.round(it.total_latency_ms)}ms</span>
            </div>
            <div class="hist-text" id="dash-hist-${it.id}"></div>
          </div>
        `).join("");
        items.slice(0, 4).forEach(it => { document.getElementById("dash-hist-" + it.id).textContent = it.final_text; });
      }
    }

    const list = document.getElementById("historyList");
    if (!items.length) {
      list.innerHTML = '<div class="tile"><div class="muted">No dictations recorded yet.</div></div>';
      return;
    }
    list.innerHTML = items.map(it => `
      <div class="hist-row">
        <div class="hist-meta">
          <span>${it.created_at.replace("T", " ").slice(0, 19)} · ${it.stt_provider}${it.llm_provider !== "none" ? " → " + it.llm_provider : ""} · ${Math.round(it.total_latency_ms)}ms</span>
          <button class="btn btn-secondary" style="padding:3px 9px; font-size:11.5px;" onclick="copyHist(${it.id})">Copy</button>
        </div>
        <div class="hist-text" id="hist-${it.id}"></div>
      </div>
    `).join("");
    items.forEach(it => { document.getElementById("hist-" + it.id).textContent = it.final_text; });
  });
}

function copyHist(id) {
  const el = document.getElementById("hist-" + id);
  if (el && bridge) bridge.copyText(el.textContent);
  setStatus("Copied to clipboard.", "ok");
}

function clearHistory() {
  if (!bridge) return;
  bridge.clearHistory(() => refreshHistory());
}

applyAccent(activeAccent);

new QWebChannel(qt.webChannelTransport, function(channel) {
  bridge = channel.objects.bridge;
  bridge.testResultReady.connect(function(ok, msg) {
    setStatus(msg, ok ? "ok" : "err");
  });
  bridge.tabRequested.connect(function(tab) {
    switchTab(tab);
  });
  bridge.getState(jsonStr => {
    populateFromState(JSON.parse(jsonStr));
    refreshHistory();
  });
});
</script>
</body>
</html>
"""
