import os
import h5py
from datetime import datetime
import numpy as np
from PIL import Image

class StorageManager:
    def __init__(self, argus_root: str, timezone: str):
        self.argus_root = argus_root
        self.timezone = timezone.replace("/", "_")
        self.hdf5_dir = os.path.join(self.argus_root, "data", "grids", "hdf5")
        self.webp_dir = os.path.join(self.argus_root, "data", "grids", "webp")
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
                    # Initialize resizable datasets
                    f.create_dataset("images", shape=(0, 500, 500, 3), maxshape=(None, 500, 500, 3), dtype='uint8')
                    f.create_dataset("timestamps_utc_ns", shape=(0,), maxshape=(None,), dtype='int64')

    def save_snapshot(self, grid_rgb: np.ndarray, utc_ns: int):
        """Save exactly 500x500x3 RGB uint8 array and metadata to daily HDF5 & WebP."""
        self._ensure_daily_file()
        
        # 1. HDF5 Storage
        with h5py.File(self.current_hdf5_path, "a") as f:
            images = f["images"]
            ts = f["timestamps_utc_ns"]
            
            idx = images.shape[0]
            images.resize((idx + 1, 500, 500, 3))
            ts.resize((idx + 1,))
            
            images[idx] = grid_rgb
            ts[idx] = utc_ns
            
        # 2. WebP Art Layer Storage
        snapshot_name = self._get_snapshot_name(utc_ns)
        webp_path = os.path.join(self.webp_dir, f"{snapshot_name}.webp")
        
        img = Image.fromarray(grid_rgb, 'RGB')
        img.save(webp_path, 'WEBP', lossless=True)
        
        return webp_path

