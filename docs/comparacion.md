# Comparación de perfiles (T09)

Registros: `metricas/lotes.csv` (20 filas). Tarifas: `config/tarifas.json`. Perfiles comparados: `claude-sim`, `deepseek-sim` (2 perfiles).

## Veredicto

No es posible recomendar un modelo con los datos actuales.

- Entradas faltantes:
  - Modo real en todas las filas comparadas (`modo=real`).
  - `tarifas_real_verificadas: true` en `config/tarifas.json`.
  - Resultados de calidad T08 en `metricas/calidad_t08.json`.
- Estado: bloqueado.

## Métricas operativas

> Aviso: 20 de 20 filas tienen `modo=simulado` (perfiles: `claude-sim`, `deepseek-sim`). Las cifras derivadas son ilustrativas y no son mediciones de costo, calidad o velocidad de los proveedores reales.

| Perfil | Reportes | Tokens entrada/reporte | Tokens salida/reporte | USD/reporte | USD total | Duración media (s) | Errores | Archivos creados | Archivos modificados |
|---|---|---|---|---|---|---|---|---|---|
| `claude-sim` | 100 | 282.86 | 201.30 | 0.003868 | 0.386808 | 0.07 | 0 | 109 | 72 |
| `deepseek-sim` | 100 | 282.86 | 202.10 | 0.000164 | 0.016408 | 0.06 | 0 | 109 | 72 |

### Paridad de IDs por lote

La paridad de IDs de reportes se cumple en los 10 lotes compartidos.

## Métricas estructurales

| Perfil | Páginas | Enlaces rotos | Páginas sin citas | Citas inexistentes | Páginas huérfanas |
|---|---|---|---|---|---|
| `claude-sim` | not available | not available | not available | not available | not available |
| `deepseek-sim` | not available | not available | not available | not available | not available |

Las celdas `not available` indican que `analizar_wiki` no pudo leer la wiki del perfil con las fuentes disponibles; no se sustituyen por cero.

## Entradas y método

- Registros: `metricas/lotes.csv`; tarifas: `config/tarifas.json`; calidad T08: `metricas/calidad_t08.json`; wikis: `wiki-<perfil>` con fuentes en `fuentes/`.
- Agregación: perfiles en orden ascendente y filas ordenadas por `(perfil, lote)`; cada valor por reporte es el total del perfil dividido por su cantidad de IDs distintos.
- Formatos: USD con 6 decimales; segundos con 2 decimales; tokens por reporte con 2 decimales.
- Condiciones de la recomendación: todas las filas con `modo=real`; `tarifas_real_verificadas: true` en `config/tarifas.json`; resultados T08 en `metricas/calidad_t08.json` con `puntaje_total` numérico y `n_preguntas` entero mayor o igual a 30 por perfil comparado.
- Este informe no ordena ni clasifica modelos: presenta métricas descriptivas.
