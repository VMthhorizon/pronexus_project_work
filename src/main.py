from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterator

import pandas as pd
from psycopg2 import Error
from psycopg2.extensions import cursor
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sqlalchemy import text
from sqlalchemy.engine import Engine
from src.data_loading import salva_dipendenti_puliti_csv

from sql.charts.analisi_esplorativa import (
    plot_assunzioni_anno,
    plot_distribuzione_reparto,
    plot_stipendio_medio_reparto,
)
from sql.helper.view_runner import run_view_queries
from src.data_loading import load_df_to_db
from src.data_transformation import df_cleaning_imputation, valida_dati_dipendenti
from src.db_connection import connect_db
from src.ml_report import genera_report_ml
from src.openai_implementation import interroga_hr_con_ai

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CRUD_DIR = PROJECT_ROOT / "sql" / "crud"
SQL_DIR = PROJECT_ROOT / "sql"
OUTPUT_DIR = PROJECT_ROOT / "output"
VIEWS_CANDIDATE_DIRS = [
    PROJECT_ROOT / "sql" / "view",
    PROJECT_ROOT / "sql",
]


def load_crud_query(name: str) -> str:
    sql_path = CRUD_DIR / f"{name}.sql"
    return sql_path.read_text(encoding="utf-8").strip()


def ensure_views(engine: Engine) -> None:
    sql_files: list[Path] = []
    for base_dir in VIEWS_CANDIDATE_DIRS:
        if base_dir.exists():
            found = sorted(base_dir.glob("v_*.sql"))
            if found:
                sql_files = found
                break

    if not sql_files:
        print("[WARN] Nessun file v_*.sql trovato per creare/aggiornare le viste.")
        return

    with engine.begin() as conn:
        for sql_file in sql_files:
            sql_text = sql_file.read_text(encoding="utf-8").strip()
            if sql_text:
                conn.execute(text(sql_text))


def run_advanced_sql_queries(engine: Engine) -> None:
    sql_file = SQL_DIR / "query_analitiche_avanzate.sql"
    if not sql_file.exists():
        print("[WARN] File query_analitiche_avanzate.sql non trovato.")
        return

    raw_sql = sql_file.read_text(encoding="utf-8").strip()
    statements = [stmt.strip() for stmt in raw_sql.split(";") if stmt.strip()]

    with engine.connect() as conn:
        for idx, stmt in enumerate(statements, start=1):
            df_res = pd.read_sql(text(stmt), conn)
            print(f"\n--- Query analitica avanzata #{idx} ---")
            print(df_res.to_string(index=False))


def run_ml_report_pipeline(engine: Engine, out_dir: Path) -> None:
    query_ml = """
    SELECT
        emp.id_dipendente,
        emp.data_di_assunzione,
        emp.stipendio,
        COALESCE(d.reparto, 'Non assegnato') AS reparto
    FROM dipendente AS emp
    LEFT JOIN dipartimento AS d
        ON emp.id_dipartimento = d.id_dipartimento
    WHERE emp.stipendio IS NOT NULL
      AND emp.data_di_assunzione IS NOT NULL;
    """
    df_ml = pd.read_sql(text(query_ml), engine)
    if len(df_ml) < 4:
        print("[WARN] Dati insufficienti per addestrare il modello ML.")
        return

    oggi = pd.Timestamp.today().normalize()
    df_ml["data_di_assunzione"] = pd.to_datetime(df_ml["data_di_assunzione"])
    df_ml["anzianita_anni"] = (
        (oggi - df_ml["data_di_assunzione"]).dt.days / 365.25
    ).round(2)

    mediana_stipendio = float(df_ml["stipendio"].median())
    y = (df_ml["stipendio"] > mediana_stipendio).astype(int)
    X = pd.get_dummies(
        df_ml[["reparto", "anzianita_anni"]],
        columns=["reparto"],
        drop_first=True,
        dtype=int,
    )

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.30,
        random_state=42,
        stratify=y if y.nunique() > 1 else None,
    )

    model = LogisticRegression(random_state=42)
    model.fit(X_train, y_train)

    report_path = out_dir / "report_modello_ml.txt"
    report_text = genera_report_ml(
        model=model,
        X_train=X_train,
        X_test=X_test,
        y_train=y_train,
        y_test=y_test,
        feature_names=X.columns,
        mediana_stipendio=mediana_stipendio,
        output_path=report_path,
    )
    print(f"\nReport ML salvato in: {report_path}")
    print(report_text)


@contextmanager
def db_cursor(engine: Engine | None = None, commit: bool = False) -> Iterator[cursor]:
    db_engine = engine or connect_db()
    conn = db_engine.raw_connection()
    cur: cursor | None = None
    try:
        cur = conn.cursor()
        yield cur
        if commit:
            conn.commit()
    except Error as err:
        if commit:
            conn.rollback()
            print(f"ERRORE DB: {err} | Rollback effettuato")
        else:
            print(f"ERRORE DB: {err}")
        raise
    finally:
        if cur:
            cur.close()
        conn.close()


def dipendenti_reparto(engine: Engine) -> None:
    reparto = input("Inserisci un reparto: ").strip()
    query = load_crud_query("dipendenti_reparto")
    try:
        with db_cursor(engine) as cur:
            cur.execute(query, (reparto,))
            risultati = cur.fetchall()

        if not risultati:
            print("Nessun risultato trovato!")
            return

        for rep, nome, cognome in risultati:
            print(f"Reparto: {rep} | Nome: {nome} | Cognome: {cognome}")
    except Error:
        pass


def aggiungi_dipendente(engine: Engine) -> None:
    nome = input("Nome del dipendente: ").strip().upper()
    cognome = input("Cognome del dipendente: ").strip().upper()
    email = input("Email del dipendente: ").strip().upper()
    data_raw = input("Data di assunzione (DD-MM-YYYY): ").strip()

    try:
        data_assunzione = datetime.strptime(data_raw, "%d-%m-%Y").date().isoformat()
        stipendio = float(input("Stipendio: ").strip())
        id_dipartimento = int(input("ID dipartimento: ").strip())
    except ValueError as err:
        print(f"Input non valido: {err}")
        return

    query = load_crud_query("aggiungi_dipendente")
    try:
        with db_cursor(engine, commit=True) as cur:
            cur.execute(
                query,
                (nome, cognome, email, data_assunzione, stipendio, id_dipartimento),
            )
        print("Dipendente aggiunto correttamente.")
    except Error:
        pass


def cerca_dipendente(engine: Engine) -> None:
    cognome_input = input("Inserisci il cognome da cercare: ").strip()
    query = load_crud_query("cerca_dipendente")
    try:
        with db_cursor(engine) as cur:
            cur.execute(query, (f"%{cognome_input}%",))
            risultati = cur.fetchall()

        if not risultati:
            print("Nessun dipendente trovato.")
            return

        for id_dip, nome, cognome, stipendio, reparto in risultati:
            print(
                f"ID: {id_dip} | Nome: {nome} | Cognome: {cognome} | "
                f"Reparto: {reparto} | Stipendio: {stipendio}"
            )
    except Error:
        pass


def ordina_dipendenti(engine: Engine) -> None:
    query = load_crud_query("ordina_dipendenti")
    try:
        with db_cursor(engine) as cur:
            cur.execute(query)
            risultati = cur.fetchall()

        if not risultati:
            print("Nessun dipendente presente.")
            return

        for id_dip, nome, cognome, reparto in risultati:
            print(
                f"ID: {id_dip} | Nome: {nome} | Cognome: {cognome} | Reparto: {reparto}"
            )
    except Error:
        pass


def media_stipendi(engine: Engine) -> None:
    query = load_crud_query("media_stipendi")
    try:
        with db_cursor(engine) as cur:
            cur.execute(query)
            risultati = cur.fetchall()

        for reparto, media in risultati:
            print(f"Reparto: {reparto} | Media Stipendi: {media}")
    except Error:
        pass


def update_stipendi(engine: Engine) -> None:
    query = load_crud_query("update_stipendi")
    try:
        with db_cursor(engine, commit=True) as cur:
            cur.execute(query, (1.05, "2020-01-01", "2020-12-31"))
            aggiornati = cur.rowcount
        print(
            f"Stipendi aggiornati per i dipendenti assunti nel 2020 ({aggiornati} righe)."
        )
    except Error:
        pass


def build_menu_actions(engine: Engine) -> dict[int, Callable[[], None]]:
    return {
        1: lambda: aggiungi_dipendente(engine),
        2: lambda: cerca_dipendente(engine),
        3: lambda: ordina_dipendenti(engine),
        4: lambda: dipendenti_reparto(engine),
        5: lambda: media_stipendi(engine),
        6: lambda: update_stipendi(engine),
        7: interroga_hr_con_ai,
    }


def run_menu(engine: Engine) -> None:
    menu_actions = build_menu_actions(engine)
    prompt = (
        "\nInserisci:\n"
        "1 - Aggiungi un nuovo dipendente\n"
        "2 - Cerca un dipendente tramite cognome\n"
        "3 - Visualizza dipendenti e relativo reparto\n"
        "4 - Cerca i dipendenti di un reparto\n"
        "5 - Media stipendi per reparto\n"
        "6 - Aggiorna stipendi assunti nel 2020 del 5%\n"
        "7 - Richiedi dei dati in merito alle risorse dell'azienda relative ai dipendenti\n"
        "0 - Esci\n> "
    )
    while True:
        try:
            scelta = int(input(prompt).strip())
        except ValueError as err:
            print(f"Valore inserito non valido: {err}")
            continue

        if scelta == 0:
            break

        action = menu_actions.get(scelta)
        if action:
            action()
        else:
            print("Scelta non valida.")


def main() -> None:
    engine = connect_db()

    cleaned_df = df_cleaning_imputation()
    ids_dept = set(
        pd.read_sql(text("SELECT id_dipartimento FROM dipartimento"), engine)[
            "id_dipartimento"
        ]
        .dropna()
        .astype(int)
    )
    validated_df, avvisi = valida_dati_dipendenti(cleaned_df, ids_dept)
    salva_dipendenti_puliti_csv(validated_df, OUTPUT_DIR)
    for avviso in avvisi:
        print(f"[AVVISO ETL] {avviso}")

    load_df_to_db(df=validated_df, engine=engine, if_exists="append")

    ensure_views(engine)
    run_view_queries(
        engine,
        [
            "v_stipendio_medio_reparto",
            "v_distribuzione_reparto",
            "v_assunzioni_anno",
        ],
    )
    run_advanced_sql_queries(engine)

    charts_dir = OUTPUT_DIR / "charts"
    plot_stipendio_medio_reparto(engine, charts_dir / "stipendio_medio_reparto.png")
    plot_distribuzione_reparto(engine, charts_dir / "distribuzione_reparto.png")
    plot_assunzioni_anno(engine, charts_dir / "assunzioni_anno.png")

    run_ml_report_pipeline(engine, OUTPUT_DIR)

    run_menu(engine)


if __name__ == "__main__":
    main()
