**A.R.G.U.S — Autonomous Real-time Grid Understanding System**  
**Product Requirements Document (PRD)**  
**Version 1.2**  
**Date:** February 24, 2026  
**Author:** Murcilui (with Grok synthesis)  
**Status:** Approved for Phase 1 Implementation  

---

### 1. Executive Summary

**A.R.G.U.S** is a personal, private, local-first data-collection platform that transforms live global financial markets into a synchronized, semantically rich 500×500 visual “market portrait” **every configurable interval starting at 10 seconds** (5-second increments).

The system captures **~150,000+ real-time and derived metrics** across crypto, equities, ETFs, forex, commodities, macro rates, on-chain, sentiment, news, and Google Trends.  

All data is stored in a **single canonical HDF5 base file** (the eternal source of truth) that can be transformed on-demand into any format needed for training vision, tabular, time-series, multimodal, or future models.

The UI is a **beautiful local Vite + React web app** (never deployed, runs at `http://localhost:5173`). Everything lives in a single user-chosen `ARGUS_ROOT` folder. **No hard-coded values anywhere.**

**Core design principle for 24/7 operation:** Default interval = **10 seconds**, configurable in 5-second steps. The system **never saves incomplete snapshots** when vital information is missing. Instead it skips the entire cycle, waits for the next scheduled update, and keeps the user fully informed with clear visual and log feedback.

---

### 2. Objectives & Intent

**Core Objective**  
Build the most reusable, perfectly synchronized, visually interpretable financial microstructure dataset engine that runs **24/7 sustainably** while producing **only high-integrity data** and hypnotic visual art.

**Deeper Intent**  
Markets are complex adaptive systems. A single missing vital signal (e.g., current BTC price or 10y yield) corrupts the entire snapshot for any downstream model. ARGUS therefore follows a strict “all-or-nothing for vital data” philosophy: incomplete snapshots are **never** written to HDF5. This guarantees every frame in your dataset is scientifically trustworthy, while the system continues running seamlessly and informs you instantly so you can act (restart an API, check your internet, etc.).

---

### 3. Scope — Phase 1 (In Scope)

- Full async data pipeline with **configurable update interval** (default 10 s, steps of 5 s)
- Semantic 500×500×3 RGB grid renderer (100 % populated **only** when all vital metrics are present)
- User-local timezone handling (default America/Bogota)
- Configuration-driven system (zero hard-coded values)
- Secure key storage + connection testing
- **Strict incomplete-data protection + user notification**
- Graceful error handling & structured logging
- HDF5 base storage + on-demand transformation layer
- Beautiful local Vite + React UI (dark cyberpunk)
- Daily WebP art layer + MP4 timelapses
- Labeling foundation + flexible multi-horizon targets

---

### 4. Non-Functional Requirements (Updated for Integrity)

- Runs 100 % locally
- **Update Interval**  
  Default: **10 seconds**  
  Configurable in **5-second increments**: 5 s, 10 s, 15 s, …, 60 s  
  (chosen to stay well below all API rate limits for true 24/7 operation)
- **Incomplete-Data Rule (new in v1.2 — non-negotiable)**  
  - If **any vital metric** is missing after retries, the entire snapshot is **skipped** (no HDF5 write, no art file, no timelapse entry).  
  - The system waits for the next scheduled interval and tries again.  
  - User is **always informed** immediately via UI (neon-red banner + toast + grid overlay) and log entry.  
  - Non-vital metrics may use last-known-good cache (with visual dimming), but vital ones cause full skip.
- **Rate-Limit Management**  
  Intelligent throttling, circuit breakers, exponential back-off with jitter.  
  Goal: zero hard rate-limit errors over weeks/months.

---

### 5. Vital vs Non-Vital Metrics (Defined in Config)

In `semantic_map.yaml` every metric has a new required flag:

```yaml
metrics:
  - name: "btc_price"
    source: "binance"
    grid_region: [150, 200, 150, 200]
    vital: true          # ← causes full skip if missing
    rgb_encoding: ...
  - name: "10y_yield"
    vital: true
  - name: "google_trends_bitcoin"
    vital: false         # can fallback to cache
```

**Default vital metrics (editable by user):**
- BTC price, futures, funding rate, open interest
- 10y Treasury yield, DXY
- Major on-chain flows (exchange netflow, LTH supply)
- SPY / QQQ last price
- Fear & Greed Index

This list lives in the semantic map — fully user-configurable.

---

### 6. Error Handling & Backup Strategy (v1.2)

**For Vital Metrics (strict protection):**
1. Attempt fetch with retries (max 3 attempts, exponential back-off 1–4 s).
2. If still missing → **skip entire snapshot**.
3. Do **not** write anything to HDF5 or art layer.
4. Show clear UI notification:
   - Large neon-red banner at top: “Snapshot skipped at 05:12:34 COT — Vital API offline (Binance)”
   - Toast notification with exact missing metrics
   - Grid shows last successful frame with “SKIPPED” overlay
5. Log entry (structured + human-readable): timestamp, missing metrics, retry details.
6. System continues normal scheduling — next attempt in exactly 10 s (or configured interval).

**For Non-Vital Metrics:**
- Use last-known-good value (cached with age in metadata).
- Dim the corresponding grid region slightly (alpha 0.6) + small warning icon.
- Still log the issue but do not skip the snapshot.

**Backups / Fallbacks:**
- Per-metric cache (24 h rolling window) for non-vital data.
- Optional “emergency fallback sources” defined in semantic_map.yaml (e.g., if Binance down, try Coinbase via CCXT as secondary for BTC price — user configurable).
- All fallback attempts are logged and shown in UI.

This design ensures your dataset contains **only complete, high-integrity frames** while the system runs continuously 24/7.

---

### 7. Data Sources & Full Metrics Mapping

(unchanged from v1.1 — full table of categories, sources, tickers, and derived metrics remains exactly as previously defined)

---

### 8. Semantic Grid Layout & Population Rules

The grid is **always** rendered at exactly 500×500×3.  
Only when **all vital metrics** are present is the snapshot saved.  
When a skip occurs, the UI continues showing the last successful grid with clear “SKIPPED” status.

---

### 9. Configuration System

`argus_config.yaml` now includes:
```yaml
interval_seconds: 10
max_runtime_hours: 0
preferred_timezone: America/Bogota
vital_skip_enabled: true          # can be toggled (for testing)
```

`semantic_map.yaml` defines every metric + vital flag + fallback rules.

---

### 10. API Key Management & Connection Testing

(unchanged — “Test Connections” button now also validates vital metrics specifically and shows “Vital OK” / “Vital missing” status.)

---

### 11. Data Naming & Storage Conventions

**Only complete snapshots** are written.  
Skipped cycles leave no trace in HDF5 or art folders (clean dataset forever).

**Base File:** `ARGUS_ROOT/data/grids/hdf5/argus_YYYY-MM-DD.h5`  
**Art Files:** only created for successful snapshots.

All transformations read exclusively from the HDF5 base file.

---

### 12. Technical Stack & Launcher

(unchanged — FastAPI backend + Vite/React frontend + `python run.py` launcher)

---

### 13. Success Criteria for Phase 1 (v1.2)

1. User can set interval = 10 s and change in 5 s steps
2. System runs 24+ hours continuously
3. When a vital API fails → snapshot is cleanly skipped, user is clearly informed in UI + logs, no incomplete data is saved
4. Non-vital failures use cache gracefully with visual feedback
5. 500×500 grid updates smoothly on every successful cycle
6. HDF5 contains only complete frames with full metadata
7. Daily timelapse MP4 contains only successful snapshots

---

**This PRD v1.2 is now the absolute source of truth** for implementation alongside `RULES.md`.  

The “skip on vital missing + always inform user” rule is locked in — your dataset will remain perfectly clean and trustworthy forever.

---

**Next Step**  
I can give you the **updated Antigravity prompt** (v1.2 ready) that incorporates this exact error-handling logic, or we can add a Mermaid diagram to this PRD, or create the exact `semantic_map.yaml.example` file.

Just say the word and we continue building ARGUS exactly as you envision it — a guardian that never compromises data quality and always keeps you in the loop.

What would you like next? 🚀