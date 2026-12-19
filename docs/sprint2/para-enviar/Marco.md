# MATRIX · Sprint 2 — Parte de Marco

**Tareas:** T11 · Contrato RP-TECH + T12 · Entrega + coordinación
**Ramas:** `feature/s2-t11-contrato-rptech`, `feature/s2-t12-docs-entrega`
**Entrega:** martes 15, 18:00

## T11 · Contrato MATRIX v1

- Tabla de motivos y causas (con `no se determinó`).
- Relación motivo → causas probables → repuestos sugeridos.
- Tabla de fichas.
- Tarifario base: horas × USD 40 + IGV.
- Ingesta de cada reporte cerrado en RP-TECH.
- Acuerdo con RP-TECH, catálogos cargados en su proyecto de pruebas y aprobación de Coordinación.

## T12 · Entrega

- README reproducible desde cero con datos reales.
- `.env.example` y `scripts/entrega.sh`.
- `git ls-files` sin datos reales, tabla de códigos ni `.env`.
- Bundle < 5 MB, `git bundle verify` OK y clon limpio.
- Hash del informe == `git rev-parse HEAD`.
- Luis hace la prueba independiente con 10 reportes.

## Coordinación

- Lun 7: confirmar exportación real, claves, técnico y contacto RP-TECH.
- Revisar T03: el 4/10 en «otro» es sintético; falta medición real.
- Mar 8: verificar que Esteban cerró T02.
- Mié 9: entrega 1; cerrar aceptación de T01–T04 con datos reales o reportar el bloqueo.
- Jue 10: revisar costos.
- Vie 11: entrega 2, T05 con decisión de modelo.
- Lun 14: T12 B con Luis; cierre T11.
- Mar 15: bundle, informe y entrega.

## Riesgos

- Sin exportación real no cierran T01/T03/T04.
- Sin claves no hay piloto.
- T05 tarde arrastra T07, T08 y T10.
- El README tiene que funcionar en un clon limpio.
