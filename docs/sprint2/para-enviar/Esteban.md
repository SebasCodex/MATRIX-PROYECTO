# MATRIX · Sprint 2 — Parte de Esteban

**Tareas:** T02 · Anonimización libre → T07 · Ingesta → T08 · Guías
**Ramas:** `feature/s2-t02-anonimizacion-libre`, `feature/s2-t07-ingesta-wiki`, `feature/s2-t08-guia-lineas`
**Fechas:** T02 martes 8 al mediodía · T07 viernes 11 · T08 martes 15

## Arrancás con T02

La anonimización ya reemplaza nombres en todo el texto desde el Sprint 1, pero no está verificado que cubra bien el texto libre. Es el primer bloqueante: sin cerrar T02, Renzo no puede afirmar que los reportes reales están libres de nombres.

Partí de `sanear_sin_modelos()`, que ya se aplica a todos los campos. Auditá lo que no cubre: nombres que están en el texto pero no en los campos, variantes, apodos e iniciales. Después generá la lista de reemplazos y la muestra de 30.

### T02 · Anonimización del texto libre

- Reemplazar nombres de personas y clientes en el texto libre.
- Técnicos → `TEC`; clientes → `CLI`.
- Verificador en cero nombres de la tabla de códigos.
- Muestra manual de 30 reportes.
- Entrega a Renzo el martes 8 al mediodía.

### T07 · Ingesta real

- Construir la wiki desde las fichas, por lotes y con el modelo elegido.
- Ingesta reanudable.
- Una página por motivo, nombres de catálogo y nivel de conocimiento.
- Cero enlaces rotos y cero citas inexistentes.
- 20 afirmaciones al azar verificadas.
- Medir tokens y costo por lote antes de la corrida completa.

### T08 · Guía de línea

- DTF, sublimación, UV, ecosolvente y láser.
- Síntoma, causas por frecuencia, pasos que funcionaron y no, repuestos.
- Nivel `frecuente` hasta validación de Héctor.
- ≥ 5 síntomas por línea, cada uno con cita y conteo.

## Tu semana

- Lun 7: T02 A.
- Mar 8: T02 cerrado al mediodía.
- Mié 9: T07 A con 10 fichas.
- Jue 10: T07 incremental.
- Vie 11: T07 completo.
- Lun 14: T07 B/C y T08.
- Mar 15: T08 B/C y merges.

## Riesgos

- Si T02 se atrasa, se atrasa todo el sprint.
- Si T05 llega tarde, probá T07 con las 10 fichas y corré en incremental.
- La wiki es la parte más cara: medí tokens temprano.
