"""Figures and generated text blocks. Every figure in the documents comes from the tables."""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from riesgo_bolsa.backtest import SEED
from riesgo_bolsa.config import PROJECT_ROOT
from riesgo_bolsa.evaluation import block_bootstrap_interval

DOCUMENTS = ("README.md", "docs/memo.md", "docs/riesgo_cobertura.md", "docs/modelos.md",
             "docs/crisis.md")
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE = "#257de0", "#f47230"
ORDERED_BLUES = ("#9cc6f5", "#5ea1ec", "#257de0", "#12498c")
NOTE = "Comercializador ilustrativo: fracción fija de la demanda del sistema."


def number(value: float, digits: int = 0) -> str:
    """Format a number in Spanish: point for thousands and comma for decimals."""
    text = f"{value:,.{digits}f}"
    if float(text.replace(",", "")) == 0:
        text = text.lstrip("-")
    return text.translate(str.maketrans(",.", ".,"))


def percent(value: float, digits: int = 0) -> str:
    return f"{number(100 * value, digits)} %"


def millions(value: float) -> str:
    return number(value / 1e6)


def table(header: list[str], rows: list[list[str]]) -> str:
    """Build a Markdown table with the first column aligned to the left."""
    lines = ["| " + " | ".join(header) + " |", "|---|" + "---:|" * (len(header) - 1)]
    return "\n".join(lines + ["| " + " | ".join(row) + " |" for row in rows])


def original_final_summary(tables: Path) -> pd.DataFrame:
    """Summarize the untouched original final run with the protocol's interval."""
    scores = pd.read_csv(tables / "final_reserved_24m.csv")
    crps = scores.pivot(index="origin", columns="model", values="crps")
    rows = []
    for model in crps:
        difference = (crps[model] - crps["M1"]).to_numpy()
        low, high = block_bootstrap_interval(difference, 6, SEED)
        rows.append({"model": model, "origins": len(crps), "crps": crps[model].mean(),
                     "crps_minus_m1": difference.mean(), "ci_low": low, "ci_high": high})
    return pd.DataFrame(rows)


def _interval(row: pd.Series) -> str:
    if row["model"] == "M1":
        return "referencia"
    return (f"{number(row['crps_minus_m1'], 1)} "
            f"[{number(row['ci_low'], 1)}; {number(row['ci_high'], 1)}]")


def build_blocks(tables: Path) -> dict[str, str]:
    """Write every generated paragraph and table from the result files."""
    def read(name: str) -> pd.DataFrame:
        return pd.read_csv(tables / f"{name}.csv")

    context = read("risk_context").iloc[0]
    summary = read("risk_summary").set_index("coverage").loc[0.0]
    spread = read("risk_uncertainty").set_index(["source", "measure"])
    models = read("backtest_model_summary")
    tests = read("backtest_risk_tests").iloc[0]
    power = read("backtest_power")
    risk = read("backtest_risk")
    hedge = read("backtest_hedge")
    crisis = read("crisis_forecasts")
    m2 = models.set_index("model").loc["M2"]
    k, coverage = context["contract_price"], context["coverage_formula"]
    breakeven = summary["mean_cop_kwh"] + k

    def history(measure: str, scale: float = 1.0) -> str:
        row = spread.loc[("history", measure)]
        return f"{number(row['low_95'] / scale)} a {number(row['high_95'] / scale)}"

    rows = [
        [label, millions(summary[f"{name}_cop"]), history(f"{name}_cop", 1e6),
         number(summary[f"{name}_cop_kwh"]), history(f"{name}_cop_kwh")]
        for label, name in (("Pérdida media", "mean"), ("VaR 95 %", "var"), ("ES 95 %", "es"))
    ]
    blocks = {}
    blocks["respuesta"] = "\n".join([
        (f"**Sin cobertura, la pérdida media es de {millions(summary['mean_cop'])} millones de COP "
        f"({number(summary['mean_cop_kwh'])} COP/kWh) en los 30 días que empiezan el "
        f"{context['origin']}.** En el 5 % peor de los casos, la pérdida promedio (ES) es de "
        f"{millions(summary['es_cop'])} millones ({number(summary['es_cop_kwh'])} COP/kWh). "
        f"La probabilidad de perder frente al contrato es {percent(context['probability_of_loss'])}."),
        "",
        table(["Sin cobertura", "Millones de COP", "Intervalo 95 %", "COP/kWh", "Intervalo 95 %"],
              rows),
        "",
        "El intervalo mide lo que cambia el resultado al remuestrear la historia.",
        "",
        (f"**Cobertura que sale del programa: {percent(coverage)}**, con un límite ilustrativo de "
        f"{number(context['es_limit'])} COP/kWh para el ES. El último precio conocido es "
        f"{number(context['last_price'])} COP/kWh y K es {number(k)}. Bajo el modelo, cubrirse "
        f"baja el costo esperado mientras el contrato cueste menos de {number(breakeven)} COP/kWh."),
    ])
    blocks["supuestos"] = (
        f"La demanda es el {percent(context['demand_fraction'])} de la del sistema: "
        f"{number(context['mean_energy_kwh'] / 1e6, 1)} GWh en 30 días. El último precio usado es "
        f"del {context['last_price_day']}."
    )
    blocks["modelos"] = "\n".join([
        table(["Modelo", "CRPS", "Diferencia con M1 [IC 95 %]", "Cobertura del 90 %", "Brier"],
              [[r["model"], number(r["crps"], 1), _interval(r), percent(r["inside_90"], 1),
                number(r["brier"], 3)] for _, r in models.iterrows()]),
        "",
        f"Son {int(m2['origins'])} orígenes mensuales. "
        + _verdict(models),
    ])
    final, post = original_final_summary(tables), read("posthoc_correction_model_summary")
    merged = final.merge(post, on="model", suffixes=("_a", "_b"))
    rows = []
    for _, r in merged.iterrows():
        cells = [r["model"]]
        for side in ("_a", "_b"):
            part = r[[c for c in merged if c.endswith(side)]].rename(lambda c, s=side: c[:-len(s)])
            part["model"] = r["model"]
            cells += [number(part["crps"], 1), _interval(part)]
        rows.append(cells)
    blocks["reservado"] = table(
        ["Modelo", "CRPS original", "Diferencia original", "CRPS corregido",
         "Diferencia corregida"], rows)
    kupiec = power.set_index(["true_rate", "rate_after_exception"])["kupiec_rejects"]
    mc = spread.loc["monte_carlo"]
    blocks["riesgo"] = "\n".join([
        (f"- Excepciones del VaR: {int(tests['exceptions'])} de {int(tests['origins'])}; se esperaban "
        f"{number(tests['expected_exceptions'], 1)}."),
        (f"- Valores p: Kupiec {number(tests['kupiec_p'], 2)}, independencia "
        f"{number(tests['independence_p'], 2)}, conjunta {number(tests['conditional_p'], 2)}, "
        f"ES {number(tests['es_p'], 2)}."),
        (f"- Potencia: si la tasa real de excepciones fuera el doble (10 %), Kupiec lo detectaría "
        f"solo el {percent(kupiec.loc[(0.1, 0.1)])} de las veces. No rechazar dice poco."),
        (f"- Error de Monte Carlo (desviación) con 10.000 trayectorias: "
        f"{number(mc.loc['var_cop_kwh', 'std'])} COP/kWh en el VaR y "
        f"{number(mc.loc['es_cop_kwh', 'std'])} en el ES."),
    ])
    negative = int((risk["mean_loss"] < 0).sum())
    used = hedge[hedge["es_limit"] == context["es_limit"]]
    blocks["cobertura"] = "\n".join([
        (f"En {negative} de {len(risk)} orígenes históricos la pérdida media prevista era negativa: "
        "la bolsa parecía más barata que el contrato. Ahí el límite de riesgo decide cuánto cubrir."),
        "",
        table(["K del contrato", "Sin cubrir", "Parcial", "Total", "Cobertura media"],
              [[f"{number(r['contract_multiplier'], 2)} × K", str(int(r["no_coverage"])),
                str(int(r["partial"])), str(int(r["full_coverage"])), percent(r["mean_coverage"])]
               for _, r in used.iterrows()]),
        "",
        (f"Con R = {number(context['es_limit'])} COP/kWh. Pérdida media realizada en esos orígenes: "
        f"{number(risk['realized_loss'].mean(), 1)} COP/kWh sin cubrir y "
        f"{number(risk['realized_loss_covered'].mean(), 1)} con la cobertura del programa. "
        f"La peor: {number(risk['realized_loss'].max())} y "
        f"{number(risk['realized_loss_covered'].max())}."),
    ])
    grid = read("hedge_sensitivity").pivot(
        index="contract_price", columns="es_limit", values="coverage_cvxpy")
    blocks["sensibilidad"] = table(
        ["K (COP/kWh)"] + [f"R = {number(c)}" for c in grid],
        [[number(i)] + [percent(v, 1) for v in row] for i, row in
         zip(grid.index, grid.to_numpy(), strict=True)])
    error = read("hedge_sensitivity")
    gap = (error["coverage_cvxpy"] - error["coverage_formula"]).abs().max()
    blocks["comprobacion"] = (
        f"La mayor diferencia entre CVXPY y la fórmula en {len(error)} casos es "
        + ("menor que 0,0001." if gap < 1e-4 else f"{number(gap, 6)}."))
    lambdas = read("hedge_lambda_threshold")
    blocks["lambda"] = table(
        ["K (COP/kWh)", "Media", "ES", "λ umbral", "c con 0,9 λ", "c con 1,1 λ"],
        [[number(r["contract_price"]), number(r["mean_loss"]), number(r["es"]),
          number(r["lambda_threshold"], 3)]
         + ["–" if pd.isna(r[c]) else number(r[c]) for c in ("coverage_below", "coverage_above")]
         for _, r in lambdas.iterrows()])
    m1 = crisis[crisis["model"] == "M1"]
    blocks["crisis"] = table(
        ["Episodio", "Mes del pico", "Precio observado", "Meses antes", "Mediana M1",
         "Intervalo 90 %", "P(≥ observado)"],
        [[r["episode"], r["peak_month"], number(r["observed_mean_price"]), str(r["lead_months"]),
          number(r["p50"]), f"{number(r['p05'])} a {number(r['p95'])}",
          percent(r["probability_at_least_observed"], 1)] for _, r in m1.iterrows()])
    inside = crisis["observed_mean_price"].between(crisis["p05"], crisis["p95"])
    hits = inside.groupby(crisis["model"]).agg(["sum", "size"])
    blocks["crisis_modelos"] = "Veces que el precio observado cayó dentro del intervalo del 90 %: " + (
        ", ".join(f"{m} {int(r['sum'])} de {int(r['size'])}" for m, r in hits.iterrows())) + "."
    return blocks


def _verdict(models: pd.DataFrame) -> str:
    """Apply the decision rule of the protocol."""
    reference = models.set_index("model").loc["M1"]
    better = models[(models["ci_high"] < 0) & (models["model"] != "M1")
                    & ((models["inside_90"] - 0.9).abs() <= abs(reference["inside_90"] - 0.9))]
    worse = models.loc[models["ci_low"] > 0, "model"].tolist()
    unclear = models.loc[(models["ci_low"] <= 0) & (models["ci_high"] >= 0)
                         & (models["model"] != "M1"), "model"].tolist()
    text = ("**Ningún modelo le gana a M1, así que se conserva M1.**" if better.empty
            else f"**Según el protocolo, supera a M1: {', '.join(better['model'])}.**")
    if worse:
        text += f" Peores que M1: {', '.join(worse)}."
    if unclear:
        text += f" No se distingue de M1: {', '.join(unclear)}."
    return text


def apply_blocks(text: str, blocks: dict[str, str]) -> str:
    """Replace the content between ``<!-- BEGIN:name -->`` and ``<!-- END:name -->``."""
    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        return f"<!-- BEGIN:{name} -->\n{blocks[name]}\n<!-- END:{name} -->"

    return re.sub(r"<!-- BEGIN:(\w+) -->\n.*?<!-- END:\1 -->", replace, text, flags=re.DOTALL)


def _axes(ax: plt.Axes, title: str, x: str, y: str) -> None:
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.set_xlabel(x, color=MUTED)
    ax.set_ylabel(y, color=MUTED)
    ax.tick_params(colors=MUTED, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(GRID)


def _save(fig: plt.Figure, path: Path, note: str = NOTE) -> None:
    fig.text(0.01, 0.005, note, color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(path, dpi=140, metadata={"Software": None})
    plt.close(fig)


def make_figures(tables: Path, figures: Path) -> None:
    """Draw the result figures."""
    figures.mkdir(parents=True, exist_ok=True)
    summary = pd.read_csv(tables / "risk_summary.csv").set_index("coverage").loc[0.0]
    context = pd.read_csv(tables / "risk_context.csv").iloc[0]
    curve = pd.read_csv(tables / "risk_distribution.csv")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(curve["loss_cop_kwh"], 100 * (1 - curve["quantile"]), color=BLUE, linewidth=2)
    for name, label, height in (("mean", "Media", 88), ("var", "VaR 95 %", 60), ("es", "ES 95 %", 32)):
        x = summary[f"{name}_cop_kwh"]
        ax.axvline(x, color=MUTED, linewidth=1, linestyle=(0, (4, 3)))
        ax.text(x, height, f" {label}: {number(x)}", color=INK, fontsize=9)
    _axes(ax, f"Probabilidad de perder más de x, sin cobertura (origen {context['origin']})",
          "Pérdida frente al contrato (COP/kWh)", "Probabilidad (%)")
    ax.set_ylim(0, 102)
    _save(fig, figures / "07_perdida_30_dias.png")

    scores = pd.read_csv(tables / "backtest_scores.csv", parse_dates=["origin"])
    m1 = scores[scores["model"] == "M1"]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.fill_between(m1["origin"], m1["p05"], m1["p95"], color=BLUE, alpha=0.2, linewidth=0,
                    label="M1, intervalo del 90 %")
    ax.plot(m1["origin"], m1["p50"], color=BLUE, linewidth=2, label="M1, mediana")
    ax.plot(m1["origin"], m1["observed_mean_price"], color=ORANGE, linewidth=2, label="Observado")
    _axes(ax, "Precio medio a 30 días: pronóstico de M1 y lo que pasó", "Origen", "COP/kWh")
    ax.legend(frameon=False, labelcolor=INK)
    _save(fig, figures / "08_backtest_m1.png", "Datos: XM. Backtest anterior al periodo reservado.")

    models = pd.read_csv(tables / "backtest_model_summary.csv")
    others = models[models["model"] != "M1"].iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.hlines(others.index, others["ci_low"], others["ci_high"], color=BLUE, linewidth=2)
    ax.plot(others["crps_minus_m1"], others.index, "o", color=BLUE, markersize=9)
    ax.axvline(0, color=INK, linewidth=1)
    ax.set_yticks(others.index, others["model"])
    ax.set_ylim(-0.6, len(others) - 0.4)
    _axes(ax, "Diferencia de CRPS frente a M1, con intervalo del 95 %",
          "COP/kWh (a la derecha del cero, peor que M1)", "")
    ax.grid(axis="y", visible=False)
    _save(fig, figures / "09_crps_frente_a_m1.png", "Bootstrap circular, bloques de 6 meses.")

    pit = pd.read_csv(tables / "backtest_pit.csv")
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.2), sharey=True)
    for ax, (model, group) in zip(axes, pit.groupby("model"), strict=True):
        ax.bar(group["low"] + 0.05, group["count"], width=0.085, color=BLUE)
        ax.axhline(group["expected"].iloc[0], color=INK, linewidth=1, linestyle=(0, (4, 3)))
        _axes(ax, model, "PIT", "Orígenes" if model == "M0" else "")
    _save(fig, figures / "10_pit.png", "Un modelo calibrado da barras a la altura de la línea.")

    hedge = pd.read_csv(tables / "backtest_hedge.csv")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    limits = [r for r in sorted(hedge["es_limit"].unique()) if r > 0]
    for limit, color in zip(limits, ORDERED_BLUES, strict=True):
        line = hedge[hedge["es_limit"] == limit]
        ax.plot(line["contract_multiplier"], 100 * line["mean_coverage"], "o-", color=color,
                linewidth=2, markersize=6, label=f"R = {number(limit)} COP/kWh")
    _axes(ax, "Cobertura media en los orígenes históricos", "Precio del contrato (múltiplos de K)",
          "Cobertura (%)")
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, labelcolor=INK)
    _save(fig, figures / "11_cobertura_k_r.png", NOTE + " R es ilustrativo.")

    crisis = pd.read_csv(tables / "crisis_forecasts.csv")
    crisis = crisis[crisis["model"] == "M1"]
    episodes = list(crisis.groupby("episode"))
    fig, axes = plt.subplots(1, len(episodes), figsize=(11, 3.8), sharey=True, squeeze=False)
    for ax, (name, group) in zip(axes[0], episodes, strict=True):
        ax.vlines(-group["lead_months"], group["p05"], group["p95"], color=BLUE, linewidth=2)
        ax.plot(-group["lead_months"], group["p50"], "o", color=BLUE, markersize=9,
                label="M1: mediana e intervalo del 90 %")
        ax.axhline(group["observed_mean_price"].iloc[0], color=ORANGE, linewidth=2,
                   label="Observado")
        ax.set_xticks([-3, -2, -1], ["3", "2", "1"])
        ax.set_xlim(-3.5, -0.5)
        _axes(ax, f"{name} (pico {group['peak_month'].iloc[0]})", "Meses antes",
              "COP/kWh" if ax is axes[0][0] else "")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=8, labelcolor=INK, ncols=2,
               loc="lower right")
    axes[0][0].set_yscale("log")
    axes[0][0].set_yticks([50, 100, 200, 500, 1000, 2000, 4000],
                          ["50", "100", "200", "500", "1.000", "2.000", "4.000"])
    axes[0][0].minorticks_off()
    _save(fig, figures / "12_crisis_m1.png", "Precio medio del mes del pico. Escala logarítmica.")


def main() -> None:
    tables = PROJECT_ROOT / "reports/tables"
    original_final_summary(tables).to_csv(tables / "final_reserved_summary.csv", index=False)
    make_figures(tables, PROJECT_ROOT / "reports/figures")
    blocks = build_blocks(tables)
    for name in DOCUMENTS:
        path = PROJECT_ROOT / name
        path.write_text(apply_blocks(path.read_text(encoding="utf-8"), blocks), encoding="utf-8")
        print(f"updated={path}")


if __name__ == "__main__":
    main()
