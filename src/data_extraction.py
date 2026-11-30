import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()


def read_data(path: Path) -> pd.DataFrame | None:
    match path.suffix.lower():

        case ".csv":
            return pd.read_csv(path)

        case ".json":
            return pd.read_json(path)

        case ".excel":
            return pd.read_excel(path)

        case _:
            print("Formato non supportato")
            return None


def merge_data(input_dir: Path | None = None) -> pd.DataFrame:
    if input_dir is None:
        env_path = os.getenv("INPUT_FILE_PATH")
        if not env_path:
            raise ValueError("Variabile INPUT_FILE_PATH non impostata nel file .env")
        target_dir = Path(env_path)
    else:
        target_dir = input_dir

    target_dir.mkdir(parents=True, exist_ok=True)

    frames: list[pd.DataFrame] = []

    for item in sorted(target_dir.iterdir()):
        if not item.is_file():
            continue

        raw_df = read_data(item)
        if raw_df is not None and not raw_df.empty:
            frames.append(raw_df)

    if not frames:
        return pd.DataFrame()

    return pd.concat(frames, ignore_index=True)
