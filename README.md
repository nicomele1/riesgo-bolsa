# Riesgo de comprar energía en la bolsa colombiana

**La pregunta.** Un comercializador compra su demanda en la bolsa. ¿Cuánto puede perder en los
próximos 30 días frente a un contrato, y cuánto le conviene cubrir?

<!-- BEGIN:respuesta -->
**Sin cobertura, la pérdida media es de 54.129 millones de COP (724 COP/kWh) en los 30 días que empiezan el 2026-12-01.** En el 5 % peor de los casos, la pérdida promedio (ES) es de 172.036 millones (2.291 COP/kWh). La probabilidad de perder frente al contrato es 99 %.

| Sin cobertura | Millones de COP | Intervalo 95 % | COP/kWh | Intervalo 95 % |
|---|---:|---:|---:|---:|
| Pérdida media | 54.129 | 50.158 a 59.945 | 724 | 673 a 802 |
| VaR 95 % | 122.739 | 113.926 a 143.703 | 1.641 | 1.524 a 1.918 |
| ES 95 % | 172.036 | 152.743 a 205.493 | 2.291 | 2.035 a 2.739 |

El intervalo mide lo que cambia el resultado al remuestrear la historia.

**Cobertura que sale del programa: 100 %**, con un límite ilustrativo de 50 COP/kWh para el ES. El último precio conocido es 920 COP/kWh y K es 336. Bajo el modelo, cubrirse baja el costo esperado mientras el contrato cueste menos de 1.060 COP/kWh.
<!-- END:respuesta -->

**La limitación principal.** K es el precio promedio de los contratos que ya existen en el sistema. No
es una cotización: hoy un contrato nuevo puede costar mucho más. El comercializador es
**ilustrativo** y no representa a ninguna empresa.

![Distribución de la pérdida a 30 días](reports/figures/07_perdida_30_dias.png)

## Método

- **Datos.** Precio, demanda, aportes, embalses y contratos de XM. Índice ONI de NOAA.
- **Pérdida.** Es el costo de comprar en bolsa menos el costo de la misma energía al precio K.
- **Información.** Cada pronóstico usa solo lo publicado hasta su fecha. Una prueba altera todos los
  datos posteriores y comprueba que nada cambia.
- **Modelos.** M0, climatología. M1, caminata aleatoria con bootstrap por bloques. M2, reversión a la
  media con saltos. M3, dos regímenes. M1 es la referencia.
- **Trayectorias.** 10.000 caminos conjuntos de precio y demanda desde cada origen.
- **Cobertura.** Un programa convexo minimiza la pérdida esperada con un límite para el ES.

<!-- BEGIN:supuestos -->
La demanda es el 1 % de la del sistema: 74,6 GWh en 30 días. El último precio usado es del 2026-11-27.
<!-- END:supuestos -->

El protocolo está en [docs/protocolo.md](docs/protocolo.md) y las decisiones en
[docs/decisions.md](docs/decisions.md).

## Resultados

### ¿Algún modelo le gana a la caminata aleatoria?

<!-- BEGIN:modelos -->
| Modelo | CRPS | Diferencia con M1 [IC 95 %] | Cobertura del 90 % | Brier |
|---|---:|---:|---:|---:|
| M0 | 135,1 | 77,6 [40,1; 120,8] | 70,5 % | 0,170 |
| M1 | 57,5 | referencia | 93,7 % | 0,063 |
| M2 | 60,8 | 3,3 [-5,9; 13,6] | 92,6 % | 0,083 |
| M3 | 106,2 | 48,7 [20,0; 82,7] | 45,3 % | 0,122 |

Son 95 orígenes mensuales. **Ningún modelo le gana a M1, así que se conserva M1.** Peores que M1: M0, M3. No se distingue de M1: M2.
<!-- END:modelos -->

![Pronóstico de M1 y precio observado](reports/figures/08_backtest_m1.png)

### Periodo reservado

La prueba final se corrió una sola vez. Después aparecieron dos defectos: el horizonte estaba corrido
y un mes se repetía en el backtest. El resultado original se conserva. La columna corregida es
posterior y **no es confirmatoria**. Detalles en [docs/final.md](docs/final.md).

<!-- BEGIN:reservado -->
| Modelo | CRPS original | Diferencia original | CRPS corregido | Diferencia corregida |
|---|---:|---:|---:|---:|
| M0 | 153,5 | 75,6 [-2,5; 177,4] | 154,0 | 75,4 [-1,8; 176,4] |
| M1 | 77,9 | referencia | 78,6 | referencia |
| M2 | 73,7 | -4,1 [-21,0; 15,9] | 75,9 | -2,7 [-20,9; 19,5] |
| M3 | 96,0 | 18,1 [-14,5; 56,0] | 102,6 | 24,0 [-12,1; 64,9] |
<!-- END:reservado -->

### ¿Es creíble el riesgo?

<!-- BEGIN:riesgo -->
- Excepciones del VaR: 4 de 95; se esperaban 4,8.
- Valores p: Kupiec 0,72, independencia 0,55, conjunta 0,78, ES 0,53.
- Potencia: si la tasa real de excepciones fuera el doble (10 %), Kupiec lo detectaría solo el 48 % de las veces. No rechazar dice poco.
- Error de Monte Carlo (desviación) con 10.000 trayectorias: 22 COP/kWh en el VaR y 47 en el ES.
<!-- END:riesgo -->

### Cobertura

<!-- BEGIN:cobertura -->
En 48 de 95 orígenes históricos la pérdida media prevista era negativa: la bolsa parecía más barata que el contrato. Ahí el límite de riesgo decide cuánto cubrir.

| K del contrato | Sin cubrir | Parcial | Total | Cobertura media |
|---|---:|---:|---:|---:|
| 0,75 × K | 11 | 20 | 64 | 78 % |
| 1,00 × K | 17 | 31 | 47 | 68 % |
| 1,25 × K | 24 | 36 | 35 | 60 % |
| 1,50 × K | 35 | 32 | 28 | 51 % |
| 2,00 × K | 49 | 31 | 15 | 38 % |
| 3,00 × K | 67 | 24 | 4 | 24 % |
| 3,50 × K | 71 | 22 | 2 | 19 % |
| 4,00 × K | 78 | 15 | 2 | 14 % |

Con R = 50 COP/kWh. Pérdida media realizada en esos orígenes: 59,5 COP/kWh sin cubrir y -25,6 con la cobertura del programa. La peor: 1.215 y 95.
<!-- END:cobertura -->

![Cobertura según K y R](reports/figures/11_cobertura_k_r.png)

La demostración está en [docs/riesgo_cobertura.md](docs/riesgo_cobertura.md).

## Crisis

¿Qué decía M1 antes del pico de precio de cada episodio de El Niño? Los episodios salen de una regla
sobre el ONI. Son pocos: es evidencia ilustrativa.

<!-- BEGIN:crisis -->
| Episodio | Mes del pico | Precio observado | Meses antes | Mediana M1 | Intervalo 90 % | P(≥ observado) |
|---|---:|---:|---:|---:|---:|---:|
| 2014-2016 | 2015-10 | 1.117 | 3 | 155 | 35 a 720 | 1,8 % |
| 2014-2016 | 2015-10 | 1.117 | 2 | 170 | 50 a 635 | 1,1 % |
| 2014-2016 | 2015-10 | 1.117 | 1 | 149 | 61 a 414 | 0,1 % |
| 2018-2019 | 2019-02 | 308 | 3 | 144 | 26 a 757 | 22,5 % |
| 2018-2019 | 2019-02 | 308 | 2 | 95 | 23 a 385 | 8,5 % |
| 2018-2019 | 2019-02 | 308 | 1 | 301 | 103 a 902 | 48,8 % |
| 2019-2020 | 2020-02 | 434 | 3 | 174 | 32 a 962 | 18,4 % |
| 2019-2020 | 2020-02 | 434 | 2 | 261 | 63 a 1.109 | 27,2 % |
| 2019-2020 | 2020-02 | 434 | 1 | 293 | 101 a 874 | 26,8 % |
| 2023-2024 | 2023-10 | 1.024 | 3 | 693 | 118 a 4.018 | 35,4 % |
| 2023-2024 | 2023-10 | 1.024 | 2 | 517 | 118 a 2.317 | 22,0 % |
| 2023-2024 | 2023-10 | 1.024 | 1 | 380 | 117 a 1.221 | 7,9 % |
<!-- END:crisis -->

![M1 antes de cada pico](reports/figures/12_crisis_m1.png)

<!-- BEGIN:crisis_modelos -->
Veces que el precio observado cayó dentro del intervalo del 90 %: M0 6 de 12, M1 9 de 12, M2 6 de 12, M3 3 de 12.
<!-- END:crisis_modelos -->

## Limitaciones

- K es un promedio del sistema, no una cotización. Tampoco hay costos ni riesgo de contraparte.
- M1 no conoce el precio de escasez ni otros topes regulatorios. Su cola derecha puede ser exagerada.
- M1 no tiene reversión a la media. Su media crece con el horizonte por convexidad.
- La muestra es corta. Las pruebas de VaR y ES tienen poca potencia.
- XM revisa sus datos. Aquí se usan los valores ya revisados, no los que se veían ese día.
- Los rezagos se midieron en dos descargas. Son provisionales.
- La demanda simulada no conoce los festivos.
- Toda la demanda se compra a K o en bolsa, y K se paga sobre la demanda real.

## Cómo reproducirlo

Requiere Python 3.11. Funciona en equipos sin AVX. La primera descarga tarda cerca de 25 minutos.

```bash
make setup data backtest risk crisis report
make test lint
```

`make report` regenera las tablas, las figuras y las cifras de este archivo. Las cifras están entre
marcadores y nadie las escribe a mano. Si XM revisa datos anteriores al corte, pueden cambiar un poco.

## Fuentes y trabajo previo

- [API pública de XM](https://github.com/EquipoAnaliticaXM/API_XM)
- [Índices ENSO de NOAA CPC](https://www.cpc.ncep.noaa.gov/data/indices/)
- [Forecast-Energy-StockChange-Colombia](https://github.com/POLUX89/Forecast-Energy-StockChange-Colombia),
  referencia sobre revisiones y rezagos
- [XM Lakehouse](https://github.com/ferserna95/xm-lakehouse), referencia sobre capas de datos y
  validación
- [XM_Proyecto](https://github.com/charls767/XM_Proyecto), pronóstico semanal donde los modelos
  complejos tampoco superaron a los simples
