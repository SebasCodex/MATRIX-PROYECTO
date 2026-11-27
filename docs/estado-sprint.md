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
| T07 Banco de preguntas | parcial | `pruebas/banco_preguntas.csv` tiene 30 filas vacías con cuotas correctas; `scripts/verificar_frecuencias.py` cuenta y coteja respaldo en fuentes. Pruebas sintéticas aprobadas. | El técnico debe redactar las 30 preguntas, respuestas esperadas y citas de respaldo; luego ejecutar el verificador con sus fuentes. |
| T08 Consulta ciega | parcial | `scripts/preparar_consulta_ciega.py`, `scripts/resumir_consulta_ciega.py` y plantilla de respuestas; orden A/B balanceado, clave local y citas verificadas. Pruebas sintéticas aprobadas. | Se necesitan respuestas reales de las dos wikis, calificación humana e inventario humano de afirmaciones inventadas; sin ello no hay resultados de calidad. |
| T09 Comparación | pendiente | No existe informe calculado. | Generar comparación desde registros; no recomendar modelo con mediciones simuladas. |
| T10 Obsidian | pendiente | No existen carpetas wiki ni instrucciones para abrir bóvedas. | Documentar uso y solicitar a una persona la captura de Obsidian. |
| T11 Documentación y entrega | parcial | README actualizado, `requirements.txt` incluye pytest y `.env.example` contiene solo nombres/valores vacíos de API más límites. | Crear `scripts/entrega.sh`, documentar el proceso completo desde cero y ejecutar validación de entrega/clon limpio. |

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
