# Memo para el comité de riesgo

**Asunto:** exposición a la bolsa de energía en los próximos 30 días. **Caso ilustrativo.**

## Resultado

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

## Qué se pide al comité

1. Pedir una cotización real. La cobertura sugerida usa K, un promedio de contratos existentes.
2. Fijar el límite R. El valor actual es ilustrativo y no viene de ninguna norma.

## Por qué creerle, y cuánto

<!-- BEGIN:riesgo -->
- Excepciones del VaR: 4 de 95; se esperaban 4,8.
- Valores p: Kupiec 0,72, independencia 0,55, conjunta 0,78, ES 0,53.
- Potencia: si la tasa real de excepciones fuera el doble (10 %), Kupiec lo detectaría solo el 48 % de las veces. No rechazar dice poco.
- Error de Monte Carlo (desviación) con 10.000 trayectorias: 22 COP/kWh en el VaR y 47 en el ES.
<!-- END:riesgo -->

Ningún modelo más complejo superó de forma clara a la referencia, una caminata aleatoria.

## Qué puede salir mal

- El modelo no conoce los topes regulatorios. Las pérdidas extremas pueden estar exageradas.
- En la crisis de 2015 el modelo tenía pocos meses de historia y no vio venir el pico.
- No se modelan costos del contrato, garantías ni riesgo de contraparte.
