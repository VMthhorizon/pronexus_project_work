from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

from psycopg2 import Error
from psycopg2.extensions import connection, cursor

from data_loading import load_df_to_db
from data_transformation import df_cleaning_imputation
from db_connection import connect_db, get_psycopg2_connection  # adatta al tuo modulo
from sql.charts import (
    plot_assunzioni_anno,
    plot_distribuzione_reparto,
    plot_stipendio_medio_reparto,
)
from sql.helper.view_runner import run_view_queries

CRUD_DIR = Path(__file__).resolve().parent.parent / "sql" / "crud"


def load_crud_query(name: str) -> str:
    sql_path = CRUD_DIR / f"{name}.sql"
    return sql_path.read_text(encoding="utf-8").strip()


@contextmanager
def db_cursor(commit: bool = False) -> Iterator[cursor]:
    conn: connection | None = None
    cur: cursor | None = None
    try:
        conn = get_psycopg2_connection()
        cur = conn.cursor()
        yield cur
        if commit:
            conn.commit()
    except Error as err:
        if conn and commit:
            conn.rollback()
            print(f"ERRORE DB: {err} | Rollback effettuato")
        else:
            print(f"ERRORE DB: {err}")
        raise
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


def dipendenti_reparto() -> None:
    reparto = input("Inserisci un reparto: ").strip()
    query = load_crud_query("dipendenti_reparto")
    try:
        with db_cursor() as cur:
            cur.execute(query, (reparto,))
            risultati = cur.fetchall()

        if not risultati:
            print("Nessun risultato trovato!")
            return

        for rep, nome, cognome in risultati:
            print(f"Reparto: {rep} | Nome: {nome} | Cognome: {cognome}")
    except Error:
        pass


def aggiungi_dipendente() -> None:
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
        with db_cursor(commit=True) as cur:
            cur.execute(
                query,
                (nome, cognome, email, data_assunzione, stipendio, id_dipartimento),
            )
        print("Dipendente aggiunto correttamente.")
    except Error:
        pass


def cerca_dipendente() -> None:
    cognome_input = input("Inserisci il cognome da cercare: ").strip()
    query = load_crud_query("cerca_dipendente")
    try:
        with db_cursor() as cur:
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


def ordina_dipendenti() -> None:
    query = load_crud_query("ordina_dipendenti")
    try:
        with db_cursor() as cur:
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


def media_stipendi() -> None:
    query = load_crud_query("media_stipendi")
    try:
        with db_cursor() as cur:
            cur.execute(query)
            risultati = cur.fetchall()

        for reparto, media in risultati:
            print(f"Reparto: {reparto} | Media Stipendi: {media}")
    except Error:
        pass


def update_stipendi() -> None:
    query = load_crud_query("update_stipendi")
    try:
        with db_cursor(commit=True) as cur:
            cur.execute(query, (1.05, "2020-01-01", "2020-12-31"))
            aggiornati = cur.rowcount
        print(
            f"Stipendi aggiornati per i dipendenti assunti nel 2020 ({aggiornati} righe)."
        )
    except Error:
        pass


MENU_ACTIONS = {
    1: aggiungi_dipendente,
    2: cerca_dipendente,
    3: ordina_dipendenti,
    4: dipendenti_reparto,
    5: media_stipendi,
    6: update_stipendi,
}


def run_menu() -> None:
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

        action = MENU_ACTIONS.get(scelta)
        if action:
            action()
        else:
            print("Scelta non valida.")


def main() -> None:
    engine = connect_db()

    cleaned_df = df_cleaning_imputation()
    load_df_to_db(df=cleaned_df, engine=engine, if_exists="append")

    view_dfs = run_view_queries(
        engine,
        [
            "v_stipendio_medio_reparto",
            "v_distribuzione_reparto",
            "v_assunzioni_anno",
        ],
    )

    out_dir = Path("output/charts")
    plot_stipendio_medio_reparto(
        view_dfs["v_stipendio_medio_reparto"], out_dir / "stipendio_medio_reparto.png"
    )
    plot_distribuzione_reparto(
        view_dfs["v_distribuzione_reparto"], out_dir / "distribuzione_reparto.png"
    )
    plot_assunzioni_anno(view_dfs["v_assunzioni_anno"], out_dir / "assunzioni_anno.png")

    run_menu()


if __name__ == "__main__":
    main()
