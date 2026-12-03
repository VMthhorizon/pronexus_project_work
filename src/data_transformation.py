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


def valida_dati_dipendenti(
    df: pd.DataFrame,
    ids_dipartimento_validi: set[int] | None = None,
) -> tuple[pd.DataFrame, list[str]]:
    avvisi: list[str] = []
    colonne_richieste = {
        "id_dipendente",
        "nome",
        "cognome",
        "data_di_assunzione",
        "stipendio",
        "id_dipartimento",
    }
    mancanti = colonne_richieste - set(df.columns)
    if mancanti:
        raise ValueError(f"Colonne mancanti nei dati estratti: {sorted(mancanti)}")

    pulito = df.copy()

    n_duplicati = int(pulito.duplicated(subset=["id_dipendente"]).sum())
    if n_duplicati > 0:
        avvisi.append(
            f"Trovati {n_duplicati} record duplicati su 'id_dipendente': mantenuta l'ultima occorrenza."
        )
        pulito = pulito.drop_duplicates(subset=["id_dipendente"], keep="last")

    soglia_stipendio_max = 7000
    stipendi_num = pd.to_numeric(pulito["stipendio"], errors="coerce")
    mask_stipendio_non_valido = stipendi_num.notna() & (
        (stipendi_num <= 0) | (stipendi_num >= soglia_stipendio_max)
    )
    if mask_stipendio_non_valido.any():
        count_bad = int(mask_stipendio_non_valido.sum())
        avvisi.append(
            f"Trovati {count_bad} dipendenti con stipendio <= 0 o >= {soglia_stipendio_max:g}: impostati a NaN."
        )
        pulito.loc[mask_stipendio_non_valido, "stipendio"] = None

    oggi = pd.Timestamp.today().normalize()
    date_assunzione = pd.to_datetime(pulito["data_di_assunzione"], errors="coerce")
    mask_data_futura = date_assunzione.notna() & (date_assunzione > oggi)
    if mask_data_futura.any():
        count_fut = int(mask_data_futura.sum())
        avvisi.append(
            f"Trovate {count_fut} date di assunzione future (> {oggi.date()}): impostate a NaT."
        )
        pulito.loc[mask_data_futura, "data_di_assunzione"] = pd.NaT

    if ids_dipartimento_validi is not None:
        mask_dept_ignoto = pulito["id_dipartimento"].notna() & (
            ~pulito["id_dipartimento"].isin(ids_dipartimento_validi)
        )
        if mask_dept_ignoto.any():
            count_dept = int(mask_dept_ignoto.sum())
            avvisi.append(
                f"Rimossi {count_dept} record con 'id_dipartimento' assente nella tabella dipartimento."
            )
            pulito = pulito[~mask_dept_ignoto].copy()

    return pulito, avvisi
