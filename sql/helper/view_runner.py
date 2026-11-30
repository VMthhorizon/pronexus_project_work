from pathlib import Path
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine


def run_view_queries(
    engine: Engine,
    queries_source: Path | list[str],
) -> dict[str, pd.DataFrame]:
    results: dict[str, pd.DataFrame] = {}

    if isinstance(queries_source, Path):
        if not queries_source.exists():
            print(f"[WARN] Cartella query non trovata: {queries_source}")
            return results

        for sql_file in sorted(queries_source.glob("*.sql")):
            sql_text = sql_file.read_text(encoding="utf-8").strip()
            if not sql_text:
                continue

            df = pd.read_sql(text(sql_text), engine)
            results[sql_file.stem] = df

            print(f"\n--- {sql_file.stem} ---")
            print("Nessun dato disponibile." if df.empty else df.to_string(index=False))

    else:
        for view_name in queries_source:
            df = pd.read_sql(text(f"SELECT * FROM {view_name}"), engine)
            results[view_name] = df

            print(f"\n--- {view_name} ---")
            print("Nessun dato disponibile." if df.empty else df.to_string(index=False))

    return results
