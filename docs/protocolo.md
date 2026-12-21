# Protocolo de evaluación

Este protocolo se fija antes de ejecutar los modelos. La evaluación mide una distribución del precio
promedio de los siguientes 30 días; la pérdida y la cobertura se evaluarán después, cuando estén
implementadas las trayectorias conjuntas.

## Información y fechas

- La fecha de origen es el primer día de cada mes.
- Cada origen usa solo observaciones cuya fecha de publicación conservadora sea anterior al origen.
- Para el precio se aplica un rezago inicial de tres días; para demanda, aportes y embalses, un día.
- La función única `information_set(origin_date)` es el único acceso permitido a datos para modelos.
- Los 30 días objetivo no se traslapan entre orígenes mensuales.
- La ventana de entrenamiento es creciente desde el inicio disponible hasta cada origen.
- Los últimos 24 meses completos disponibles quedan reservados y no se usan para elegir modelos.

## Modelos

Se comparan únicamente, en este orden:

- **M0:** climatología. Muestra histórica de ventanas de 30 días de la misma época del año.
- **M1:** caminata aleatoria en `log(precio diario)`, con bootstrap de cambios por bloques.

M1 es la referencia principal. Ningún escalamiento, parámetro o bloque se estima fuera de la ventana
de entrenamiento de cada origen.

## Métricas

La métrica principal es el CRPS empírico de la muestra del precio promedio a 30 días. Las secundarias
son pérdida pinball en los niveles 0,50, 0,90 y 0,95, cobertura del intervalo central del 90 % y
Brier para superar el umbral fijo de 500 COP/kWh.

Se reporta la diferencia de cada modelo frente a M1 con bootstrap por bloques de los orígenes. No se
elige un ganador por una sola métrica ni se usa partición aleatoria.

## Riesgo y crisis

La evaluación de riesgo usa nivel 0,95. No se reportan backtests al 99 %. Las excepciones del VaR se
evalúan con Kupiec y Christoffersen; la potencia se estima por simulación. La prueba de crisis se
define después de fijar una regla de El Niño y se presenta como evidencia ilustrativa, no como muestra
confirmatoria.

## Criterio de decisión

M1 es el estándar que debe vencer un modelo más complejo. Un modelo solo se considera preferible si
mejora el CRPS y no empeora materialmente la calibración, con intervalo de confianza que describa la
incertidumbre. Si no hay evidencia suficiente, se conserva M1.
