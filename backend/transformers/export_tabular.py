import h5py

def export_tabular(hdf5_path: str, output_path: str):
    """
    Export raw/normalized metrics from HDF5 to Parquet for Tabular models like XGBoost.
    """
    pass

def export_sequences(hdf5_path: str, output_path: str, window_size: int = 60):
    """
    Export sliding windows to .npz for Time-Series models like GRU/TFT.
    """
    pass

def export_multimodal(hdf5_path: str, output_path: str):
    """
    Export Vision grids + Tabular metrics to Tensors for ViTs.
    """
    pass
