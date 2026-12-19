# MATRIX · Sprint 2 — Luis · Medición

**Tareas:** T09 · Indicadores + T10 · Prueba de consulta
**Ramas:** `feature/s2-t09-indicadores` · `feature/s2-t10-consulta`
**Fecha límite:** martes 15 de diciembre
**Revisan:** Marco (T09) · Esteban (T10)

---

## T09 · Indicadores calculados con scripts

**Archivos:** `scripts/indicadores.py` (nuevo), `pruebas/test_indicadores.py`, `config/tarifas.json`, `docs/indicadores.md`
**Depende de:** esquema de ficha de T05 (ya existe) y fichas reales para el cálculo final.

### A · Implementación

Sobre las fichas, sin IA:

- Tiempo en sitio por tipo de servicio y línea: **mediana** (estándar) y **percentil 75** (alerta).
- Tarifario base: horas estándar × USD 40 + IGV, por hora o fracción (2 h 01 min = 3 h).
- Horas trabajadas y facturación estimada por mes, con la advertencia de la muestra.
- Servicios por día de la semana y por hora.
- Fallas, causas y repuestos más frecuentes por línea.
- Posventa y oportunidades: **solo local**, salida a `resultados_privados/`.
- Índice de tiempo por técnico ajustado por tipo de servicio (uso interno).

### B · Verificación

- Reproducibilidad: mismo input → mismo output.
- Test de redondeo 2 h 01 min → 3 h y de percentiles.
- Informe de una página con resultados y nivel de confianza.

### C · Documentación

- `docs/indicadores.md` con el comando exacto para recalcular cada cifra.

**Aceptación:** cada cifra sale de un script del repositorio y se puede volver a calcular.

**Nota:** T09 estaba dado por hecho, pero no existe `scripts/indicadores.py` en ninguna rama. Se construye desde cero.

---

## T10 · Prueba de consulta

**Archivos:** `scripts/banco_preguntas.py`, `scripts/preparar_consulta_ciega*.py`, `scripts/resumir_consulta_ciega*.py`, `pruebas/banco_preguntas.csv`, `pruebas/test_banco_preguntas.py`
**Depende de:** T07 para calificar. Las preguntas se escriben antes.

### A · Implementación

- Las 30 preguntas pendientes del Sprint 1 las escribe un técnico **antes de ver la wiki**.
- Cada pregunta con respuesta esperada y cita de respaldo.
- Calificación: `Acierto` / `Sirve` / `No sirve`.
- Registrar citas correctas, incorrectas y datos inventados.

### B · Verificación

- Tabla por pregunta con calificación y citas.
- Evaluación a ciegas.
- El técnico no ve la wiki hasta cerrar las preguntas.

### C · Documentación

- `docs/consulta.md` + `docs/entregas/2026-12-15-T10.md`.

**Aceptación:** tabla por pregunta con calificación, citas e inventados contados.

---

## Tu semana

| Día | Qué hacés |
|---|---|
| Lun 7 | T09 A con las fichas sintéticas; contactar al técnico. |
| Mar 8 | T09 B; 30 preguntas cerradas. |
| Mié 9 | T09 con datos reales; hoja ciega. |
| Jue 10 | T09 informe; esperar T07. |
| Vie 11 | T10 listo para calificar. |
| Lun 14 | Calificación ciega de las 30. |
| Mar 15 | T09/T10 finales y merges. |

## Reglas

- 3 commits por tarea: `MATRIX-S2-T09 A/B/C` y `MATRIX-S2-T10 A/B/C`.
- Pull con `--rebase`; tests verdes antes de pushear.
- Sin nombres reales en el repo; posventa solo en `resultados_privados/`.
- Sin `Co-Authored-By` ni atribución de IA.

## Riesgos

- **T09 sin fichas reales:** arrancá con el esquema y las fichas sintéticas; recalculá cuando Renzo cierre T05.
- **El técnico no cierra las preguntas el lunes:** T10 se cae. Escalá a Marco el mismo día.
- **T07 tarde:** T10 se comprime; dejá la hoja y el resumen listos.
- **Números inventados:** si no sale del script, no va.
