import os
import re

import psycopg2
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

DB_SCHEMA = """
Tabelle PostgreSQL:
- dipartimento(id_dipartimento, reparto)
- dipendente(id_dipendente, nome, cognome, email, data_di_assunzione, stipendio, id_dipartimento)
"""

SYSTEM_PROMPT = f"""
Sei un generatore di query SQL di sola lettura per PostgreSQL.
Restituisci ESCLUSIVAMENTE una singola query SELECT (oppure WITH ... SELECT) valida per PostgreSQL.
Non generare MAI INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE, GRANT, REVOKE, MERGE o COPY.
Non scrivere markdown, backtick o spiegazioni, solo la query SQL.

{DB_SCHEMA}
"""

PAROLE_VIETATE = re.compile(
    r"\b(insert|update|delete|drop|alter|truncate|create|grant|revoke|merge|copy|call|do|vacuum|reindex|comment|lock|set)\b",
    flags=re.IGNORECASE,
)


def pulisci_sql(testo: str) -> str:
    query = testo.strip()
    query = re.sub(r"^```(?:sql)?\s*", "", query, flags=re.IGNORECASE)
    query = re.sub(r"\s*```$", "", query)
    return query.strip()


def valida_solo_select(query: str) -> tuple[bool, str]:
    sql = query.strip()
    if not sql:
        return False, "Query vuota."

    senza_punto_e_virgola = sql[:-1].strip() if sql.endswith(";") else sql
    if ";" in senza_punto_e_virgola:
        return (
            False,
            "Sono consentite solo singole istruzioni SQL (punto e virgola multiplo bloccato).",
        )

    if not re.match(r"^(SELECT|WITH)\b", senza_punto_e_virgola, flags=re.IGNORECASE):
        return False, "Sono permesse esclusivamente query SELECT (o CTE con WITH)."

    if PAROLE_VIETATE.search(senza_punto_e_virgola):
        return (
            False,
            "Rilevata parola chiave non consentita (solo operazioni di lettura SELECT).",
        )

    return True, "OK"


def genera_sql(client: OpenAI, domanda: str) -> str:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": domanda},
        ],
        temperature=0.2,
    )
    testo = response.choices[0].message.content or ""
    return pulisci_sql(testo)


def esegui_query_pg(query: str) -> tuple[list[str], list[tuple]]:
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME", ""),
        user=os.getenv("DB_USER", ""),
        password=os.getenv("DB_PASSWORD", ""),
    )
    try:
        conn.set_session(readonly=True)
        with conn:
            with conn.cursor() as cur:
                cur.execute(query)
                colonne = (
                    [desc[0] for desc in cur.description] if cur.description else []
                )
                righe = cur.fetchall() if cur.description else []
                return colonne, righe
    finally:
        conn.close()


def interroga_hr_con_ai() -> None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        api_key = input("Inserisci la API key OpenAI: ").strip()
    if not api_key:
        print("API key mancante.")
        return

    domanda = input("Fai una domanda sui dati HR: ").strip()
    if not domanda:
        print("Domanda vuota.")
        return

    client = OpenAI(api_key=api_key)
    query_sql = genera_sql(client, domanda)

    print("\nQuery generata:")
    print(query_sql)

    valida, motivo = valida_solo_select(query_sql)
    if not valida:
        print(f"Esecuzione bloccata: {motivo}")
        return

    colonne, righe = esegui_query_pg(query_sql)

    print("\nRisultato:")
    if not righe:
        print("Nessun risultato.")
        return

    if colonne:
        print(" | ".join(colonne))
    for riga in righe:
        print(" | ".join(str(val) for val in riga))
