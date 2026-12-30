# Prueba de crisis

**Regla.** Un episodio de El Niño son al menos cinco temporadas ONI seguidas con anomalía de 0,5 o más.
La aplica `el_nino_episodes` sobre el archivo de NOAA CPC. Se estudian los episodios terminados antes
del periodo reservado.

**Corrección del 29 de diciembre de 2026.** La versión anterior decía usar esta regla, pero los
episodios estaban escritos a mano. Faltaban dos. Además, el pico de "2023–2024" caía en octubre de 2024,
cuando El Niño ya había terminado, y los pronósticos no apuntaban al mes del pico. La tabla vieja,
`crisis_m1.csv`, se conserva.

**Qué se mide.** El pico es el mes de mayor precio dentro del episodio. Se elige mirando hacia atrás.
Los pronósticos sí usan solo lo conocido en cada origen, y apuntan al precio medio de ese mes.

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

<!-- BEGIN:crisis_modelos -->
Veces que el precio observado cayó dentro del intervalo del 90 %: M0 6 de 12, M1 9 de 12, M2 6 de 12, M3 3 de 12.
<!-- END:crisis_modelos -->

Son pocos episodios. En el primero solo había unos meses de historia. No se usa para elegir modelo.
NOAA revisa el ONI, así que un episodio débil puede entrar o salir de la lista en el futuro.
