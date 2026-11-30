from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterator

from psycopg2 import Error
from psycopg2.extensions import cursor
from sqlalchemy import text
from sqlalchemy.engine import Engine

from sql.charts.analisi_esplorativa import (
    plot_assunzioni_anno,
    plot_distribuzione_reparto,
    plot_stipendio_medio_reparto,
)
from sql.helper.view_runner import run_view_queries
from src.data_loading import load_df_to_db
from src.data_transformation import df_cleaning_imputation
from src.db_connection import connect_db

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CRUD_DIR = PROJECT_ROOT / "sql" / "crud"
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
        "6 - Aggiorna stipendi assunti nel 2020 (+5%)\n"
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
    load_df_to_db(df=cleaned_df, engine=engine, if_exists="append")

    ensure_views(engine)
    run_view_queries(
        engine,
        [
            "v_stipendio_medio_reparto",
            "v_distribuzione_reparto",
            "v_assunzioni_anno",
        ],
    )

    out_dir = Path("output/charts")
    plot_stipendio_medio_reparto(engine, out_dir / "stipendio_medio_reparto.png")
    plot_distribuzione_reparto(engine, out_dir / "distribuzione_reparto.png")
    plot_assunzioni_anno(engine, out_dir / "assunzioni_anno.png")

    run_menu(engine)


if __name__ == "__main__":
    main()
