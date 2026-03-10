MAP_CONFIG = {
    "AmbroseValley": {"scale": 900, "origin_x": -370, "origin_z": -473},
    "GrandRift":     {"scale": 581, "origin_x": -290, "origin_z": -290},
    "Lockdown":      {"scale": 1000, "origin_x": -500, "origin_z": -500},
}

MINIMAP_SIZE = 1024  # We always work in 0–1024 space


def world_to_pixel(x: float, z: float, map_id: str):
    cfg = MAP_CONFIG.get(map_id)
    if cfg is None:
        return (0, 0)
    u = (x - cfg["origin_x"]) / cfg["scale"]
    v = (z - cfg["origin_z"]) / cfg["scale"]
    px = u * MINIMAP_SIZE
    py = (1 - v) * MINIMAP_SIZE
    return (px, py)


def apply_coords(df):
    import pandas as pd
    if df.empty:
        return df
    coords = df.apply(
        lambda row: world_to_pixel(row["x"], row["z"], row["map_id"]), axis=1
    )
    df = df.copy()
    df["pixel_x"] = [c[0] for c in coords]
    df["pixel_y"] = [c[1] for c in coords]
    return df
