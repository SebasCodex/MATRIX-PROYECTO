# Informe de trabajo realizado — MATRIX Sprint 2

**Proyecto:** MATRIX · GO Service LATAM
**Sprint:** 2 — datos reales, catálogos e indicadores
**Fecha del informe:** viernes 11 de diciembre de 2026
**Rama de trabajo:** `correcciones` (pusheada en `origin/correcciones`)
**Rama de integración:** `01` (intacta en `6ebfaa6`)
**Último commit al escribir:** `0004f35`
**Pruebas:** 122 aprobadas

---

## 1. Resumen ejecutivo

Se procesaron los **706 reportes reales aprobados** y se dejó armado el flujo completo de MATRIX:

- Limpieza y control de calidad.
- Anonimización de campos y texto libre.
- Catálogo de motivos con cobertura real.
- Catálogos base de causas, equipos, técnicos y repuestos.
- Fichas por reporte, deterministas y con capa de modelos mock/real.
- Esquema de wiki v2 revalidado con fichas reales.
- Ingesta de wiki en modo simulado.
- Guía de diagnóstico por línea.
- Indicadores calculados con scripts.
- Contrato MATRIX v1 con RP-TECH.
- Documentación de entrega y muestra para compartir.

Lo que falta no es código: son claves de modelos, revisiones del técnico, acuerdo con RP-TECH y el cierre de entrega.

---

## 2. Equipo y responsabilidades

| Persona | Responsabilidad en el reparto |
|---|---|
| **Marco** | Coordinación, integración, T11 y T12; correcciones sobre datos reales. |
| **Renzo** | T05 · Fichas y piloto de modelo. |
| **Esteban** | T02 · Anonimización, T07 · Ingesta y T08 · Guía por línea. |
| **Luis** | T09 · Indicadores y T10 · Prueba de consulta. |

Aportes previos del equipo:

- T01, T03, T04 y T06 fueron trabajados antes en la rama compartida, con datos sintéticos.
- La rama `origin/feature/s2-t07-ingesta-wiki` fue aportada por un compañero y luego corregida e integrada en `correcciones`.

---

## 3. Línea de commits

| Commit | Contenido |
|---|---|
| `887ace8` | Correcciones T01/T02: parseo OCR, anonimización de texto libre. |
| `77c7875` | Merge de T05 desde `origin/feature/s2-t05-fichas-piloto`. |
| `fcc704d` | Corrección T05: catálogos, resultado y tiempo en sitio. |
| `e04c636` | T03/T04/T05/T06: cobertura real, fichas y esquema. |
| `dddd9ad` | Merge de T07 desde `origin/feature/s2-t07-ingesta-wiki`. |
| `5eb981c` | T08: guía por línea desde fichas reales. |
| `417e086` | T07: IDs reales y páginas canónicas. |
| `f3c763b` | T09: indicadores desde fichas reales. |
| `e083df0` | T11: contrato MATRIX v1 y relaciones. |
| `7309908` | T12: flujo real, `.env`, entrega y reporte borrador. |
| `0004f35` | T05: cliente de modelos y fichas mock/real. |

---

## 4. Trabajo por tarea

### T01 · Importación de los reportes reales

**Qué se hizo**

- Se adaptó la limpieza al JSON real de RP-TECH.
- Los campos OCR vienen como diccionarios (`{'valor': ...}`); ahora se desempaquetan.
- Los campos corregidos de la raíz tienen prioridad sobre el OCR duplicado.
- Se ignoran metadatos internos que no son contenido del reporte.
- Se normalizaron fechas en español y formatos `m-d-y`.
- Se normalizaron horas compactas o incompletas y se marcaron las ambiguas.

**Archivos**

- `scripts/comun.py`
- `scripts/limpieza.py`
- `scripts/informe_calidad.py`
- `docs/calidad-datos.md`
- `docs/calidad-datos-706.csv`

**Resultados**

- 706 reportes procesados; un Markdown por reporte.
- 10.032 campos con contenido; **0 perdidos**.
- 8 fechas imposibles, 9 sin fecha, 6 sin talonario.
- 592 reportes con 1.136 horas ambiguas; **0 horas inválidas**.
- 11.812 valores `null` convertidos a vacío.

**Pendiente:** nada de código.

---

### T02 · Anonimización del texto libre

**Qué se hizo**

- Se anonimizaron los 706 reportes reales.
- Se reemplazaron clientes, técnicos y equipos por códigos persistentes.
- Se procesó el texto libre: procedimiento, conclusión y recomendaciones.
- Se corrigió una colisión entre un nombre de cliente y un modelo.
- El verificador usa límites de palabra y no marca el campo modelo.

**Archivos**

- `scripts/anonimizar.py`
- `scripts/privacidad.py`
- `scripts/verificar_anonimizacion.py`
- `docs/entregas/2026-12-09-T02.md`

**Resultados**

- 706 reportes anonimizados.
- 159 clientes codificados.
- **0 coincidencias en 706 archivos.**
- 149 reemplazos en texto libre, en 78 reportes.
- Muestra de 30 reportes generada para revisión manual.

**Pendiente:** revisión manual de la muestra por el técnico.

---

### T03 · Catálogo de motivos

**Qué se hizo**

- Se analizaron los 404 motivos distintos de 629 reportes.
- El catálogo pasó de 30 a **54 motivos** y 52 reglas declarativas.
- Se agregaron categorías reales: calibración, mantenimiento, instalación, inspección, cambio de cabezal, tapado, secado, cambio de repuesto, etc.
- Se generó el export para RP-TECH.

**Archivos**

- `config/catalogos/motivos.json` (versión 1.1.0)
- `config/catalogos/exportacion_motivos_v1.json`
- `scripts/catalogos.py`
- `docs/catalogo-motivos.md`

**Resultados**

- **`otro`: 21 de 629 = 3,34 %** (debajo del 5 %).
- 608 reportes asignados a un motivo del catálogo.
- Muestra de 50 asignaciones generada para el técnico.

**Pendiente:** revisión de la muestra de 50 y aprobación de la taxonomía.

---

### T04 · Catálogos de causas, equipos, técnicos y repuestos

**Qué se hizo**

- Se midió la cobertura real de los cuatro catálogos.
- Se completó el catálogo de técnicos con los 54 códigos reales anonimizados.
- Se documentaron las brechas de equipos y repuestos.

**Archivos**

- `config/catalogos/causas.json`
- `config/catalogos/equipos.json`
- `config/catalogos/tecnicos.json`
- `config/catalogos/repuestos.json`
- `docs/catalogos.md`

**Resultados**

| Catálogo | Valores reales | Cobertura |
|---|---:|---:|
| Causas | 0 | sin entradas |
| Equipos | 672 | 0,00 % |
| Técnicos | 703 | **100,00 %** |
| Repuestos | 148 | 8,11 % |

**Pendiente:** revisión técnica de causas y repuestos; fuente con cabezales y ancho por equipo. No se inventaron especificaciones.

---

### T05 · Fichas por reporte y piloto de modelo

**Qué se hizo**

- Se corrigió el pipeline de fichas:
  - `sin_resultado` coherente con `resultado`.
  - `motivo_id` y `causa_id` desde catálogos.
  - `tiempo_sitio` desde hora de llegada y salida.
  - `resultado` desde conclusión o estado del equipo.
- Se generaron fichas deterministas para los 706 reportes.
- Se agregó la capa de modelos:
  - `scripts/modelos.py` para Anthropic y DeepSeek.
  - Modo mock sin claves.
  - Modo real con claves, IDs, tarifas, reintentos y control de gasto.
  - `scripts/fichas_modelo.py` para generar fichas con modelo real o mock.
  - Validación de JSON, catálogos, resultado y citas.

**Archivos**

- `scripts/fichas.py`
- `scripts/fichas_modelo.py`
- `scripts/modelos.py`
- `config/modelos.json`
- `esquema/ficha.md`
- `docs/fichas.md`
- `docs/entregas/2026-12-11-T05.md`

**Resultados**

- 706 fichas deterministas, 0 errores.
- 608 motivos asignados; 21 en `otro`; 77 sin motivo.
- 655 fichas con tiempo calculado.
- 269 resueltos, 103 no resueltos, 334 sin resultado explícito.
- 0 inconsistencias de `sin_resultado`.
- 100 fichas mock generadas en 1,4 s, costo USD 0,00.

**Pendiente:** piloto real 100 × 2, revisión de 30 fichas por modelo y decisión de proveedor. Requiere claves, IDs, versiones y tarifas.

---

### T06 · Esquema de wiki v2

**Qué se hizo**

- Se revalidó el esquema con 10 fichas reales anonimizadas.
- Se agregó el origen `fichas` y se permitió `simulado`.
- El verificador ignora `index.md`, `log.md` y `SIMULADO.md`.

**Archivos**

- `config/esquema_wiki.json`
- `scripts/verificar_esquema.py`
- `pruebas/datos_esquema/wiki_real_10/`
- `docs/esquema-v2.md`

**Resultados**

- 9 páginas, 10 citas.
- Una página agrupa dos frases distintas del mismo motivo.
- Verificador en verde.

**Pendiente:** aprobación de umbrales por el técnico.

---

### T07 · Ingesta real de la wiki

**Qué se hizo**

- Se integró la rama `origin/feature/s2-t07-ingesta-wiki`.
- Se corrigió para IDs reales: `R-0005-C`, UUID y `R-######`.
- Se corrigió la comparación del número de reporte con o sin prefijo.
- Se corrigió la verificación de privacidad para evitar falsos positivos.
- Se eliminó la creación de una página por frase: ahora solo páginas canónicas de motivo y frecuencia.
- Se agregó `origen: simulado` al esquema y se ignoran archivos de infraestructura.

**Archivos**

- `scripts/ingesta.py`
- `scripts/verificar_wiki.py`
- `scripts/catalogos.py`
- `scripts/verificar_esquema.py`
- `docs/ingesta-real.md`
- `docs/entregas/2026-12-15-T07.md`

**Resultados**

- 706 reportes en 71 lotes.
- 61 páginas: 29 motivos × falla/frecuencia, más índice y log.
- **0 enlaces rotos, 0 citas faltantes, 0 citas inexistentes, 0 huérfanas, 0 colisiones, 0 páginas canónicas faltantes.**
- **20 de 20 afirmaciones al azar** verificadas contra su fuente.

**Pendiente:** generar la wiki con el modelo real elegido.

---

### T08 · Guía de diagnóstico por línea

**Qué se hizo**

- Se implementó `scripts/guia_lineas.py`.
- Se asignaron reportes a DTF, sublimación, UV, láser y ecosolvente.
- Se agruparon síntomas por motivo, causas por evidencia, pasos por resultado y repuestos.
- Cada afirmación incluye conteo y reportes de respaldo.

**Archivos**

- `scripts/guia_lineas.py`
- `pruebas/test_guia_lineas.py`
- `docs/guia-lineas.md`
- `docs/entregas/2026-12-15-T08.md`

**Resultados**

- 610 casos asignados a una línea.
- 5 líneas × 5 síntomas.
- Nivel `frecuente` hasta validación de Héctor.

**Pendiente:** validación de Héctor.

---

### T09 · Indicadores calculados con scripts

**Qué se hizo**

- Se implementó `scripts/indicadores.py`.
- Se calcularon tiempos, tarifario, facturación, día/hora, fallas/causas/repuestos, posventa e índice por técnico.
- La posventa con nombres se genera solo en local.

**Archivos**

- `scripts/indicadores.py`
- `pruebas/test_indicadores.py`
- `docs/indicadores.md`
- `docs/entregas/2026-12-15-T09.md`

**Resultados**

- 610 registros con línea; 570 con tiempo.
- Mediana global: 100 min; P75: 220 min.
- 2.803 horas facturables.
- USD 132.301,60 con IGV 18 %.
- 81 casos de posventa local.

**Pendiente:** revisión de Coordinación y validación del tarifario.

---

### T10 · Prueba de consulta

**Qué se hizo**

- Se actualizaron los patrones de IDs reales en los scripts de banco y consulta ciega.
- El mecanismo está listo para recibir las preguntas.

**Archivos**

- `scripts/banco_preguntas.py`
- `scripts/preparar_consulta_ciega.py`
- `scripts/preparar_consulta_ciega_real.py`
- `pruebas/banco_preguntas.csv`

**Pendiente**

- 30 preguntas escritas por un técnico antes de ver la wiki.
- Calificación ciega `Acierto` / `Sirve` / `No sirve`.
- Tabla de citas correctas, incorrectas y datos inventados.
- No se inventaron preguntas ni resultados.

---

### T11 · Contrato MATRIX v1 con RP-TECH

**Qué se hizo**

- Se redactó el contrato con catálogos, relación motivo → causa → repuesto, tabla de fichas, tarifario y evento de ingesta.
- Se creó la versión machine-readable de relaciones.

**Archivos**

- `docs/contrato-matrix.md`
- `config/contrato/relaciones.json`

**Pendiente**

- Acuerdo formal con RP-TECH.
- Catálogos cargados en su proyecto de pruebas.
- Aprobación de Coordinación.

---

### T12 · Documentación y entrega

**Qué se hizo**

- README con el flujo real completo.
- `.env.example` con límites USD 80 / USD 15.
- `scripts/entrega.ps1` actualizado con el CSV de calidad permitido.
- Informe borrador `docs/entregas/2026-12-15.md`.
- Paquete de muestra `C:\MATRIX-datos\muestra-sprint2.zip` (local, no versionado).

**Pendiente**

- Merge `correcciones` → `01` → `main`.
- Bundle, clon limpio, `git ls-files`, hash y tamaño.
- Prueba independiente del README por alguien que no participó.

---

## 5. Cifras clave

| Indicador | Valor |
|---|---:|
| Reportes procesados | 706 |
| Campos con contenido | 10.032 |
| Campos perdidos | 0 |
| Nombres en fuentes | 0 |
| Motivos en catálogo | 54 |
| Cobertura `otro` | 3,34 % |
| Fichas deterministas | 706 |
| Fichas mock de prueba | 100 |
| Páginas de wiki | 61 |
| Enlaces rotos | 0 |
| Citas inexistentes | 0 |
| Casos en guía por línea | 610 |
| Servicios con tiempo | 570 |
| Mediana de tiempo | 100 min |
| P75 de tiempo | 220 min |
| Horas facturables | 2.803 |
| Facturación estimada | USD 132.301,60 |
| Casos de posventa local | 81 |
| Pruebas | 122 |

---

## 6. Verificación

- `python -m unittest discover -s pruebas` → **122 OK**.
- `verificar_anonimizacion.py` → **0 coincidencias en 706 archivos**.
- `verificar_wiki.py` → **0 enlaces rotos, 0 citas inexistentes, 0 huérfanas, 0 colisiones**.
- `verificar_esquema.py` → **esquema válido con 61 páginas y 706 fuentes**.
- 20 de 20 afirmaciones de T07 coinciden con su reporte fuente.

---

## 7. Privacidad

- La exportación original y la tabla de códigos quedan en `C:\MATRIX-datos`, fuera del repositorio y de OneDrive.
- El repositorio no contiene `raw/`, `limpio/`, `fuentes/`, `datos_privados/`, `.env` ni la posventa con nombres.
- Los nombres reales no se envían a los modelos.
- La posventa con nombres se genera solo en `resultados_privados/`.
- La anonimización es reversible solo con la tabla privada local.

---

## 8. Bloqueos actuales

| Bloqueo | Qué desbloquea |
|---|---|
| Claves Anthropic y DeepSeek | Piloto real T05, wiki real T07, costos reales. |
| IDs, versiones y tarifas de modelos | Ejecución real y decisión de proveedor. |
| Técnico disponible | T02, T03, T04, T06, T08, T10 y revisión de fichas. |
| RP-TECH | Acuerdo, carga de catálogos y evento de ingesta. |
| Coordinación | Tarifario, aprobaciones y cierre. |

---

## 9. Artefactos principales

| Artefacto | Ruta |
|---|---|
| Calidad de datos | `docs/calidad-datos.md`, `docs/calidad-datos-706.csv` |
| Anonimización | `docs/entregas/2026-12-09-T02.md` |
| Catálogo de motivos | `config/catalogos/motivos.json`, `docs/catalogo-motivos.md` |
| Catálogos base | `config/catalogos/`, `docs/catalogos.md` |
| Fichas | `docs/fichas.md`, `docs/entregas/2026-12-11-T05.md` |
| Esquema wiki | `config/esquema_wiki.json`, `docs/esquema-v2.md` |
| Ingesta | `docs/ingesta-real.md`, `docs/entregas/2026-12-15-T07.md` |
| Guía por línea | `docs/guia-lineas.md` |
| Indicadores | `docs/indicadores.md` |
| Contrato | `docs/contrato-matrix.md`, `config/contrato/relaciones.json` |
| Entrega | `docs/entregas/2026-12-15.md` |
| Muestra para compartir | `C:\MATRIX-datos\muestra-sprint2.zip` |

---

## 10. Conclusión

El proyecto quedó funcional sobre los 706 reportes reales y con el flujo completo probado en modo determinista/mock. La deuda restante es de insumos humanos y claves, no de arquitectura: falta el piloto real de modelos, las revisiones del técnico, el acuerdo con RP-TECH y el cierre formal de entrega.
