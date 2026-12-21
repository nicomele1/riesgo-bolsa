# Riesgo-bolsa

Proyecto de riesgo financiero con datos públicos de XM y NOAA.

## Reglas

- Código, nombres y docstrings en inglés; documentación y reportes en español.
- No inventar datos ni sobrescribir una observación publicada.
- Toda consulta externa debe quedar en caché local y ser reproducible.
- DuckDB debe permanecer en `>=1.1,<2` por compatibilidad con el equipo sin AVX.

## Comandos

```bash
make setup
make data
make test
make lint
```
