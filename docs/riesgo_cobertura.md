# Pérdida, riesgo y cobertura

## Definiciones

En el escenario $s$, con demanda $Q_{sd}$, precio $P_{sd}$, contrato $K$ y fracción cubierta $c$:

$$L_s(c)=\sum_d Q_{sd}[cK+(1-c)P_{sd}]-K\sum_d Q_{sd}=(1-c)\sum_d Q_{sd}(P_{sd}-K)=(1-c)\,L_s(0).$$

El presupuesto es el costo a $K$ de la demanda de ese mismo escenario. Por eso $L_s(1)=0$ siempre. Es
una identidad contable, no una ventaja del contrato.

La pérdida en COP/kWh divide $L_s$ por la energía de su escenario. La identidad se conserva. En lo que
sigue, $m$ es la media de $L(0)$ y $E=\mathrm{ES}_\alpha(L(0))$.

## Por qué media + λ·ES no dice nada

El ES es positivamente homogéneo: $\mathrm{ES}(aX)=a\,\mathrm{ES}(X)$ si $a\ge 0$. Como $1-c\ge 0$,

$$J(c)=\mathbb E[L(c)]+\lambda\,\mathrm{ES}(L(c))=(1-c)(m+\lambda E).$$

$J$ es lineal en $c$. Su mínimo en $[0,1]$ está en un extremo:

- si $m+\lambda E>0$, la solución es $c=1$;
- si $m+\lambda E<0$, la solución es $c=0$;
- si es cero, cualquier $c$ sirve.

Si $m\ge 0$, entonces $E\ge m\ge 0$ y $c=1$ es óptimo para todo $\lambda\ge 0$. Si $m<0$ y $E>0$, la decisión
salta en

$$\lambda^*=-\frac{m}{E}.$$

Si $m<0$ y $E\le 0$, no hay pérdida que cubrir y $c=0$. Así, la "frontera" son dos puntos. La tabla lo
comprueba en una rejilla justo por debajo y por encima del umbral. El guion indica que la media no es
negativa y no hay salto.

<!-- BEGIN:lambda -->
| K (COP/kWh) | Media | ES | λ umbral | c con 0,9 λ | c con 1,1 λ |
|---|---:|---:|---:|---:|---:|
| 252 | 808 | 2.375 | 0,000 | – | – |
| 336 | 724 | 2.291 | 0,000 | – | – |
| 419 | 640 | 2.207 | 0,000 | – | – |
| 503 | 556 | 2.123 | 0,000 | – | – |
| 671 | 388 | 1.956 | 0,000 | – | – |
| 1.007 | 53 | 1.620 | 0,000 | – | – |
| 1.174 | -115 | 1.452 | 0,079 | 0 | 1 |
| 1.342 | -283 | 1.284 | 0,220 | 0 | 1 |
<!-- END:lambda -->

## La pregunta que sí tiene respuesta

$$\min_{0\le c\le 1}\ \mathbb E[L(c)]\quad\text{sujeto a}\quad \mathrm{ES}_\alpha(L(c))\le R,\qquad R\ge 0.$$

$R$ es un límite de riesgo en COP/kWh. Está en `config/assumptions.yaml` y es **ilustrativo**. Con
$\mathbb E[L(c)]=(1-c)m$ y $\mathrm{ES}(L(c))=(1-c)E$:

- **Media positiva o cero.** $c=1$ da la menor media y riesgo cero. El límite no importa.
- **Media negativa y $E\le R$.** Cubrir encarece y el límite ya se cumple: $c=0$.
- **Media negativa y $E>R$.** Se cubre lo mínimo que cumple el límite: $c=1-R/E$.

## Programa convexo

Con Rockafellar y Uryasev, el límite se escribe con restricciones lineales:

$$u_s\ge 0,\qquad u_s\ge L_s(c)-\eta,\qquad \eta+\frac{1}{(1-\alpha)S}\sum_s u_s\le R.$$

Están en `coverage_constraints`, en `src/riesgo_bolsa/hedge.py`. Las pruebas las comparan con casos
hechos a mano y con la fórmula.

<!-- BEGIN:comprobacion -->
La mayor diferencia entre CVXPY y la fórmula en 40 casos es menor que 0,0001.
<!-- END:comprobacion -->

## Sensibilidad a K y a R

Cobertura óptima en el origen del informe:

<!-- BEGIN:sensibilidad -->
| K (COP/kWh) | R = 0 | R = 25 | R = 50 | R = 100 | R = 200 |
|---|---:|---:|---:|---:|---:|
| 252 | 100,0 % | 100,0 % | 100,0 % | 100,0 % | 100,0 % |
| 336 | 100,0 % | 100,0 % | 100,0 % | 100,0 % | 100,0 % |
| 419 | 100,0 % | 100,0 % | 100,0 % | 100,0 % | 100,0 % |
| 503 | 100,0 % | 100,0 % | 100,0 % | 100,0 % | 100,0 % |
| 671 | 100,0 % | 100,0 % | 100,0 % | 100,0 % | 100,0 % |
| 1.007 | 100,0 % | 100,0 % | 100,0 % | 100,0 % | 100,0 % |
| 1.174 | 100,0 % | 98,3 % | 96,6 % | 93,1 % | 86,2 % |
| 1.342 | 100,0 % | 98,1 % | 96,1 % | 92,2 % | 84,4 % |
<!-- END:sensibilidad -->

Y en los orígenes históricos:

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
