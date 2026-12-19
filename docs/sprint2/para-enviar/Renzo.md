# MATRIX · Sprint 2 — Parte de Renzo

**Tarea:** T05 · Fichas + piloto real
**Rama:** `feature/s2-t05-fichas-piloto` (ya existe)
**Entrega:** viernes 11, 18:00

## Estado real

Tu rama tiene 3 commits y entra a `01` sin conflictos:

```bash
git switch 01
git merge --ff-only origin/feature/s2-t05-fichas-piloto
```

Pero es **solo sintético**: 15 fichas de prueba, modo real deshabilitado, sin claves ni tarifas oficiales. El piloto 100 × 2 y la revisión 30 × 2 no están hechos.

## Lo que falta

1. Mergear la rama.
2. Esperar T02 (Esteban, martes 8 al mediodía): sin texto libre anonimizado no hay reportes reales.
3. Completar `config/modelos.json` con ID, versión y tarifas verificadas.
4. Estimar con 5 reportes y proyectar los 100.
5. Piloto 100 × 2 (Claude y DeepSeek, mismo esquema y prompt).
6. Revisión de 30 fichas por modelo: correcto / incorrecto / inventado.
7. Decisión de modelo con calidad, costo y tiempo.
8. Procesar el resto y cerrar el informe real.

## Handoff

- A Esteban (T07): esquema de ficha + fichas reales + modelo elegido, miércoles 9 o jueves 10.
- A Luis (T09): fichas para indicadores, jueves 10.
- A Marco: costo, tokens y tiempo, viernes 11.

## Aceptación

Fichas de todos los reportes, tabla de revisión del técnico, costo/tokens/tiempo reales.

## Riesgos

- Sin T02 no hay llamadas reales.
- Sin claves ni exportación no hay piloto: avisá el lunes, no el viernes.
- Si T05 no se mergea, Esteban no puede empezar T07.
- No presentes resultados sintéticos como reales.
