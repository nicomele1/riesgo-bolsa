"""Generate the descriptive figures for the exploration phase."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

FINAL_MONTHS = 24


def load_pre_final(root: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load and cut all exploratory data before the reserved final period."""
    price = pd.read_parquet(root / "data/processed/price_hourly.parquet")
    demand = pd.read_parquet(root / "data/processed/demand_hourly.parquet")
    hydro = pd.read_parquet(root / "data/processed/hydro_daily.parquet")
    reservoir = pd.read_parquet(root / "data/processed/reservoir_daily.parquet")
    latest = min(price["timestamp"].max(), demand["timestamp"].max())
    cutoff = (latest.to_period("M") - FINAL_MONTHS).to_timestamp()
    price = price[price["timestamp"] < cutoff].copy()
    demand = demand[demand["timestamp"] < cutoff].copy()
    hydro = hydro[hydro["date"] < cutoff].copy()
    reservoir = reservoir[reservoir["date"] < cutoff].copy()
    return price, demand, hydro, reservoir


def daily_weighted_price(price: pd.DataFrame, demand: pd.DataFrame) -> pd.DataFrame:
    """Compute demand-weighted daily price and daily demand."""
    merged = price.merge(demand, on="timestamp", suffixes=("_price", "_demand"))
    merged["day"] = merged["timestamp"].dt.floor("D")
    merged["weighted"] = merged["value_price"] * merged["value_demand"]
    daily = merged.groupby("day", as_index=False).agg(
        weighted=("weighted", "sum"), demand=("value_demand", "sum"), hours=("timestamp", "size")
    )
    daily["price"] = daily["weighted"] / daily["demand"]
    daily["log_price"] = daily["price"].map(lambda x: pd.NA if x <= 0 else __import__("math").log(x))
    return daily


def monthly_frame(daily: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily prices into demand-weighted monthly prices."""
    daily = daily.copy()
    daily["month"] = pd.to_datetime(daily["day"]).dt.to_period("M").dt.to_timestamp()
    daily["weighted"] = daily["price"] * daily["demand"]
    monthly = daily.groupby("month", as_index=False).agg(
        weighted=("weighted", "sum"), demand=("demand", "sum"), days=("day", "size")
    )
    monthly["price"] = monthly["weighted"] / monthly["demand"]
    return monthly


def _save(fig: plt.Figure, path: Path, sentence: str) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    path.with_suffix(".txt").write_text(sentence + "\n")


def generate(root: Path) -> None:
    """Generate six figures and one observation sentence per figure."""
    figures = root / "reports/figures"
    figures.mkdir(parents=True, exist_ok=True)
    price, demand, hydro, reservoir = load_pre_final(root)
    daily = daily_weighted_price(price, demand)
    monthly = monthly_frame(daily)

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(monthly["month"], monthly["price"], color="#1f77b4")
    ax.set(title="Precio de bolsa ponderado por demanda", ylabel="COP/kWh", xlabel="Mes")
    _save(fig, figures / "01_precio_mensual.png", "El precio presenta episodios de alta volatilidad y no una tendencia estable.")

    merged = price.merge(demand, on="timestamp", suffixes=("_price", "_demand"))
    merged["month"] = merged["timestamp"].dt.month
    merged["hour"] = merged["timestamp"].dt.hour
    merged["weighted"] = merged["value_price"] * merged["value_demand"]
    grouped = merged.groupby(["month", "hour"]).agg(w=("weighted", "sum"), q=("value_demand", "sum"))
    grouped["price"] = grouped["w"] / grouped["q"]
    matrix = grouped["price"].unstack("hour")
    fig, ax = plt.subplots(figsize=(10, 4))
    im = ax.imshow(matrix, aspect="auto", cmap="viridis")
    ax.set(title="Estacionalidad del precio horario", xlabel="Hora del día", ylabel="Mes")
    ax.set_xticks(range(24), range(24))
    ax.set_yticks(range(12), range(1, 13))
    fig.colorbar(im, ax=ax, label="COP/kWh")
    _save(fig, figures / "02_estacionalidad_horaria.png", "La hora del día y el mes explican una parte visible del nivel del precio.")

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(daily["price"].dropna(), bins=60, color="#ff7f0e", alpha=0.8)
    ax.set(title="Distribución del precio diario", xlabel="COP/kWh", ylabel="Días")
    _save(fig, figures / "03_colas_precio_diario.png", "La distribución diaria tiene una cola derecha larga, relevante para pérdidas.")

    daily["lag_price"] = daily["price"].shift(1)
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(daily["lag_price"], daily["price"], s=4, alpha=0.25)
    ax.set(title="Persistencia diaria", xlabel="Precio del día anterior", ylabel="Precio del día")
    _save(fig, figures / "04_persistencia.png", "Los precios consecutivos muestran persistencia, pero también observaciones extremas.")

    monthly["month"] = pd.to_datetime(monthly["month"])
    hydro["month"] = hydro["date"].dt.to_period("M").dt.to_timestamp()
    hydro_m = hydro.groupby("month", as_index=False)["value"].mean().rename(columns={"value": "hydro"})
    relation = monthly.merge(hydro_m, on="month")
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(relation["hydro"], relation["price"], s=15, alpha=0.7)
    ax.set(title="Aportes hídricos y precio mensual", xlabel="Aportes medios (kWh)", ylabel="COP/kWh")
    _save(fig, figures / "05_aportes_precio.png", "Los aportes son una señal hidrológica agregada que debe evaluarse sin usar su futuro.")

    reservoir["month"] = reservoir["date"].dt.to_period("M").dt.to_timestamp()
    reservoir_m = reservoir.groupby("month", as_index=False)["value"].mean().rename(columns={"value": "reservoir"})
    relation = monthly.merge(reservoir_m, on="month")
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(relation["reservoir"], relation["price"], s=15, alpha=0.7)
    ax.set(title="Embalses y precio mensual", xlabel="Volumen útil medio (kWh)", ylabel="COP/kWh")
    _save(fig, figures / "06_embalses_precio.png", "El volumen de embalses por sí solo no determina el precio; importa la dinámica conjunta.")


def main() -> None:
    generate(Path(__file__).resolve().parents[2])


if __name__ == "__main__":
    main()
