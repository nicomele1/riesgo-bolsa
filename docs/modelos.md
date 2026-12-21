# Modelos de la Fase 4

## M2: reversión a la media con saltos

M2 estima la persistencia mediante una regresión AR(1), transforma el coeficiente en `kappa`,
identifica saltos con un umbral robusto basado en la MAD y simula innovaciones ordinarias y saltos por
separado. La simulación usa 10.000 trayectorias vectorizadas.

La implementación actual usa una media de largo plazo constante. La estacionalidad mensual y las
covariables hidrológicas se congelarán en el origen en la siguiente revisión del modelo; no se
presenta todavía M2 como modelo final.

## M3: dos regímenes

M3 separa estados normal y alto mediante el percentil 75 del log-precio. Estima una matriz de
transición condicionada por si los aportes disponibles en el origen están por encima o por debajo de
su mediana histórica. La transición elegida queda congelada durante los 30 días simulados.

Los estados tienen suficientes observaciones en los orígenes evaluados, por lo que el modelo es
identificable en sentido descriptivo. Sin embargo, su CRPS es peor que M1 en el backtest de esta fase.
Por parsimonia y evidencia, M3 queda descartado como candidato principal.

## Resultado provisional

La tabla generada por `make backtest` conserva los puntajes de M0, M1, M2 y M3. La conclusión actual
es que M1 sigue siendo la referencia: M2 no muestra una mejora clara y M3 empeora. Esta conclusión
debe mantenerse aunque un modelo más complejo parezca más atractivo.
