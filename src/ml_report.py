from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score


def genera_report_ml(
    model: LogisticRegression,
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
    feature_names: list[str] | pd.Index,
    mediana_stipendio: float,
    output_path: Path | str = Path("output/report_modello_ml.txt"),
) -> str:
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, zero_division=0)
    recall = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)

    coef_df = pd.DataFrame(
        {
            "feature": list(feature_names),
            "coefficiente": np.round(model.coef_[0], 4),
            "odds_ratio": np.round(np.exp(model.coef_[0]), 4),
        }
    ).sort_values(by="coefficiente", ascending=False)

    dettaglio_test = pd.DataFrame(
        {
            "reale": np.asarray(y_test),
            "predetto": np.asarray(y_pred),
            "prob_sopra_mediana": np.round(y_prob, 4),
            "esito": np.where(
                np.asarray(y_test) == np.asarray(y_pred), "CORRETTO", "ERRATO"
            ),
        }
    )

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    righe = [
        "=" * 65,
        "REPORT AUTOMATICO - MODELLO REGRESSIONE LOGISTICA (STIPENDIO)",
        "=" * 65,
        f"Data generazione : {timestamp}",
        f"Soglia mediana   : {mediana_stipendio:.2f} EUR",
        f"Campioni train   : {len(X_train)} (classe 1: {int(np.sum(y_train))}, classe 0: {len(y_train) - int(np.sum(y_train))})",
        f"Campioni test    : {len(X_test)} (classe 1: {int(np.sum(y_test))}, classe 0: {len(y_test) - int(np.sum(y_test))})",
        "",
        "--- METRICHE SUL TEST SET ---",
        f"Accuracy         : {accuracy:.2%}",
        f"Precision        : {precision:.2%}",
        f"Recall           : {recall:.2%}",
        f"F1-score         : {f1:.2%}",
        "",
        "--- PARAMETRI DEL MODELLO ---",
        f"Intercetta (bias): {model.intercept_[0]:.4f}",
        coef_df.to_string(index=False),
        "",
        "--- DETTAGLIO PREDIZIONI SUL TEST SET ---",
        dettaglio_test.to_string(index=True),
        "=" * 65,
    ]

    report_text = "\n".join(righe)
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(report_text, encoding="utf-8")
    return report_text
