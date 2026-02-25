# Project: A.R.G.U.S (Autonomous Real-time Grid Understanding System)

**Story**: In Greek mythology, Argus Panoptes was the giant with 100 eyes covering his entire body — many always open, never sleeping, the ultimate all-seeing guardian. This system compresses 150,000+ live market signals into one 500×500 visual “body” where every pixel is an eye.

## Target Architecture

```mermaid
graph TD
    UI[Streamlit UI & Config]
    subgraph ARGUS_ROOT[User-Chosen ARGUS_ROOT Folder]
        ENV[.env - Masked API Keys]
        CONF[argus_config.yaml]
        DATA[data/grids]
        HDF5[hdf5/]
        WEBP[webp/ & full_png/]
        MP4[timelapses/]
        LOGS[logs/]
    end
    UI -- Initializes Timezone & Path --> ARGUS_ROOT
    UI -- Exports Data via UI --> TRANSFORMERS

## Configuration

All A.R.G.U.S settings are centralized in `argus_config.yaml`. This follows the DRY principle - no hardcoded values anywhere in the codebase.

### Key Settings:
- `argus_root`: Root directory for all data storage
- `api_connections`: Your API keys for data sources (keep secure!)
- `interval_seconds`: Data collection interval (default: 60)
- `max_failure_threshold_percent`: Max API failure rate before skipping collection (default: 10.0)
- `preferred_timezone`: Your timezone for timestamps
- `storage_hdf5_subdir`: HDF5 storage subdirectory (default: "data/grids/hdf5")
- `storage_webp_subdir`: WebP image storage subdirectory (default: "data/grids/webp")

The system loads all configuration from this single file. Never hardcode paths or settings in the code.
    
    COLLECTOR[Async Data Pipeline]
    STORE[Storage Manager]
    COLLECTOR -- Stores 10s synced datasets --> STORE
    STORE -- Writes Canonical --> HDF5
    STORE -- Generates Art --> WEBP
    STORE -- Logs to --> LOGS
    
    subgraph TRANSFORMERS[transformers/ Module]
        TAB[export_tabular.py]
        SEQ[export_sequences.py]
        MULTI[export_multimodal.py]
        MAP[export_feature_map.py]
    end
    HDF5 -- "Single Source of Truth" --> TRANSFORMERS
    TAB -- Exports Parquet --> ML/XGBoost
    SEQ -- Exports .npz sliding-window --> LSTMs/Transformers
    MULTI -- Exports Tensors --> ViTs
```

## Scope - Phase 1 Final Refinement
Build the core synchronized, timezone-aware pipeline. Generate the single-source-of-truth HDF5 schema (`/images`, `/metrics_raw`, `/metrics_norm`, etc.). Provide a robust data transformation layer turning a single day of data into Vision, Tabular, or Sequential vectors instantly without data duplication. 

## Universal Model Compatibility
The 500x500 synchronized layout isn't just an art project. The exact state is rigorously captured in UTC nanoseconds and recorded to an extremely descriptive daily HDF5 file. Via the `transformers/` suite, researchers can export:
- Flat feature matrices for Tabular models (XGBoost).
- Sliding-window sequences for Time-Series models (GRU, TFT).
- Image grids for Vision Transformers (Swin, ViT).
