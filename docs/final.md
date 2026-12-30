# Evaluación final reservada

## Resultado original

Se corrió una sola vez, el 22 de diciembre de 2026, con el código del commit `5ac54ac`. Son 24
orígenes, de diciembre de 2024 a noviembre de 2026. El resultado está en
`reports/tables/final_reserved_24m.csv`. No se repite, no se edita y no se borra. `make final` se
niega a correr.

Tenía dos defectos, encontrados después:

- El horizonte de M1, M2 y M3 estaba corrido tres días hacia atrás.
- Su primer mes, diciembre de 2024, también estaba en el backtest usado para comparar los modelos.

## Corrección posterior

`make posthoc` evalúa los modelos corregidos en los mismos 24 meses. También corre una sola vez y
escribe archivos aparte, `posthoc_correction_*.csv`. No es confirmatoria, porque el resultado
original ya se conocía al hacer la corrección. No se usa para elegir modelo.
