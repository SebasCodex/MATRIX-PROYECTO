# MATRIX · Sprint 2 — Esteban · Datos y wiki

**Tareas:** T02 · Anonimización libre → T07 · Ingesta real → T08 · Guía por línea
**Ramas:** `feature/s2-t02-anonimizacion-libre` · `feature/s2-t07-ingesta-wiki` · `feature/s2-t08-guia-lineas`
**Fechas:** T02 martes 8 al mediodía · T07 viernes 11 · T08 martes 15
**Revisa:** Renzo

---

## Por qué arrancás con T02

La anonimización ya reemplaza nombres en todo el texto desde el Sprint 1, pero no hay evidencia de que cubra bien el texto libre: falta lista de reemplazos, prueba dedicada y muestra de 30. **Sin cerrar T02, Renzo no puede afirmar que los reportes reales están libres de nombres.** Es el primer eslabón del camino crítico.

Después seguís con T07 y T08, que dependen de las fichas de Renzo.

---

## T02 · Anonimización del texto libre

**Archivos:** `scripts/anonimizar.py`, `scripts/privacidad.py`, `scripts/verificar_anonimizacion.py`, `pruebas/test_anonimizar.py`

### A · Implementación

- Partí de `sanear_sin_modelos()`: ya se aplica a todos los campos, texto libre incluido.
- Auditá qué casos no cubre: nombres que están en el texto pero no en los campos, variantes, apodos, iniciales.
- Reemplazar nombres de personas y clientes dentro de procedimiento, conclusión y recomendaciones.
- Técnicos → código `TEC`; clientes → código `CLI`.
- Generar la lista de reemplazos de texto libre (local, no Git).
- No tocar el reporte original ni el contenido técnico.

### B · Verificación

- `verificar_anonimizacion.py` con **cero** nombres de la tabla de códigos en `fuentes/` y `wiki-*`.
- Muestra manual de 30 reportes.
- Tests de nombres compuestos, iniciales, punto final, acentos y nombres dentro de frases.

### C · Documentación

- `docs/privacidad-texto-libre.md`.

### Handoff

- A Renzo: texto libre anonimizado + verificador en cero, martes 8 al mediodía.
- A Luis: confirmación de que las fichas no llevan nombres.

**Aceptación:** verificador en cero y muestra de 30 revisada a mano.

---

## T07 · Ingesta real

**Archivos:** `scripts/ingesta.py`, `scripts/verificar_wiki.py`, `pruebas/test_ingesta.py`
**Depende de:** T05 (fichas reales + modelo elegido) + T06 (hecho)
**Estrategia:** incremental, con las 10 fichas sintéticas mientras llegan las reales.

### A · Implementación

- Construir la wiki desde las fichas, por lotes, con el modelo elegido.
- Ingesta reanudable: estado por lote.
- Una página por motivo, nombres de catálogo y nivel de conocimiento.
- Revisión periódica con `verificar_wiki.py`.
- Registrar tokens, costo y tiempo por lote.

### B · Verificación

- Wiki con todos los reportes.
- Cero enlaces rotos y cero citas a reportes inexistentes.
- 20 afirmaciones al azar contra su fuente.
- Sin nombres reales.
- `AGENTS.md` == `CLAUDE.md`.

### C · Documentación

- `docs/ingesta-real.md` + `docs/entregas/2026-12-15-T07.md`.

**Aceptación:** wiki completa, sin enlaces ni citas rotas, 20 afirmaciones verificadas.

---

## T08 · Guía de diagnóstico por línea

**Archivos:** `scripts/guia_lineas.py` (nuevo), plantillas, `docs/guia-lineas.md`
**Depende de:** T07

- DTF, sublimación, UV, ecosolvente y láser.
- Cada guía: síntoma, causas por frecuencia, pasos que funcionaron, pasos que no, repuestos.
- Nivel `frecuente` hasta validación de Héctor.
- ≥ 5 síntomas por línea, cada afirmación con cita y conteo.
- Los conteos salen del script, no de la IA.

**Aceptación:** una guía por línea con ≥ 5 síntomas, citas y conteos.

---

## Tu semana

| Día | Qué hacés |
|---|---|
| Lun 7 | T02 A. |
| Mar 8 | **T02 cerrado al mediodía.** Avisar a Renzo. |
| Mié 9 | T07 A con 10 fichas; medir tokens por lote. |
| Jue 10 | T07 incremental con fichas reales. |
| Vie 11 | **T07 completo**; entregar wiki a Luis. |
| Lun 14 | T07 B/C; T08 contenido. |
| Mar 15 | T08 B/C y merges. |

## Riesgos

- **T02 es el gate:** si se atrasa, T05 real y todo el sprint se atrasan.
- **T05 tarde:** probá T07 con las 10 fichas y corré en incremental.
- **Costo de la wiki:** medí tokens antes de la corrida completa.
- **Citas rotas:** no mergees con enlaces o citas inexistentes.
