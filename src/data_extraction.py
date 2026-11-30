import os
from pathlib import Path

from dotenv import load_dotenv
import pandas as pd

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def read_data(path: Path) -> pd.DataFrame | None:
    match path.suffix.lower():
        case ".csv":
            return pd.read_csv(path, sep=None, engine="python")
        case ".json":
            return pd.read_json(path)
        case ".xlsx" | ".xls":
            return pd.read_excel(path)
        case _:
            print(f"Formato non supportato per il file: {path.name}")
            return None


def get_input_dir(input_dir: Path | None = None) -> Path:
    if input_dir is not None:
        return input_dir

    env_path = os.getenv("INPUT_FILE_PATH")
    if not env_path:
        raise ValueError("Variabile INPUT_FILE_PATH non impostata nel file .env")

    raw_path = (
        Path(env_path.strip().lstrip("/\\"))
        if env_path.strip() in {"/data", "\\data", "/output", "\\output"}
        else Path(env_path.strip())
    )
    return raw_path if raw_path.is_absolute() else PROJECT_ROOT / raw_path


def extract_datasets(input_dir: Path | None = None) -> dict[str, pd.DataFrame]:
    target_dir = get_input_dir(input_dir)
    if not target_dir.exists() or not target_dir.is_dir():
        print(f"Cartella di input non trovata o non valida: {target_dir}")
        return {"dipartimenti": pd.DataFrame(), "dipendenti": pd.DataFrame()}

    dipartimenti_frames: list[pd.DataFrame] = []
    dipendenti_frames: list[pd.DataFrame] = []

    for item in sorted(target_dir.iterdir()):
        if not item.is_file():
            continue

        raw_df = read_data(item)
        if raw_df is None or raw_df.empty:
            continue

        cols = set(raw_df.columns)
        if {"reparto", "sede", "budget"}.issubset(cols):
            dipartimenti_frames.append(raw_df)
        elif {"nome", "cognome", "stipendio"}.issubset(cols):
            dipendenti_frames.append(raw_df)

    return {
        "dipartimenti": (
            pd.concat(dipartimenti_frames, ignore_index=True)
            if dipartimenti_frames
            else pd.DataFrame()
        ),
        "dipendenti": (
            pd.concat(dipendenti_frames, ignore_index=True)
            if dipendenti_frames
            else pd.DataFrame()
        ),
    }


def merge_data(input_dir: Path | None = None) -> pd.DataFrame:
    datasets = extract_datasets(input_dir)
    frames = [df for df in datasets.values() if not df.empty]
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)
