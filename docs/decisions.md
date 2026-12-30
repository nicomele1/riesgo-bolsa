# Decisiones

| Decisión | Razón |
|---|---|
| Corte de datos fijo en el 30 de noviembre de 2026 | Es el corte de la prueba final. Actualizar datos ya no mueve el periodo reservado. |
| Datos desde 2015 | Es lo que usó la prueba final. Empezar en 2010 cambiaría todos los modelos. |
| Volver a pedir los meses incompletos y archivar la respuesta anterior | XM publica con rezago. Nada se pierde: la versión vieja queda en `versions/`. |
| Rezago de 6 días para la demanda | Los dos últimos días publicados llegan incompletos y luego se corrigen. |
| Ponderar con el perfil de la semana anterior si falta la demanda | Conserva dos días de precio ya conocidos. |
| M1 para la pérdida | Ningún modelo le ganó en el backtest. |
| Demanda con choques del mismo día que el precio | Conserva la dependencia sin agregar otro modelo. |
| Pérdida por kWh dividida por la energía de su escenario | Equivale al precio medio ponderado menos K. |
| ES con peso fraccionario en el último escenario | Coincide con Rockafellar y Uryasev para cualquier tamaño de muestra. |
| Minimizar la media con un límite para el ES | El objetivo media + λ·ES solo da 0 o 1. Ver `docs/riesgo_cobertura.md`. |
| R = 50 COP/kWh | Ilustrativo. Lo debe fijar quien asuma el riesgo. |
| Prueba del ES sobre el costo y no sobre la pérdida | El estadístico de Acerbi y Szekely exige valores positivos. |
| Pronosticar el mes del pico en la prueba de crisis | Antes se comparaban los 30 días siguientes al origen, que no eran el pico. |
| Corrección posterior en archivos aparte | El resultado original de la prueba final no se toca. |
| Versionar tablas agregadas y no datos crudos | Permite revisar las cifras sin redistribuir los datos de XM. |

## Verificado

- El backtest, el riesgo y la crisis originales se regeneraron idénticos antes de corregir nada.
- Los rezagos y la demanda parcial se vieron en las descargas del 20 y del 29 de diciembre de 2026.

## Supuesto, sin verificar

- Que esos rezagos valen para toda la historia.
- Que los valores revisados se parecen a los que se veían en cada fecha.
- Que los topes regulatorios no cambian las conclusiones.
