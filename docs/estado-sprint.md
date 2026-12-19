# Estado del Sprint 1

Auditoría realizada el 2026-11-27 antes de continuar la implementación. No se
inspeccionaron archivos dentro de `raw/`, `fuentes/` ni `datos_privados/`.

| Tarea | Estado | Evidencia | Qué falta |
|---|---|---|---|
| T01 Limpieza | hecha | Commits A/B/C `8c8e572`, `3c7c330`, `6f2bad8`; prueba de 100 reportes con 1967 campos, 0 perdidos y 87.4% estimado. | Integrar el flujo con la capa de fuentes anonimizadas, conservando el paso de limpieza intermedio. |
| T02 Anonimización | simulada | Commits A/B/C `e588f56`, `b99e86b`, `2613104`; optimización `64d0b4d`; 10 reportes sintéticos anonimizados, cero coincidencias y 10 reversiones correctas. | Repetir validación con los 10 reportes reales completos cuando Coordinación los entregue. |
| T03 Esquema | hecha | Commits A/B/C `1790789`, `abac3d5`, `1d4c933`; los archivos son idénticos y T04 prueba ingirió 5 fuentes anonimizadas por perfil. | Nada para los criterios simulados; falta validar con exportación real cuando se entregue. |
| T04 Ingesta dual | simulada | `scripts/ingesta.py`, `config/tarifas.json`; pytest ingiere los mismos 5 reportes en Claude-sim y DeepSeek-sim, registra versiones/tokens/costo y valida citas/enlaces. | Modo real bloqueado hasta recibir claves y verificar tarifas oficiales; ninguna llamada real ejecutada. |
| T05 Piloto | simulada | `metricas/lotes.csv`: 20 filas; 10 lotes por `claude-sim` y `deepseek-sim`, mismos 100 IDs por orden, sin errores; ambas wikis tienen log e índice. | Repetir con fuentes reales y modelos reales; costos/tokens actuales son estimaciones simuladas. |
| T06 Revisión | parcial | `scripts/verificar_wiki.py`, `pruebas/test_verificar_wiki.py` y revisiones simuladas del 2026-11-27: 0 problemas estructurales en ambas wikis. | Repetir con fuentes reales y completar la revisión técnica humana. |
| T07 Banco de preguntas | parcial | `pruebas/banco_preguntas.csv` conserva sus 30 filas vacías y cuotas; `pruebas/datos_sinteticos/banco_sintetico.csv` incluye 30 preguntas claramente marcadas y sus cinco frecuencias coinciden con 15 fuentes sintéticas. | El técnico debe redactar las 30 preguntas, respuestas esperadas y citas de respaldo reales; luego ejecutar el verificador con sus fuentes. |
| T08 Consulta ciega | parcial | `scripts/generar_respuestas_sinteticas.py`, `scripts/preparar_consulta_ciega.py` y `scripts/resumir_consulta_ciega.py`; respuestas de reglas marcadas como simuladas, asignación separada y citas comprobadas. La revisión de prueba deja calificaciones vacías y no produce métricas. | Se necesitan preguntas del técnico, respuestas obtenidas realmente de ambas wikis y evaluación ciega humana; sin ello no hay resultados de calidad. |
| T09 Comparación | pendiente | No existe informe calculado. | Generar comparación desde registros; no recomendar modelo con mediciones simuladas. |
| T10 Obsidian | pendiente | No existen carpetas wiki ni instrucciones para abrir bóvedas. | Documentar uso y solicitar a una persona la captura de Obsidian. |
| T11 Documentación y entrega | parcial | README actualizado, `requirements.txt` incluye pytest y `.env.example` contiene solo nombres/valores vacíos de API más límites. | Crear `scripts/entrega.sh`, documentar el proceso completo desde cero y ejecutar validación de entrega/clon limpio. |

## Preparación sin datos reales

- T04/T05: existe la guía de modo real y límites, pero no hay claves ni ejecuciones reales.
- T09: el comparador está implementado y bloquea recomendaciones sin modo real, tarifas verificadas y calidad T08 real.
- T06: revisión sintética cerrada y wikis sintéticas regeneradas con 0 citas inexistentes.
- T10: enlaces comprobados; estado listo para captura humana, sin imágenes fabricadas.
- T07/T08: validadores y presentación humana implementados; banco y calificación reales pendientes.
- T11: entrega PowerShell ejecutada en clon limpio con salida real registrada.

## Auditoría inicial

- Rama `main`, commit inicial de auditoría `64d0b4d`; árbol de trabajo limpio.
- Ramas existentes: `main`, `feature/T01-limpieza`; `feature/T02-anonimizacion`
  existe en remoto.
- Python 3.10.11 y Git 2.51.0.windows.1 disponibles.
- La suite existente pasó: 2 pruebas, `OK`. Los comandos `--help` de limpieza,
  anonimización y verificación respondieron correctamente.
- `.gitignore` excluye `.env`, `raw/`, `fuentes/`, `limpio/`, `datos_privados/`,
  `node_modules/` y `*.bundle`, pero aún no excluye `.venv/` de forma explícita.
- La exportación de RP-TECH y las claves de API no están disponibles. El alcance
  siguiente se limita a fuentes sintéticas y modo simulado; no se hacen llamadas
  de red ni se presentan métricas simuladas como resultados reales.
