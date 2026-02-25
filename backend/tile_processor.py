import math
import logging
from typing import List, Dict, Any

def process_fetcher_results_to_tiles(fetchers: List, results: List[Dict], semantic_metrics: List[Dict], source_filter: str = None) -> List[Dict]:
    """
    Process fetcher results into tiles for the semantic map, exactly like API testing.

    Args:
        fetchers: List of fetcher instances
        results: List of fetcher results (from get_value())
        semantic_metrics: List of metrics from semantic_map.yaml
        source_filter: Optional source filter (for individual API testing)

    Returns:
        List of tile dictionaries with region, color, label, etc.
    """
    # Filter metrics if source filter is provided
    if source_filter:
        target_metrics = [m for m in semantic_metrics if m.get("source", "").upper() == source_filter.upper()]
    else:
        target_metrics = semantic_metrics

    # Create mapping from metric name to fetcher result
    fetcher_results = {}
    for f, res in zip(fetchers, results):
        fetcher_results[f.name] = res

    mapped_metrics = []

    # Process each metric in the semantic map - ENSURE ALL METRICS GET TILES
    for m in target_metrics:
        name = m.get("name")
        vital = " [VITAL]" if m.get("vital") else ""
        coords = m.get('region', [0, 0, 0, 0])

        # Get result for this metric
        res = fetcher_results.get(name)
        if not res:
            # Critical: No fetcher was created for this metric - this is a bug
            error_msg = f"CRITICAL: No fetcher created for metric {name}"
            logging.error(error_msg)
            res = {"status": "error", "error": error_msg}

        val_str = "Error/Offline"
        hex_color = "#333333"
        trend = "stable"

        if res.get("status") in ["success", "cached"]:
            data = res.get("data", {})
            if isinstance(data, dict):
                price = data.get("price", 0.0)
                change = data.get("change", 0.0)

                if change > 0: trend = "up"
                elif change < 0: trend = "down"

                safe_val = price if price != 0.0 else float(data.get("value", 0.0))

                if price:
                    val_str = f"${price:,.2f}"
                    if change:
                        val_str += f" ({change:+.2f}%)"
                else:
                    val_str = str(data.get("value", "OK"))

                # 3-Channel Thermal Encoding for Vision Transformer Data
                c_map = max(-10.0, min(10.0, float(change)))

                r_val = 0
                g_val = 0

                if c_map < 0:
                    r_val = int((abs(c_map) / 10.0) * 200) + 55
                elif c_map > 0:
                    g_val = int((c_map / 10.0) * 200) + 55

                # Log base 10 algorithm compressing multi-million assets cleanly to 0-255 bounds
                safe_magnitude = max(0.0, float(safe_val))
                b_val = min(255, max(30, int(math.log10(safe_magnitude + 1) * 35)))

                if change == 0.0 and price == 0.0 and safe_val > 0:
                    # Data structures with ONLY absolute value (like FRED/On-Chain) -> draw purples/blues
                    r_val = int((math.log10(safe_magnitude + 1) / 10.0) * 200) + 50

                hex_color = f"#{r_val:02x}{g_val:02x}{b_val:02x}"
            else:
                val_str = "Data OK"
                hex_color = "#00ff41"
        else:
            # Create detailed error message
            error_type = res.get("status", "unknown")
            error_msg = res.get("error", "Unknown error")

            val_str = f"ERROR: {error_msg[:50]}"
            hex_color = "#ff0000"  # Bright red for errors

            # Log detailed error information
            if error_type == "cached":
                logging.info(f"PIPELINE CACHE - Metric: {name}, Using cached data (Rate limited)")
            else:
                logging.warning(f"PIPELINE ERROR - Metric: {name}, Status: {error_type}, Error: {error_msg}")

        metric_payload = {
            "label": f"{name}{vital}: {val_str}",
            "region": coords,
            "color": hex_color,
            "trend": trend
        }

        if res.get("status") == "success" and isinstance(res.get("data", {}), dict) and "open" in res.get("data", {}):
            metric_payload["ohlc"] = {
                "open": res.get("data").get("open", 0.0),
                "high": res.get("data").get("high", 0.0),
                "low": res.get("data").get("low", 0.0),
                "close": res.get("data").get("close", res.get("data").get("price", 0.0))
            }

        mapped_metrics.append(metric_payload)

    return mapped_metrics

def create_rgb_grid_from_tiles(tiles: List[Dict], grid_size: tuple = (500, 500)) -> 'np.ndarray':
    """
    Convert tile data into a RGB grid for storage/visualization.

    Args:
        tiles: List of tile dictionaries with region and color
        grid_size: Size of the output grid (width, height)

    Returns:
        RGB numpy array of shape (height, width, 3)
    """
    import numpy as np

    width, height = grid_size
    rgb_grid = np.zeros((height, width, 3), dtype=np.uint8)

    for tile in tiles:
        region = tile.get('region', [0, 0, 0, 0])
        if len(region) >= 4:
            x1, x2, y1, y2 = region[:4]

            # Ensure coordinates are within bounds
            x1, x2 = max(0, min(x1, width)), max(0, min(x2, width))
            y1, y2 = max(0, min(y1, height)), max(0, min(y2, height))

            if x2 > x1 and y2 > y1:
                # Parse hex color
                color_hex = tile.get('color', '#333333')
                if color_hex.startswith('#') and len(color_hex) == 7:
                    try:
                        r = int(color_hex[1:3], 16)
                        g = int(color_hex[3:5], 16)
                        b = int(color_hex[5:7], 16)

                        # Fill the tile region with the color
                        rgb_grid[y1:y2, x1:x2] = [r, g, b]
                    except ValueError:
                        # Invalid color, use gray
                        rgb_grid[y1:y2, x1:x2] = [128, 128, 128]

    return rgb_grid