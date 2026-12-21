# Exploración

Las figuras se generan con `make explore`. El corte excluye los últimos 24 meses completos
disponibles; esos meses quedan reservados para la evaluación final. El comercializador es ilustrativo:
su demanda es una fracción fija de `DemaCome` del sistema.

| Figura | Qué enseña |
|---|---|
| `01_precio_mensual.png` | El precio tiene episodios de alta volatilidad y no una tendencia estable. |
| `02_estacionalidad_horaria.png` | La hora del día y el mes explican una parte visible del nivel del precio. |
| `03_colas_precio_diario.png` | La distribución diaria tiene una cola derecha larga, relevante para pérdidas. |
| `04_persistencia.png` | Los precios consecutivos muestran persistencia, aunque también hay saltos extremos. |
| `05_aportes_precio.png` | Los aportes son una señal hidrológica útil, pero no determinan por sí solos el precio. |
| `06_embalses_precio.png` | El volumen útil agregado no basta para explicar el precio sin dinámica y contexto. |

No se ajustaron modelos ni se seleccionaron variables con el periodo final. Estas gráficas son
descriptivas y no constituyen evidencia de capacidad predictiva.
