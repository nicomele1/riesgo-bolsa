# Pérdida, riesgo y cobertura

La pérdida de una trayectoria se calcula frente al presupuesto de contratar toda la demanda al precio
`K`. Para una cobertura `c`, el costo es:

\[
C(c)=\sum_d Q_d[cK+(1-c)P_d],\qquad L(c)=C(c)-B.
\]

La primera simulación usa trayectorias conjuntas históricas de precio y demanda, con bloques contiguos
de 30 días y semilla fija. Esto conserva la dependencia entre ambas variables y no usa observaciones
del periodo final reservado.

La cobertura resuelve el programa de Rockafellar–Uryasev con CVXPY. Como la pérdida de cada escenario
es afín en `c`, las restricciones son lineales y el objetivo es convexo. `make risk` guarda la frontera
entre aversión al riesgo, cobertura, VaR y ES.

La cobertura completa siempre produce pérdida aproximadamente nula bajo esta definición de presupuesto.
Eso es una identidad contable, no evidencia de que sea económicamente óptima. La decisión depende de
`K`, de la aversión al riesgo y de los costos contractuales que todavía no se modelan.
