import os
import pyarrow.parquet as pq
import pandas as pd


def load_file(filepath: str) -> pd.DataFrame:
    try:
        table = pq.read_table(filepath)
        df = table.to_pandas()
        df["event"] = df["event"].apply(
            lambda x: x.decode("utf-8") if isinstance(x, bytes) else str(x)
        )
        return df
    except Exception:
        return pd.DataFrame()


def load_folder(folder: str) -> pd.DataFrame:
    frames = []
    for fname in os.listdir(folder):
        fpath = os.path.join(folder, fname)
        if os.path.isfile(fpath):
            df = load_file(fpath)
            if not df.empty:
                frames.append(df)
    if not frames:
        return pd.DataFrame()
    result = pd.concat(frames, ignore_index=True)
    result["is_bot"] = result["user_id"].apply(lambda x: str(x).strip().isdigit())
    return result


def load_all(data_root: str) -> pd.DataFrame:
    all_frames = []
    for day in sorted(os.listdir(data_root)):
        day_path = os.path.join(data_root, day)
        if os.path.isdir(day_path):
            df = load_folder(day_path)
            if not df.empty:
                df["day"] = day
                all_frames.append(df)
    if not all_frames:
        return pd.DataFrame()
    return pd.concat(all_frames, ignore_index=True)
