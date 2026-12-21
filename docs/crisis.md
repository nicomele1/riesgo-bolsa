# Prueba de crisis

La regla se fijó antes de mirar los precios: un episodio de El Niño es una secuencia de al menos cinco
temporadas ONI consecutivas con anomalía Niño 3.4 mayor o igual a 0,5. La fuente es el índice ONI
histórico de NOAA CPC. Con esa regla se incluyen los episodios 2015–2016 y 2023–2024 dentro de la
muestra.

Para cada episodio se identifica retrospectivamente el mes de mayor precio y se reconstruye qué habría
producido M1 uno, dos y tres meses antes. La identificación del pico usa datos posteriores solo para
seleccionar el evento de análisis; las distribuciones se calculan exclusivamente con la información
disponible en cada origen.

El resultado es evidencia ilustrativa: hay dos episodios y no se usa para seleccionar el modelo ni para
tocar la prueba final reservada. La tabla se regenera con `python -m riesgo_bolsa.crisis`.
