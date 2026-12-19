# MATRIX · Sprint 2 — Parte de Luis

**Tareas:** T09 · Indicadores + T10 · Consulta
**Ramas:** `feature/s2-t09-indicadores`, `feature/s2-t10-consulta`
**Entrega:** martes 15

## T09 · Indicadores con scripts

No existe `scripts/indicadores.py` en ninguna rama: se construye desde cero.

- Tiempo en sitio por tipo y línea: mediana (estándar) y percentil 75 (alerta).
- Tarifario: horas × USD 40 + IGV, por hora o fracción (2 h 01 min = 3 h).
- Horas y facturación mensual, con advertencia de muestra.
- Servicios por día y por hora.
- Fallas, causas y repuestos más frecuentes por línea.
- Posventa y oportunidades: solo local, en `resultados_privados/`.
- Índice de tiempo por técnico ajustado.
- Cada cifra debe salir de un script reejecutable.
- Arrancá con el esquema de ficha y las fichas sintéticas; recalculá con las reales.

## T10 · Prueba de consulta

- Las 30 preguntas las escribe un técnico **antes de ver la wiki**.
- Cada pregunta con respuesta esperada y cita.
- Calificación ciega: `Acierto` / `Sirve` / `No sirve`.
- Registrar citas correctas, incorrectas y datos inventados.
- La calificación se hace cuando Esteban cierre T07.

## También

El lunes 14 o martes 15 tenés que hacer la prueba independiente de la entrega de Marco: repetir importación, fichas e indicadores de 10 reportes solo con el README.

## Tu semana

- Lun 7: T09 A con fichas sintéticas; contactar al técnico.
- Mar 8: T09 B; 30 preguntas cerradas.
- Mié 9: T09 con datos reales.
- Jue 10: informe T09.
- Vie 11: T10 listo.
- Lun 14: calificación ciega.
- Mar 15: cierres y merges.

## Riesgos

- Si el técnico no cierra las preguntas el lunes, T10 se cae. Escalá a Marco.
- T09 sin fichas reales: usá el esquema y recalculá después.
- Si no sale del script, no va.
