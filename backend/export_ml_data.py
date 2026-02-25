#!/usr/bin/env python3
"""
A.R.G.U.S ML Data Export Utility

Exports stored raw API data and visual grids for ML model training.

Usage:
    python export_ml_data.py --format parquet --date 20240225
    python export_ml_data.py --format csv --summary
    python export_ml_data.py --format numpy --all
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from storage_manager import StorageManager
from config_manager import load_settings

def main():
    parser = argparse.ArgumentParser(description="Export A.R.G.U.S data for ML training")
    parser.add_argument("--format", choices=["parquet", "csv", "json", "numpy"],
                       default="parquet", help="Export format")
    parser.add_argument("--date", help="Specific date (YYYYMMDD) or 'latest'")
    parser.add_argument("--summary", action="store_true", help="Show data summary only")
    parser.add_argument("--all", action="store_true", help="Export all available dates")
    parser.add_argument("--output-dir", help="Custom output directory")

    args = parser.parse_args()

    # Load config and setup storage
    settings = load_settings()
    storage = StorageManager(settings)
    argus_root = settings.argus_root

    if args.summary:
        print("🔍 A.R.G.U.S Data Summary")
        print("=" * 50)
        summary = storage.get_raw_data_summary()

        if "error" in summary:
            print(f"❌ Error: {summary['error']}")
            return

        print(f"📊 Total Snapshots: {summary['total_snapshots']}")
        print(".2f")
        print(f"📁 Available Datasets: {', '.join(summary['datasets_available'])}")

        if "feature_dimensions" in summary:
            print(f"🧠 Feature Dimensions: {summary['feature_dimensions']}")
            print(f"🏷️  Label Dimensions: {summary.get('label_dimensions', 'N/A')}")

        if "time_range" in summary:
            print(f"⏰ Time Range: {summary['time_range']['start']} → {summary['time_range']['end']}")

        return

    # Determine output directory
    output_dir = args.output_dir or os.path.join(settings.argus_root, "data", "exports")
    os.makedirs(output_dir, exist_ok=True)

    if args.all:
        # Export all available HDF5 files
        hdf5_dir = settings.hdf5_dir
        if os.path.exists(hdf5_dir):
            hdf5_files = [f for f in os.listdir(hdf5_dir) if f.endswith('.hdf5')]
            print(f"📦 Exporting {len(hdf5_files)} data files...")

            for hdf5_file in sorted(hdf5_files):
                date_part = hdf5_file.split('_')[1]  # Extract date from filename
                storage.current_hdf5_path = os.path.join(hdf5_dir, hdf5_file)

                output_filename = f"argus_ml_data_{date_part}.{args.format}"
                output_path = os.path.join(output_dir, output_filename)

                try:
                    storage.export_ml_dataset(output_path, args.format)
                    print(f"✅ Exported {date_part}")
                except Exception as e:
                    print(f"❌ Failed {date_part}: {e}")
        else:
            print("❌ No HDF5 data directory found")
    else:
        # Export specific date or latest
        if args.date == "latest" or not args.date:
            # Find latest HDF5 file
            hdf5_dir = settings.hdf5_dir
            if os.path.exists(hdf5_dir):
                hdf5_files = sorted([f for f in os.listdir(hdf5_dir) if f.endswith('.hdf5')])
                if hdf5_files:
                    latest_file = hdf5_files[-1]
                    storage.current_hdf5_path = os.path.join(hdf5_dir, latest_file)
                    date_part = latest_file.split('_')[1]
                else:
                    print("❌ No HDF5 files found")
                    return
            else:
                print("❌ No HDF5 directory found")
                return
        else:
            date_part = args.date
            hdf5_filename = f"argus_{date_part}_[{timezone.replace('/', '_')}].hdf5"
            storage.current_hdf5_path = os.path.join(settings.hdf5_dir, hdf5_filename)

        output_filename = f"argus_ml_data_{date_part}.{args.format}"
        output_path = os.path.join(output_dir, output_filename)

        print(f"📤 Exporting data from {date_part} to {output_path}")
        try:
            storage.export_ml_dataset(output_path, args.format)
            print("✅ Export completed successfully!"            print(f"📁 Output: {output_path}")
        except Exception as e:
            print(f"❌ Export failed: {e}")

if __name__ == "__main__":
    main()