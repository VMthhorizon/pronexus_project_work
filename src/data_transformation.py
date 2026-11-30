import re

import numpy as np
import pandas as pd

from src.data_extraction import extract_datasets

DIPENDENTE_COLUMNS = [
    "id_dipendente",
    "nome",
    "cognome",
    "email",
    "data_di_assunzione",
    "stipendio",
    "id_dipartimento",
]


def pulizia_stipendio(value) -> float:
    if pd.isna(value):
        return np.nan

    string_value = str(value).strip()
    caratteri_giusti = re.sub(r"[^0-9.,-]", "", string_value)
    caratteri_giusti = caratteri_giusti.replace(",", ".")

    try:
        numero = float(caratteri_giusti)
    except ValueError:
        return np.nan

    if "." in caratteri_giusti and len(caratteri_giusti.split(".")[1]) > 2:
        return np.nan

    return round(numero, 2)


def df_cleaning_imputation() -> pd.DataFrame:
    datasets = extract_datasets()
    df = datasets["dipendenti"].copy().drop_duplicates()

    if df.empty:
        print("ATTENZIONE: nessun dato dipendenti estratto.")
        return pd.DataFrame(columns=DIPENDENTE_COLUMNS)

    # DATA CLEANING
    df["id_dipendente"] = (
        pd.to_numeric(df["id_dipendente"], errors="coerce").round(0).astype("Int64")
    )
    df["nome"] = df["nome"].astype("string").str.strip().str.lower().str.capitalize()
    df["cognome"] = (
        df["cognome"].astype("string").str.strip().str.lower().str.capitalize()
    )
    df["email"] = df["email"].astype("string").str.strip().str.lower()
    df["data_di_assunzione"] = pd.to_datetime(
        df["data_di_assunzione"],
        format="mixed",
        errors="coerce",
    )
    df["stipendio"] = df["stipendio"].apply(pulizia_stipendio).astype(float).round(2)
    df["id_dipartimento"] = (
        pd.to_numeric(df["id_dipartimento"], errors="coerce").round(0).astype("Int64")
    )

    # DATA IMPUTATION
    df["nome"] = df["nome"].fillna("Non Specificato")
    df["cognome"] = df["cognome"].fillna("Non Specificato")
    df["email"] = df["email"].fillna("Non Specificato")

    present_cols = [col for col in DIPENDENTE_COLUMNS if col in df.columns]
    return df[present_cols]
