# Modelos

Todos simulan 10.000 trayectorias desde el primer día sin precio conocido. Solo promedian los 30 días
objetivo.

- **M0, climatología.** Sortea ventanas históricas de 30 días que empiezan en el mismo mes del año.
- **M1, caminata aleatoria.** Suma cambios históricos del logaritmo del precio, en bloques de 7 días.
  Es la referencia y el modelo de la pérdida.
- **M2, reversión a la media con saltos.** Estima un AR(1) por mínimos cuadrados. Separa los saltos con
  un umbral sobre la desviación absoluta mediana. Su media de largo plazo es constante: no usa
  estacionalidad, aportes ni embalses.
- **M3, dos regímenes.** Separa los estados en el percentil 75 del log-precio. La transición depende de
  si los aportes están por encima de su mediana y queda congelada durante la simulación.

## Demanda conjunta en M1

La demanda es un nivel (los últimos 28 días conocidos), por un efecto del día de la semana, por un
choque. El choque se toma del mismo día histórico que el cambio de precio. Así se conserva la
dependencia entre ambos.

## Resultado del backtest corregido

<!-- BEGIN:modelos -->
| Modelo | CRPS | Diferencia con M1 [IC 95 %] | Cobertura del 90 % | Brier |
|---|---:|---:|---:|---:|
| M0 | 135,1 | 77,6 [40,1; 120,8] | 70,5 % | 0,170 |
| M1 | 57,5 | referencia | 93,7 % | 0,063 |
| M2 | 60,8 | 3,3 [-5,9; 13,6] | 92,6 % | 0,083 |
| M3 | 106,2 | 48,7 [20,0; 82,7] | 45,3 % | 0,122 |

Son 95 orígenes mensuales. **Ningún modelo le gana a M1, así que se conserva M1.** Peores que M1: M0, M3. No se distingue de M1: M2.
<!-- END:modelos -->

![Diferencia de CRPS frente a M1](../reports/figures/09_crps_frente_a_m1.png)

![Histogramas PIT](../reports/figures/10_pit.png)
