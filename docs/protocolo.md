# Protocolo de evaluación

La primera versión se fijó el 21 de diciembre de 2026, antes de correr los modelos. La sección
"Correcciones" dice qué cambió después y cuándo. El texto que sigue es el vigente.

## Información y fechas

- La fecha de origen es el primer día de cada mes. El objetivo son los 30 días que empiezan ahí.
- `information_set(origin_date)` es el único acceso de los modelos a los datos.
- Los rezagos están en `config/assumptions.yaml`: días entre el origen y el último dato conocido.
- El último precio conocido es anterior al origen. Los modelos simulan también esos días y solo
  promedian los 30 días objetivo.
- La ventana de entrenamiento crece desde el inicio de los datos hasta cada origen.
- La fecha de corte está fija en la configuración. El periodo reservado son los 24 meses que
  terminan en ella: diciembre de 2024 a noviembre de 2026.
- Ninguna ventana del backtest entra en el periodo reservado.
- Febrero tiene menos de 30 días, así que su ventana comparte uno o dos días con la de marzo. Las
  demás no se traslapan. El bootstrap por bloques recoge esa dependencia.

## Modelos

- **M0:** climatología. Ventanas históricas de la misma época del año.
- **M1:** caminata aleatoria en el logaritmo del precio, con bootstrap de cambios en bloques de 7 días.
- **M2:** reversión a la media con saltos.
- **M3:** dos regímenes con transición según los aportes.

M1 es la referencia.

## Métricas de pronóstico

- **Principal:** CRPS del precio medio a 30 días.
- **Secundarias:** pinball en 0,50, 0,90 y 0,95; cobertura del intervalo central del 90 %; histograma
  PIT de 10 clases; Brier y confiabilidad para superar 500 COP/kWh.
- **Comparación:** diferencia media de CRPS frente a M1, con intervalo percentil del 95 % por
  bootstrap circular de bloques de orígenes. El bloque principal es de 6 meses y hay 10.000 réplicas.
  Se informan también bloques de 3 y 12 meses.

## Métricas de riesgo

Se evalúa la pérdida unitaria sin cobertura de M1: precio medio ponderado por demanda menos K, en
COP/kWh. El nivel es 0,95. No hay backtests al 99 %.

- **VaR:** pruebas de Kupiec (1995) y Christoffersen (1998), con valores p asintóticos.
- **Potencia:** frecuencia de rechazo en 10.000 historias simuladas del mismo tamaño que la muestra,
  con varias tasas verdaderas y con excepciones agrupadas.
- **ES:** segundo estadístico de Acerbi y Szekely (2014), "Backtesting Expected Shortfall", *Risk*.
  Requiere valores positivos, así que se aplica al costo de compra, que es la pérdida más K. La
  distribución nula sale de las propias simulaciones del modelo.
- **Error de Monte Carlo:** desviación del VaR y del ES en 100 corridas independientes.
- **Historia finita:** VaR y ES al remuestrear la historia en bloques de 30 días, 300 veces.

## Crisis

Un episodio de El Niño son al menos cinco temporadas ONI seguidas con anomalía de 0,5 o más. Se
estudian los episodios terminados antes del periodo reservado. El pico es el mes de mayor precio
dentro del episodio. Los cuatro modelos pronostican el precio medio de ese mes, uno, dos y tres meses
antes. Es evidencia ilustrativa y no elige modelos.

## Criterio de decisión

Un modelo se prefiere a M1 solo si el intervalo principal de la diferencia de CRPS queda por debajo de
cero y su cobertura del 90 % no se aleja más que la de M1. Si no, se conserva M1.

## Correcciones del 29 de diciembre de 2026

Son posteriores a la prueba final del 22 de diciembre. Se escribieron antes de correr el backtest
corregido. El resultado original no se repite ni se borra (ver `docs/final.md`).

1. Corte de datos fijo. Antes dependía del último dato descargado.
2. Diciembre de 2024 estaba en el backtest y en la prueba final. Sale del backtest.
3. M1, M2 y M3 simulaban 30 días desde el último precio conocido, no desde el origen. Ahora simulan
   también los días del rezago.
4. El rezago de la demanda sube a 6 días. Los dos últimos días publicados llegan incompletos: en dos
   descargas traían cerca del 22 % de la demanda. El de los contratos sube a 6 días.
5. Donde no se conoce la demanda, el precio diario se pondera con el perfil de la semana anterior.
6. Cada origen y modelo tiene su propia semilla.
7. La versión original afirmaba que las ventanas nunca se traslapan. Febrero es la excepción.
8. Se concretan el intervalo del CRPS, la prueba del ES y la regla de crisis, que no lo estaban.
9. Los modelos corregidos se evalúan una sola vez en el periodo reservado, en archivos
   `posthoc_correction_*.csv`. No es una prueba confirmatoria: ya se conocía el resultado original.
