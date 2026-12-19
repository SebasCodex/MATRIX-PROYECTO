# MATRIX · Sprint 2 — Marco · Contrato y entrega

**Tareas:** T11 · Contrato MATRIX v1 con RP-TECH + T12 · Documentación y entrega
**Ramas:** `feature/s2-t11-contrato-rptech` · `feature/s2-t12-docs-entrega`
**Fecha límite:** martes 15 de diciembre, 18:00
**Revisa:** Luis (T12, prueba independiente)

---

## T11 · Contrato MATRIX v1 con RP-TECH

**Archivos:** `docs/contrato-matrix.md`, `config/contrato/*.json`
**Depende de:** T03/T04 (hechos) y T09 (tarifario, en curso)

### A · Implementación

- Motivos: id, nombre, definición, línea.
- Causas: lista cerrada + `no se determinó`.
- Relación motivo → causas probables → repuestos sugeridos.
- Fichas: campos, tipos, obligatoriedad y origen.
- Tarifario base: horas estándar × USD 40 + IGV, por hora o fracción.
- Ingesta: evento de reporte cerrado, campos mínimos, idempotencia y qué pasa si falta un dato.
- Versión, fecha y responsables.

### B · Verificación

- Acuerdo con RP-TECH.
- Catálogos cargados en el proyecto de pruebas de RP-TECH.
- Aprobación de Coordinación.

### C · Documentación

- `docs/contrato-matrix.md` final + acta o correo de aprobación.

**Aceptación:** contrato en el repo y catálogos cargados en RP-TECH.

---

## T12 · Documentación y entrega

**Archivos:** `README.md`, `.env.example`, `scripts/entrega.sh`, `docs/entregas/2026-12-15.md`

### A · Implementación

- README desde cero con datos reales: importación, anonimización, catálogos, fichas, indicadores, wiki y verificación.
- `.env.example` completo, solo nombres y valores vacíos.
- `scripts/entrega.sh` actualizado al flujo nuevo.
- Verificación de repo limpio: `git ls-files` sin datos reales, tabla de códigos ni `.env`.

### B · Verificación

- **Luis** repite importación, fichas e indicadores de 10 reportes usando solo el README.
- `git bundle verify` sin errores.
- Clon limpio que instala y pasa las pruebas.
- Bundle menor de 5 MB.
- Hash del informe == `git rev-parse HEAD`.

### C · Documentación

`docs/entregas/2026-12-15.md` con hash, versiones de modelos, tareas con hashes y comandos, pruebas, tokens, costo, tiempo, desviaciones, problemas abiertos, archivos generados con IA y verificación de citas.

**Aceptación:** Luis repite el flujo de 10 reportes; bundle y clon limpio verificados.

---

## Coordinación

| Cuándo | Qué |
|---|---|
| Lun 7 | Confirmar exportación real, claves, técnico y contacto RP-TECH. Revisar T03: el 4/10 en «otro» es sintético, falta medición real. |
| Mar 8 | Verificar que Esteban cerró T02. Revisar proyección del piloto de Renzo. |
| Mié 9 | **Entrega 1:** cerrar aceptación de T01–T04 con datos reales o reportar el bloqueo. |
| Jue 10 | Revisar costo del piloto y de la wiki. |
| Vie 11 | **Entrega 2:** T05 con decisión de modelo; revisar PR. |
| Lun 14 | T12 B con Luis; cierre de T11 con RP-TECH. |
| Mar 15 | Bundle, clon limpio, informe y entrega a las 18:00. |

## Revisión

| Trabajo | Revisa |
|---|---|
| T02 | Renzo |
| T05 | Esteban |
| T07 | Renzo |
| T08 | Renzo |
| T09 | Marco |
| T10 | Esteban |
| T11 | Luis |
| T12 | Luis |

## Riesgos

- **Exportación real ausente:** T01/T03/T04 no cierran y T05 no tiene insumos. Es el riesgo número uno.
- **Claves API ausentes:** no hay piloto real.
- **T03 con 4/10 en «otro» (sintético):** no se declara hecha ni fallida sin la medición real y la revisión del técnico.
- **T05 tarde:** arrastra T07, T08 y T10.
- **T12 a última hora:** el esqueleto se hace hoy, no el martes 15.
