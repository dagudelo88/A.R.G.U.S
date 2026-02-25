import os
import h5py
from datetime import datetime
import numpy as np
from PIL import Image
import json
from typing import Dict, List, Any

class StorageManager:
    def __init__(self, settings):
        self.settings = settings
        self.timezone = settings.preferred_timezone.replace("/", "_")
        self.hdf5_dir = settings.hdf5_dir
        self.webp_dir = settings.webp_dir
        os.makedirs(self.hdf5_dir, exist_ok=True)
        os.makedirs(self.webp_dir, exist_ok=True)
        self.current_hdf5_path = None
    
    def _get_daily_filename(self) -> str:
        now = datetime.now()
        date_str = now.strftime("%Y%m%d")
        return f"argus_{date_str}_[{self.timezone}].hdf5"
        
    def _get_snapshot_name(self, utc_ns: int) -> str:
        now = datetime.now()
        timestamp_str = now.strftime("%Y%m%d_%H%M%S%f") + "000" # nanoseconds approx
        return f"argus_{timestamp_str}_[{self.timezone}]"
        
    def _ensure_daily_file(self):
        filename = self._get_daily_filename()
        filepath = os.path.join(self.hdf5_dir, filename)

        if self.current_hdf5_path != filepath:
            self.current_hdf5_path = filepath
            if not os.path.exists(filepath):
                with h5py.File(filepath, "w") as f:
                    # Visual data (existing)
                    f.create_dataset("images", shape=(0, 500, 500, 3), maxshape=(None, 500, 500, 3), dtype='uint8')
                    f.create_dataset("timestamps_utc_ns", shape=(0,), maxshape=(None,), dtype='int64')

                    # Raw API data for ML training
                    dt = h5py.special_dtype(vlen=str)  # Variable-length strings for JSON
                    f.create_dataset("raw_metrics_json", shape=(0,), maxshape=(None,), dtype=dt)
                    f.create_dataset("fetcher_results_json", shape=(0,), maxshape=(None,), dtype=dt)

                    # Structured numerical data
                    f.create_dataset("numerical_features", shape=(0, 400), maxshape=(None, 400), dtype='float32')
                    f.create_dataset("categorical_labels", shape=(0, 400), maxshape=(None, 400), dtype='int32')

                    # Metadata
                    f.create_dataset("snapshot_metadata", shape=(0,), maxshape=(None,), dtype=dt)

    def save_snapshot(self, grid_rgb: np.ndarray, utc_ns: int, raw_metrics: List[Dict] = None, fetcher_results: List[Dict] = None, metadata: Dict = None):
        """
        Save visual grid and raw API data for comprehensive ML training.

        Args:
            grid_rgb: 500x500x3 RGB grid for visual models
            utc_ns: UTC timestamp in nanoseconds
            raw_metrics: List of processed metric tiles (400 items)
            fetcher_results: List of raw fetcher results (up to 400 items)
            metadata: Additional snapshot metadata
        """
        self._ensure_daily_file()

        # 1. HDF5 Storage
        with h5py.File(self.current_hdf5_path, "a") as f:
            images = f["images"]
            ts = f["timestamps_utc_ns"]

            idx = images.shape[0]

            # Resize all datasets
            images.resize((idx + 1, 500, 500, 3))
            ts.resize((idx + 1,))

            # Store visual data
            images[idx] = grid_rgb
            ts[idx] = utc_ns

            # Store raw API data for ML training
            if raw_metrics:
                raw_json_ds = f["raw_metrics_json"]
                raw_json_ds.resize((idx + 1,))
                raw_json_ds[idx] = json.dumps(raw_metrics)

            if fetcher_results:
                fetcher_json_ds = f["fetcher_results_json"]
                fetcher_json_ds.resize((idx + 1,))
                fetcher_json_ds[idx] = json.dumps(fetcher_results)

            # Store numerical features (extract from raw_metrics)
            if raw_metrics:
                num_features_ds = f["numerical_features"]
                num_features_ds.resize((idx + 1, 400))

                # Extract numerical features from tiles
                features = self._extract_numerical_features(raw_metrics)
                num_features_ds[idx] = features

                # Store categorical labels (success/error status)
                cat_labels_ds = f["categorical_labels"]
                cat_labels_ds.resize((idx + 1, 400))

                labels = self._extract_categorical_labels(raw_metrics)
                cat_labels_ds[idx] = labels

            # Store metadata
            if metadata:
                meta_ds = f["snapshot_metadata"]
                meta_ds.resize((idx + 1,))
                meta_ds[idx] = json.dumps(metadata)

        # 2. WebP Art Layer Storage
        snapshot_name = self._get_snapshot_name(utc_ns)
        webp_path = os.path.join(self.settings.argus_root, f"{snapshot_name}.webp")

        img = Image.fromarray(grid_rgb, 'RGB')
        img.save(webp_path, 'WEBP', lossless=True)

        return webp_path

    def _extract_numerical_features(self, raw_metrics: List[Dict]) -> np.ndarray:
        """Extract numerical features from metric tiles for ML training."""
        features = np.zeros(400, dtype=np.float32)

        for i, metric in enumerate(raw_metrics):
            if i >= 400:  # Safety check
                break

            # Extract various numerical signals
            color = metric.get('color', '#333333')
            if color.startswith('#') and len(color) == 7:
                try:
                    # RGB values as features
                    r = int(color[1:3], 16) / 255.0
                    g = int(color[3:5], 16) / 255.0
                    b = int(color[5:7], 16) / 255.0

                    # Combine RGB into feature vector
                    features[i] = (r + g + b) / 3.0  # Average intensity
                except ValueError:
                    features[i] = 0.0

        return features

    def _extract_categorical_labels(self, raw_metrics: List[Dict]) -> np.ndarray:
        """Extract categorical labels (success/error status) from metrics."""
        labels = np.zeros(400, dtype=np.int32)

        for i, metric in enumerate(raw_metrics):
            if i >= 400:  # Safety check
                break

            # 0 = success, 1 = error
            color = metric.get('color', '#333333')
            labels[i] = 1 if color.startswith('#ff') else 0  # Red colors = errors

        return labels

    def export_ml_dataset(self, output_path: str, format: str = "parquet"):
        """
        Export stored data in ML-friendly formats for training.

        Args:
            output_path: Path to save the exported data
            format: Export format ('parquet', 'csv', 'json', 'numpy')
        """
        import pandas as pd

        if not os.path.exists(self.current_hdf5_path):
            raise FileNotFoundError(f"No data file found: {self.current_hdf5_path}")

        with h5py.File(self.current_hdf5_path, "r") as f:
            timestamps = f["timestamps_utc_ns"][:]
            num_samples = len(timestamps)

            # Collect all data
            data_rows = []

            for i in range(num_samples):
                row = {
                    "timestamp_utc_ns": timestamps[i],
                    "datetime": datetime.fromtimestamp(timestamps[i] / 1e9).isoformat(),
                }

                # Add raw metrics if available
                if "raw_metrics_json" in f and i < len(f["raw_metrics_json"]):
                    try:
                        metrics_json = f["raw_metrics_json"][i]
                        if isinstance(metrics_json, bytes):
                            metrics_json = metrics_json.decode('utf-8')
                        metrics = json.loads(metrics_json)
                        row["metrics"] = metrics
                    except:
                        row["metrics"] = None

                # Add numerical features
                if "numerical_features" in f and i < f["numerical_features"].shape[0]:
                    features = f["numerical_features"][i]
                    for j, feat in enumerate(features):
                        row[f"feature_{j}"] = feat

                # Add categorical labels
                if "categorical_labels" in f and i < f["categorical_labels"].shape[0]:
                    labels = f["categorical_labels"][i]
                    for j, label in enumerate(labels):
                        row[f"label_{j}"] = label

                # Add metadata
                if "snapshot_metadata" in f and i < len(f["snapshot_metadata"]):
                    try:
                        meta_json = f["snapshot_metadata"][i]
                        if isinstance(meta_json, bytes):
                            meta_json = meta_json.decode('utf-8')
                        metadata = json.loads(meta_json)
                        row["metadata"] = metadata
                    except:
                        row["metadata"] = None

                data_rows.append(row)

        df = pd.DataFrame(data_rows)

        # Export in requested format
        if format == "parquet":
            df.to_parquet(output_path, index=False)
        elif format == "csv":
            df.to_csv(output_path, index=False)
        elif format == "json":
            df.to_json(output_path, orient="records", indent=2)
        elif format == "numpy":
            # Save as compressed numpy arrays
            np.savez_compressed(output_path,
                              timestamps=timestamps,
                              numerical_features=f["numerical_features"][:] if "numerical_features" in f else None,
                              categorical_labels=f["categorical_labels"][:] if "categorical_labels" in f else None)
        else:
            raise ValueError(f"Unsupported format: {format}")

        print(f"Exported {num_samples} samples to {output_path} in {format} format")

    def get_raw_data_summary(self) -> Dict[str, Any]:
        """Get summary statistics of stored raw data."""
        if not self.current_hdf5_path or not os.path.exists(self.current_hdf5_path):
            return {"error": "No data file available"}

        with h5py.File(self.current_hdf5_path, "r") as f:
            summary = {
                "total_snapshots": len(f["timestamps_utc_ns"]),
                "datasets_available": list(f.keys()),
                "file_size_mb": os.path.getsize(self.current_hdf5_path) / (1024 * 1024),
            }

            if "numerical_features" in f:
                summary["feature_dimensions"] = f["numerical_features"].shape
                summary["feature_dtype"] = str(f["numerical_features"].dtype)

            if "categorical_labels" in f:
                summary["label_dimensions"] = f["categorical_labels"].shape
                summary["label_dtype"] = str(f["categorical_labels"].dtype)

            # Sample timestamps
            if len(f["timestamps_utc_ns"]) > 0:
                timestamps = f["timestamps_utc_ns"]
                summary["time_range"] = {
                    "start": datetime.fromtimestamp(timestamps[0] / 1e9).isoformat(),
                    "end": datetime.fromtimestamp(timestamps[-1] / 1e9).isoformat(),
                }

        return summary

