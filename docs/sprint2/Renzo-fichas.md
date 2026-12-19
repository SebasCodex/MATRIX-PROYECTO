# MATRIX · Sprint 2 — Renzo · Fichas y piloto

**Tarea:** T05 · Ficha por reporte + piloto real de modelo
**Rama:** `feature/s2-t05-fichas-piloto` (ya existe, 3 commits)
**Fecha límite:** viernes 11 de diciembre, 18:00
**Revisa:** Esteban

---

## Estado real

Tu rama ya está pusheada, nace en `6ebfaa6` y entra a `01` sin conflictos:

```bash
git switch 01
git merge --ff-only origin/feature/s2-t05-fichas-piloto
```

Lo que hay es **solo sintético**: 15 fichas de prueba, `modo_real_habilitado: false`, sin claves, sin identificadores ni tarifas oficiales. El piloto 100 × 2 y la revisión 30 × 2 **no están hechos**.

## Lo que falta

1. **Mergear la rama** para que el equipo vea el trabajo.
2. **Esperar T02** (Esteban, martes 8 al mediodía). Sin texto libre anonimizado no se puede procesar el reporte real.
3. **Completar `config/modelos.json`** con ID, versión y tarifas verificadas; habilitar modo real solo con autorización.
4. **Piloto real:** 100 reportes con Claude y DeepSeek, mismo esquema y prompt.
5. **Revisión:** 30 fichas por modelo contra el reporte original: correcto / incorrecto / inventado.
6. **Decisión de modelo** con calidad, costo y tiempo.
7. **Procesar el resto** y cerrar el informe.

## A · Implementación (lo que ya está y lo que falta)

Ya existe: `scripts/fichas.py`, `esquema/ficha.md`, `config/modelos.json`, `docs/fichas.md`, `pruebas/test_fichas.py`.

Falta:

- Corregir el pipeline para leer fuentes reales anonimizadas.
- Completar configuración real de modelos.
- Lotes reanudables con registro de tokens/costo/tiempo.
- Freno con `scripts/control_gasto.py`.

## B · Verificación

1. Estimar con 5 reportes reales: tokens, costo y tiempo. Proyectar 100. Si supera el límite, parar y avisar a Marco.
2. Piloto 100 × 2.
3. Revisión 30 × 2 con el técnico.
4. Tabla de costo, tokens, tiempo, aciertos e inventados.
5. Decisión documentada.
6. Corrida del resto.

## C · Documentación

- Actualizar `docs/entregas/2026-12-11-T05.md` con resultados reales, no sintéticos.
- Declarar archivos generados con IA.

## Handoff

| Qué | A quién | Cuándo |
|---|---|---|
| Esquema de ficha + fichas reales | Esteban (T07) | miércoles 9 o jueves 10 |
| Fichas para indicadores | Luis (T09) | jueves 10 |
| Modelo elegido y configuración | Esteban (T07) | jueves 10 |
| Costo, tokens y tiempo | Marco | viernes 11 |

## Aceptación

- Fichas de todos los reportes recibidos.
- Tabla de revisión del técnico.
- Costo, tokens y tiempo por lote.
- Nada presentado como real si salió de fixtures.

## Riesgos

- **T02 tarde:** no arranques llamadas reales hasta que el verificador de anonimización esté en cero.
- **Sin claves o sin exportación:** no hay piloto. Avisá el lunes, no el viernes.
- **Tarifas sin verificar:** un costo inventado invalida la decisión de modelo.
- **T05 sin merge:** el resto del equipo no puede empezar T07.
