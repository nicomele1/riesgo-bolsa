# Riesgo de compras en bolsa eléctrica colombiana

Este proyecto estima la distribución de pérdidas a 30 días de un comercializador ilustrativo que compra
parte de su demanda en la bolsa colombiana. Reportará VaR, ES y una fracción de cobertura obtenida con
un programa convexo.

El comercializador no representa una empresa real: su demanda será una fracción fija de `DemaCome` del
sistema. Todos los supuestos, fuentes y limitaciones se registran antes de interpretar resultados.

## Estado

La ingesta de XM está en construcción. Todavía no hay resultados de riesgo ni una recomendación de
cobertura. No se inventarán datos para completar el pipeline.

## Fuentes

- [API pública de XM](https://github.com/EquipoAnaliticaXM/API_XM)
- [Índices ENSO de NOAA CPC](https://www.cpc.ncep.noaa.gov/data/indices/)
- [Forecast-Energy-StockChange-Colombia](https://github.com/POLUX89/Forecast-Energy-StockChange-Colombia), referencia sobre revisiones y rezagos
- [XM Lakehouse](https://github.com/ferserna95/xm-lakehouse), referencia sobre capas de datos y validación

## Ejecución

```bash
make setup
make data
make test
make lint
```
