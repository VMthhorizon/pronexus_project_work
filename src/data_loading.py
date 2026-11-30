from data_transformation import df_cleaning_imputation
from db_connection import connect_db


def load_df_to_db():
    engine = connect_db()

    df_pulito = df_cleaning_imputation()

    try:
        with engine.begin() as conn:

            df_pulito.to_sql(
                name="dipendente",
                con=conn,
                if_exists="replace",
                index=False,
            )
            print("Dati caricati al DB con successo!")

    except Exception as e:
        print(f"ERRORE di connessione o scrittura: {e}")
