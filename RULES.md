# A.R.G.U.S RULES.md — Absolute Source of Truth

This file is immutable. No agent or AI may modify it unless the user explicitly says: "update RULES.md with ..."

1. Semantic grid layout is sacred.
2. Storage priority: daily HDF5 (primary), WebP art layer, WebDataset export.
3. Collection starts ONLY on user button click.
4. Interval and timer fully user-configurable.
5. Dataset size and live grid always visible with beautiful graphics.
6. All code heavily commented (financial + technical).
7. Logging and error handling production-grade.
8. Phase 1 scope: data pipeline + storage + UI only.
9. SECURITY: API keys use SecretStr, never logged raw, .env inside ARGUS_ROOT only.
10. ALL data and keys live exclusively in user-chosen ARGUS_ROOT.
11. Every snapshot uses canonical UTC nanosecond timestamp + rich metadata for perfect synchronization.
12. Naming convention: argus_YYYYMMDD_HHMMSSNNNNNNNNN_[TZ] using USER'S LOCAL TIMEZONE.
13. Labeling & metadata MUST be GENERAL & FLEXIBLE for many models on same data.
14. HDF5 contains raw + normalized metrics table so ANY model type can be trained (vision, tabular, time-series sequences, multimodal, etc.).
15. Dedicated transformers/ module must allow on-demand export to Parquet, sliding-window sequences, multimodal tensors, etc. from the single HDF5 source of truth.
