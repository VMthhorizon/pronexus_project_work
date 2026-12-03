import pandas as pd
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Engine
from pathlib import Path
from datetime import datetime

from src.data_transformation import DIPENDENTE_COLUMNS, df_cleaning_imputation
from src.db_connection import connect_db


def _prepare_for_sql(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[col]):
            out[col] = out[col].dt.to_pydatetime()
            out[col] = out[col].astype("object").where(pd.notna(out[col]), None)
        elif str(out[col].dtype) in {"Int64", "string", "Float64"}:
            out[col] = out[col].astype("object").where(out[col].notna(), None)
        else:
            out[col] = out[col].astype("object").where(pd.notna(out[col]), None)
    return out


def _upsert_dipendenti(conn, df_ready: pd.DataFrame, table) -> None:
    records = df_ready.to_dict(orient="records")
    if not records:
        return

    stmt = insert(table).values(records)
    update_cols = {
        col.name: stmt.excluded[col.name]
        for col in table.columns
        if col.name != "id_dipendente"
    }
    upsert_stmt = stmt.on_conflict_do_update(
        index_elements=["id_dipendente"],
        set_=update_cols,
    )
    conn.execute(upsert_stmt)


def load_df_to_db(
    df: pd.DataFrame | None = None,
    engine: Engine | None = None,
    if_exists: str = "append",
) -> None:
    db_engine = engine or connect_db()
    df_pulito = df if df is not None else df_cleaning_imputation()

    if df_pulito is None or df_pulito.empty:
        print("Nessun dato da caricare sul DB: DataFrame vuoto.")
        return

    cols_to_load = [c for c in DIPENDENTE_COLUMNS if c in df_pulito.columns]
    df_ready = _prepare_for_sql(df_pulito[cols_to_load])

    try:
        with db_engine.begin() as conn:
            if if_exists == "append" and "id_dipendente" in df_ready.columns:
                from sqlalchemy import MetaData, Table

                metadata = MetaData()
                dipendente_tbl = Table("dipendente", metadata, autoload_with=conn)
                has_pk_or_unique = any(
                    "id_dipendente" in [c.name for c in idx.columns]
                    for idx in dipendente_tbl.indexes
                    if idx.unique
                ) or (
                    dipendente_tbl.primary_key is not None
                    and [c.name for c in dipendente_tbl.primary_key.columns]
                    == ["id_dipendente"]
                )

                if has_pk_or_unique:
                    _upsert_dipendenti(conn, df_ready, dipendente_tbl)
                    print("Dati caricati/aggiornati sul DB con successo (upsert)!")
                    return

            df_ready.to_sql(
                name="dipendente",
                con=conn,
                if_exists=if_exists,
                index=False,
            )
            print("Dati caricati al DB con successo!")

    except Exception as e:
        print(f"ERRORE di connessione o scrittura: {e}")


def salva_dipendenti_puliti_csv(
    df: pd.DataFrame,
    output_dir: Path,
    base_name: str = "dipendenti_corretti",
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = output_dir / f"{base_name}_{timestamp}.csv"

    counter = 1
    while file_path.exists():
        file_path = output_dir / f"{base_name}_{timestamp}_{counter}.csv"
        counter += 1

    df.to_csv(file_path, index=False, encoding="utf-8")
    return file_path
