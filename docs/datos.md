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

NOAA CPC aporta el índice semanal Niño 3.4. Se descargará como fuente climática independiente en una
fase posterior, conservando su fecha de publicación y no solo la semana centrada.

## Caché e idempotencia

Las consultas se dividen por mes. La respuesta JSON se guarda con el nombre `AAAA-MM.json`; una segunda
corrida lee esa respuesta local y no vuelve a consultar XM. Las tablas procesadas se escriben en Parquet
y se exponen como vistas en `data/processed/riesgo_bolsa.duckdb`.

La API puede revisar datos históricos. Por eso la capa cruda no se reemplaza con un único valor
"definitivo" sin guardar la respuesta que lo originó. Las versiones de liquidación de SIMEM se
incorporarán en la fase de información disponible, cuando se haya fijado el rango y el acceso a sus
vintages.

## Calidad verificada en la primera descarga

El módulo `riesgo_bolsa.quality` comprueba duplicados, nulos y horas faltantes. En la primera descarga
no aparecieron duplicados, nulos ni horas faltantes en las dos series horarias. Los rangos observados
son compatibles con las unidades del catálogo; los límites físicos más estrictos y los cambios de
definición se documentarán antes del modelado.

El promedio horario ponderado por `DemaCome` se comparó con los comunicados de XM para marzo y abril
de 2024. La diferencia absoluta fue menor que una décima de porcentaje en ambos meses. La referencia
publicada está en el [comunicado de XM](https://www.xm.com.co/noticias?field_publish_date=&field_publish_date_1=&field_tags=15&find2=&items_per_page=24&page=7)
y en la cobertura contemporánea de [La República](https://www.larepublica.co/economia/aumento-del-precio-de-energia-en-bolsa-segun-balance-de-xm-3864277).
