"""
LILA BLACK — Test Suite
Run: python test_cases.py
Tests coordinate conversion, event decoding, bot detection,
map filtering, and pixel bounds validation.
"""

import numpy as np
import pandas as pd


# ─── Constants (mirrored from app.py) ─────────────────────────────────────────

MAP_SIZE = 1024

MAP_CONFIG = {
    "AmbroseValley": {"scale": 900,  "origin_x": -370, "origin_z": -473},
    "GrandRift":     {"scale": 581,  "origin_x": -290, "origin_z": -290},
    "Lockdown":      {"scale": 1000, "origin_x": -500, "origin_z": -500},
}


# ─── Logic under test (copied from app.py so tests are self-contained) ────────

def safe_decode(val):
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="replace")
    return str(val)


def compute_pixels(df):
    df = df.copy()
    px_list, py_list = [], []
    for _, row in df.iterrows():
        cfg = MAP_CONFIG.get(str(row["map_id"]).strip())
        if cfg is None:
            px_list.append(np.nan)
            py_list.append(np.nan)
            continue
        try:
            x, z = float(row["x"]), float(row["z"])
            u = (x - cfg["origin_x"]) / cfg["scale"]
            v = (z - cfg["origin_z"]) / cfg["scale"]
            px_list.append(u * MAP_SIZE)
            py_list.append((1.0 - v) * MAP_SIZE)
        except (TypeError, ValueError):
            px_list.append(np.nan)
            py_list.append(np.nan)
    df["pixel_x"] = px_list
    df["pixel_y"] = py_list
    return df


# ─── Tests ────────────────────────────────────────────────────────────────────

def test_coordinate_conversion_ambrose():
    """README example: x=-301.45, z=-355.55 on AmbroseValley → pixel(~78, ~890)"""
    df = pd.DataFrame([{"map_id": "AmbroseValley", "x": -301.45, "z": -355.55}])
    result = compute_pixels(df)
    px, py = result["pixel_x"].iloc[0], result["pixel_y"].iloc[0]

    assert 70 < px < 90,  f"pixel_x out of range: {px:.2f}"
    assert 870 < py < 910, f"pixel_y out of range: {py:.2f}"
    print(f"  AmbroseValley coord test    PASSED  (pixel_x={px:.1f}, pixel_y={py:.1f})")


def test_coordinate_conversion_grandrift():
    """Centre of GrandRift (origin) should map to roughly pixel (512, 512)"""
    cx = MAP_CONFIG["GrandRift"]["origin_x"] + MAP_CONFIG["GrandRift"]["scale"] * 0.5
    cz = MAP_CONFIG["GrandRift"]["origin_z"] + MAP_CONFIG["GrandRift"]["scale"] * 0.5
    df = pd.DataFrame([{"map_id": "GrandRift", "x": cx, "z": cz}])
    result = compute_pixels(df)
    px, py = result["pixel_x"].iloc[0], result["pixel_y"].iloc[0]

    assert 490 < px < 540, f"pixel_x out of range: {px:.2f}"
    assert 490 < py < 540, f"pixel_y out of range: {py:.2f}"
    print(f"  GrandRift centre test       PASSED  (pixel_x={px:.1f}, pixel_y={py:.1f})")


def test_coordinate_conversion_lockdown():
    """Centre of Lockdown should also map close to (512, 512)"""
    cx = MAP_CONFIG["Lockdown"]["origin_x"] + MAP_CONFIG["Lockdown"]["scale"] * 0.5
    cz = MAP_CONFIG["Lockdown"]["origin_z"] + MAP_CONFIG["Lockdown"]["scale"] * 0.5
    df = pd.DataFrame([{"map_id": "Lockdown", "x": cx, "z": cz}])
    result = compute_pixels(df)
    px, py = result["pixel_x"].iloc[0], result["pixel_y"].iloc[0]

    assert 490 < px < 540, f"pixel_x out of range: {px:.2f}"
    assert 490 < py < 540, f"pixel_y out of range: {py:.2f}"
    print(f"  Lockdown centre test        PASSED  (pixel_x={px:.1f}, pixel_y={py:.1f})")


def test_y_axis_inversion():
    """
    A point at the top of the map (high z) should have a LOW pixel_y (near 0).
    A point at the bottom (low z) should have a HIGH pixel_y (near 1024).
    This confirms the Y-flip is correct.
    """
    cfg = MAP_CONFIG["AmbroseValley"]
    z_top    = cfg["origin_z"] + cfg["scale"] * 0.95   # near top of map
    z_bottom = cfg["origin_z"] + cfg["scale"] * 0.05   # near bottom

    df = pd.DataFrame([
        {"map_id": "AmbroseValley", "x": 0.0, "z": z_top},
        {"map_id": "AmbroseValley", "x": 0.0, "z": z_bottom},
    ])
    result = compute_pixels(df)
    py_top    = result["pixel_y"].iloc[0]
    py_bottom = result["pixel_y"].iloc[1]

    assert py_top < py_bottom, (
        f"Y-inversion broken: top={py_top:.1f} should be less than bottom={py_bottom:.1f}"
    )
    print(f"  Y-axis inversion test       PASSED  (top_py={py_top:.1f} < bottom_py={py_bottom:.1f})")


def test_unknown_map_returns_nan():
    """Rows with an unrecognised map_id should produce NaN pixel coords, not crash."""
    df = pd.DataFrame([{"map_id": "UnknownMap", "x": 100.0, "z": 100.0}])
    result = compute_pixels(df)

    assert np.isnan(result["pixel_x"].iloc[0]), "Expected NaN for unknown map"
    assert np.isnan(result["pixel_y"].iloc[0]), "Expected NaN for unknown map"
    print(f"  Unknown map NaN test        PASSED")


def test_event_decoding_bytes():
    """Binary event values (as stored in parquet) must decode to clean strings."""
    cases = [b"Kill", b"Position", b"BotKilled", b"KilledByStorm", b"Loot"]
    for raw_val in cases:
        decoded = safe_decode(raw_val)
        assert isinstance(decoded, str),        f"Expected str, got {type(decoded)}"
        assert decoded == raw_val.decode(),      f"Mismatch: {decoded!r}"
        assert not decoded.startswith("b'"),     f"Still looks like bytes repr: {decoded!r}"
    print(f"  Event bytes decoding test   PASSED  ({len(cases)} event types)")


def test_event_decoding_already_string():
    """If event is already a string (e.g. after a previous decode), safe_decode must not corrupt it."""
    for val in ["Kill", "Position", "Loot"]:
        assert safe_decode(val) == val, f"safe_decode mutated already-decoded string: {val!r}"
    print(f"  Event string passthrough    PASSED")


def test_bot_detection():
    """Numeric user_id → bot. UUID user_id → human."""
    bots   = ["1440", "382", "9999"]
    humans = [
        "f4e072fa-b7af-4761-b567-1d95b7ad0108",
        "6f42b799-f465-4bdd-bb0a-bc9d8afbe807",
        "9b57f008-2bc2-4957-8401-9ce028b67957",
    ]
    for uid in bots:
        assert str(uid).strip().isdigit(),      f"Should be bot: {uid!r}"
    for uid in humans:
        assert not str(uid).strip().isdigit(),  f"Should be human: {uid!r}"
    print(f"  Bot detection test          PASSED  ({len(bots)} bots, {len(humans)} humans)")


def test_pixel_bounds_all_maps():
    """
    Map corner coordinates should stay within [0, MAP_SIZE].
    Tests all 4 corners of every map.
    """
    for map_id, cfg in MAP_CONFIG.items():
        ox, oz = cfg["origin_x"], cfg["origin_z"]
        sc = cfg["scale"]
        corners = [
            (ox,      oz),
            (ox + sc, oz),
            (ox,      oz + sc),
            (ox + sc, oz + sc),
        ]
        df = pd.DataFrame([{"map_id": map_id, "x": x, "z": z} for x, z in corners])
        result = compute_pixels(df)
        for i, (px, py) in enumerate(zip(result["pixel_x"], result["pixel_y"])):
            assert -1 <= px <= MAP_SIZE + 1, f"{map_id} corner {i}: pixel_x={px:.1f} out of bounds"
            assert -1 <= py <= MAP_SIZE + 1, f"{map_id} corner {i}: pixel_y={py:.1f} out of bounds"
    print(f"  Pixel bounds test           PASSED  (all corners of all 3 maps)")


def test_map_filter():
    """Filtering by map_id should only return rows for that map."""
    df = pd.DataFrame([
        {"map_id": "AmbroseValley", "event": "Kill",     "x": 100.0, "z": 100.0},
        {"map_id": "GrandRift",     "event": "Position", "x": 50.0,  "z": 50.0},
        {"map_id": "Lockdown",      "event": "Loot",     "x": 0.0,   "z": 0.0},
    ])
    for map_id in MAP_CONFIG.keys():
        filtered = df[df["map_id"] == map_id]
        assert len(filtered) == 1,               f"Expected 1 row for {map_id}, got {len(filtered)}"
        assert filtered["map_id"].iloc[0] == map_id
    print(f"  Map filter test             PASSED")


def test_multiple_rows_batch():
    """compute_pixels should handle a realistic batch of rows without errors."""
    np.random.seed(42)
    cfg = MAP_CONFIG["AmbroseValley"]
    n = 500
    xs = np.random.uniform(cfg["origin_x"], cfg["origin_x"] + cfg["scale"], n)
    zs = np.random.uniform(cfg["origin_z"], cfg["origin_z"] + cfg["scale"], n)
    df = pd.DataFrame({"map_id": "AmbroseValley", "x": xs, "z": zs})
    result = compute_pixels(df)

    assert result["pixel_x"].isna().sum() == 0, "Unexpected NaNs in pixel_x"
    assert result["pixel_y"].isna().sum() == 0, "Unexpected NaNs in pixel_y"
    assert result["pixel_x"].between(0, MAP_SIZE).all(), "pixel_x out of [0, 1024]"
    assert result["pixel_y"].between(0, MAP_SIZE).all(), "pixel_y out of [0, 1024]"
    print(f"  Batch conversion test       PASSED  ({n} rows, all in bounds)")


# ─── Runner ───────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    tests = [
        test_coordinate_conversion_ambrose,
        test_coordinate_conversion_grandrift,
        test_coordinate_conversion_lockdown,
        test_y_axis_inversion,
        test_unknown_map_returns_nan,
        test_event_decoding_bytes,
        test_event_decoding_already_string,
        test_bot_detection,
        test_pixel_bounds_all_maps,
        test_map_filter,
        test_multiple_rows_batch,
    ]

    print("\nLILA BLACK — Test Suite")
    print("=" * 50)

    passed, failed = 0, []
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"  {test.__name__:<35} FAILED  → {e}")
            failed.append(test.__name__)

    print("=" * 50)
    print(f"\n{passed}/{len(tests)} tests passed", end="")
    if failed:
        print(f"  |  {len(failed)} failed: {', '.join(failed)}")
    else:
        print("  ✓  All clear\n")