# Proyección de costo para 1434 reportes

No se debe usar una cifra simulada como proyección real.

## Fórmula

Para cada modelo:

```text
costo_promedio_por_lote_real =
    costo_real_acumulado_verificado / cantidad_de_lotes_reales

costo_por_reporte_real =
    costo_real_acumulado_verificado / reportes_reales_distintos

lotes_de_1434 =
    ceil(1434 / tamaño_de_lote)

costo_proyectado =
    costo_por_reporte_real * 1434
```

El comparador debe tomar el costo real de `metricas/lotes.csv`, no tarifas ilustrativas.
Debe conservar los límites USD 25 Claude y USD 10 DeepSeek y registrar la proyección sin
presentarla como certeza.

## Bloqueo del veredicto

`scripts/comparar.py` seguirá bloqueando la recomendación hasta tener:

- todas las filas con `modo=real`;
- `tarifas_real_verificadas: true`;
- resultados reales T08 con al menos 30 preguntas por perfil.
