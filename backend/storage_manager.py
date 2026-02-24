import os
import h5py
from datetime import datetime
import numpy as np

class StorageManager:
    def __init__(self, argus_root: str, timezone: str):
        self.argus_root = argus_root
        self.timezone = timezone
        self.hdf5_dir = os.path.join(self.argus_root, "data", "grids", "hdf5")
        os.makedirs(self.hdf5_dir, exist_ok=True)
    
    def _get_daily_filename(self) -> str:
        now = datetime.now()
        timestamp_str = now.strftime("%Y%m%d_%H%M%S%f") + "000" # nanoseconds approx
        tz_str = self.timezone.replace("/", "_")
        return f"argus_{timestamp_str}_[{tz_str}].hdf5"
        
    def init_daily_file(self):
        filename = self._get_daily_filename()
        filepath = os.path.join(self.hdf5_dir, filename)
        with h5py.File(filepath, "w") as f:
            f.create_group("images")
            f.create_group("metrics_raw")
            f.create_group("metrics_norm")
            f.create_group("timestamps_utc_ns")
            f.create_group("targets")
            f.create_group("manual_labels")
        return filepath
