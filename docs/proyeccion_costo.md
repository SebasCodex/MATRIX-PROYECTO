# Proyección de costo para 1434 reportes con Gemini

No se debe usar una cifra simulada como proyección real ni reutilizar tarifas de otros proveedores.

## Fórmula

```text
costo_por_reporte_real = costo_real_acumulado_verificado / reportes_reales_distintos
costo_proyectado = costo_por_reporte_real * 1434
```

El cálculo solo puede realizarse cuando `metricas/lotes.csv` contenga ejecuciones reales de Gemini y las tarifas de `config/tarifas.json` hayan sido verificadas oficialmente. La configuración incluida mantiene los valores de tarifa en `null`, por lo que no existe todavía una proyección real válida.

## Bloqueo

No habilitar el modo real hasta tener anonimización verificada, clave autorizada, modelo disponible, tarifas oficiales y aprobación de Coordinación. El control preventivo debe detener el lote si la estimación alcanza el 80% del límite aprobado para Gemini.
