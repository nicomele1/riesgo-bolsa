# Datos y trazabilidad

## Fuentes

La fuente principal es la API pública de XM (`servapibi.xm.com.co`). El catálogo se obtiene con
`POST /Lists` y `MetricId=ListadoMetricas` antes de descargar cualquier serie. Cada respuesta mensual
se conserva sin transformar en `data/raw/`.

Las métricas de la primera versión son:

| Tabla | Código XM | Granularidad | Unidad |
|---|---|---|---|
| `price_hourly` | `PrecBolsNaci` | horaria | COP/kWh |
| `demand_hourly` | `DemaCome` | horaria | kWh |
| `hydro_daily` | `AporEner` | diaria | kWh |
| `reservoir_daily` | `VoluUtilDiarEner` | diaria | kWh |
| `contract_price_daily` | `PrecPromCont` | diaria | COP/kWh |

NOAA CPC aporta el índice ONI. `make data` lo guarda en `data/raw/noaa_oni.txt`. Solo se usa para
identificar episodios de El Niño mirando hacia atrás; ningún modelo lo recibe.

## Caché e idempotencia

Las consultas se dividen por mes. La respuesta se guarda como `AAAA-MM.json`. Un mes completo se lee
de esa copia. Un mes al que le faltan días se vuelve a pedir en cada corrida.

XM revisa sus datos. Si la respuesta cambia, la anterior se archiva en `versions/`, dentro de la
carpeta de cada serie. Una respuesta con menos días nunca reemplaza a una más completa.

Un mes completo que XM revise después no se vuelve a pedir. Una descarga nueva, hecha el 29 de
diciembre de 2026, ya traía precios distintos en septiembre y octubre de 2026 frente a la del día 20.
El resumen del README casi no cambió, y el backtest no cambió.

Las tablas procesadas se escriben en Parquet y se ven en `data/processed/riesgo_bolsa.duckdb`. Los
modelos y reportes solo leen hasta la fecha de corte.

## Demanda parcial

Los dos últimos días de demanda llegan incompletos. En la descarga del 20 de diciembre de 2026, los
días 16 y 17 traían cerca del 22 % de su valor. En la del 29 ya estaban completos, y los días 25 y 26
mostraban lo mismo. Por eso el rezago supuesto para la demanda es de 6 días.

## Calidad verificada en la primera descarga

El módulo `riesgo_bolsa.quality` comprueba duplicados, nulos y horas faltantes. En la primera descarga
no aparecieron duplicados, nulos ni horas faltantes en las dos series horarias. Los rangos observados
son compatibles con las unidades del catálogo; los límites físicos más estrictos y los cambios de
definición se documentarán antes del modelado.

El promedio horario ponderado por `DemaCome` se comparó con los comunicados de XM para marzo y abril
de 2024. La diferencia absoluta fue menor que una décima de porcentaje en ambos meses. La referencia
publicada está en el [comunicado de XM](https://www.xm.com.co/noticias?field_publish_date=&field_publish_date_1=&field_tags=15&find2=&items_per_page=24&page=7)
y en la cobertura contemporánea de [La República](https://www.larepublica.co/economia/aumento-del-precio-de-energia-en-bolsa-segun-balance-de-xm-3864277).
