from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine


def plot_stipendio_medio_reparto(engine: Engine, output_path: Path) -> None:
    view_name = "v_stipendio_medio_reparto"
    df = pd.read_sql(text(f"SELECT * FROM {view_name}"), engine)
    print("\n--- v_stipendio_medio_reparto ---")
    print(df.to_string(index=False))

    if df.empty:
        return

    labels = df["id_dipartimento"].astype(str)
    values = df["stipendio_medio"].astype(float)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(labels, values)
    ax.set_title("Stipendio medio per reparto")
    ax.set_xlabel("Reparto (id_dipartimento)")
    ax.set_ylabel("Stipendio medio")
    plt.tight_layout()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path)
    plt.close(fig)


def plot_distribuzione_reparto(engine: Engine, output_path: Path) -> None:
    view_name = "v_distribuzione_reparto"
    df = pd.read_sql(text(f"SELECT * FROM {view_name}"), engine)
    print(df.to_string(index=False))

    if df.empty:
        return

    labels = df["id_dipartimento"].astype(str)
    sizes = df["totale_dipendenti"].astype(int)

    fig, ax = plt.subplots(figsize=(7, 7))
    ax.pie(sizes, labels=labels, autopct="%1.1f%%", startangle=90)
    ax.set_title("Distribuzione dipendenti per reparto")
    plt.tight_layout()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path)
    plt.close(fig)


def plot_assunzioni_anno(engine: Engine, output_path: Path) -> None:
    view_name = "v_assunzioni_anno"
    df = pd.read_sql(text(f"SELECT * FROM {view_name}"), engine)
    print("\n--- v_assunzioni_anno ---")
    print(df.to_string(index=False))

    if df.empty:
        return

    years = df["anno"].astype(int)
    counts = df["totale_assunzioni"].astype(int)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(years, counts, marker="o")
    ax.set_title("Assunzioni per anno")
    ax.set_xlabel("Anno")
    ax.set_ylabel("Numero assunzioni")
    ax.set_xticks(years)
    ax.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path)
    plt.close(fig)


def generate_all_charts(engine: Engine, out_dir: Path = Path("output/charts")) -> None:
    plot_stipendio_medio_reparto(engine, out_dir / "stipendio_medio_reparto.png")
    plot_distribuzione_reparto(engine, out_dir / "distribuzione_reparto.png")
    plot_assunzioni_anno(engine, out_dir / "assunzioni_anno.png")
