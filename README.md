# Gestionale Aziendale - Pipeline ETL, Analisi Esplorativa SQL e Modello LLM

# Di cosa si occupa il progetto

Il progetto (pronexus_project_work) è una pipeline ETL in Python e PostgreSQL che estrae, pulisce e carica i dati all'interno di un database relazionale, 
esegue query sulle viste SQL per generare grafici con Matplotlib e mette a disposizione un menu interattivo da terminale per le operazioni CRUD.

# Come installare il tutto

1. Clona o scarica la cartella del progetto e apri il terminale nella directory principale.
2. Crea e attiva un ambiente virtuale Python:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # su Windows: .venv\Scripts\activate

# Installare tutte le dipendenze necessarie

pip install -r file_requirements.txt

# Configura le impostazioni per la connessione e la directory per l'output dei grafici 
Nel proprio file .env inserire:

DB_USER= Lo username del proprio database

DB_PASSWORD= La password del database

DB_HOST= L'host del proprio database

DB_PORT= Il numero di port

DB_NAME= Il Nome

INPUT_FILE_PATH= Il percorso della cartella dalla quale voler attingere i file da inserire nel processo ETL

# Struttura del progetto

main.py — avvio del flusso principale e del menu interattivo

data/ — cartella dedicata ai file di dati di input

notebook/ — cartella contenente i notebook Jupyter

output/ — cartella di destinazione per i file e i grafici generati

sql/

    charts/ — contiene analisi_esplorativa.py con le funzioni per creare i grafici
    
    crud/ — contiene aggiungi_dipendente.sql, cerca_dipendente.sql, dipendenti_reparto.sql, media_stipendi.sql, ordina_dipendenti.sql e update_stipendi.sql
    
    helper/ — contiene view_runner.py per eseguire le query sulle viste
    
    view/ — contiene v_assunzioni_anno.sql, v_distribuzione_reparto.sql e v_stipendio_medio_reparto.sql
    
src/

    data_extraction.py — estrazione e unione dei file di origine
    
    data_loading.py — caricamento dei dati trasformati su PostgreSQL
    
    data_transformation.py — pulizia e imputazione dei dati
    
    db_connection.py — configurazione e apertura della connessione al database
    
file_requirements.txt — elenco delle dipendenze Python del progetto

prodotti.csv — file CSV presente nella root del progetto
