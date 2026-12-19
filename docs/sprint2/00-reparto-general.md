# MATRIX — Sprint 2: estado real y reparto actualizado

**Actualizado:** lunes 7 de diciembre de 2026
**Equipo:** Renzo · Esteban · Luis · Marco
**Rama compartida:** `01` (al día con `origin/01`, commit `6ebfaa6`)

---

## 1. Estado verificado del repositorio

No es lo que decía el reparto anterior. Esto es lo que hay:

| Tarea | Código | Aceptación real |
|---|---|---|
| T01 Importación | Hecho (`926a2b8`, `497c392`, `aa97848`) | **Solo sintético.** Falta correr con la exportación real. |
| T02 Anonimización libre | **Parcial, sin verificación** | El reemplazo genérico ya se aplica a todos los campos, texto libre incluido, desde el Sprint 1. Falta lista de reemplazos, prueba dedicada y muestra de 30. |
| T03 Motivos | Hecho (`ced3861`, `638cd45`, `3273642`) | **Sintético: 4/10 en «otro».** No hay medición real: el ≤ 5 % no está demostrado ni refutado. Falta exportación real y revisión del técnico. |
| T04 Catálogos base | Hecho (`e797382`, `89eaba0`, `63a69e4`) | Sintético. Falta validar variantes reales. |
| T05 Fichas + piloto | Implementado en `origin/feature/s2-t05-fichas-piloto` (`25cf5ca`, `445f317`, `19a2ddc`) | **Sin mergear a `01`. Modo real deshabilitado.** Piloto 100 × 2 y revisión 30 × 2 pendientes. |
| T06 Esquema wiki v2 | Hecho (`ae33474`, `0bb0600`, `90e9769`) | Con 10 fichas **sintéticas**, no las de T05 real. |
| T07 Ingesta real | **No empezado** | `ingesta.py` ingiere fuentes, no fichas. |
| T08 Guía por línea | **No empezado** | No hay `scripts/guia_lineas.py`. |
| T09 Indicadores | **No existe** | No hay `scripts/indicadores.py` en ninguna rama. |
| T10 Consulta | **No empezado** | `pruebas/banco_preguntas.csv` sigue vacío. |
| T11 Contrato RP-TECH | **No empezado** | No hay `docs/contrato-matrix.md`. |
| T12 Entrega | Parcial (base Sprint 1) | Falta el flujo nuevo y el informe del 15. |

**Suite:** 85 pruebas verdes en `01`.

**T05 es un fast-forward limpio:** su rama nace exactamente en `6ebfaa6`, así que entra sin conflictos:

```bash
git switch 01
git merge --ff-only origin/feature/s2-t05-fichas-piloto
```

## 2. Lo que queda: 8 tareas

T02 está a medias y T09 no existe. T05 está implementado, pero sin piloto real.

| Persona | Tareas | Entrega |
|---|---|---|
| **Renzo** | T05 · Merge + piloto real + decisión de modelo | vie 11 |
| **Esteban** | T02 · Anonimización libre → T07 · Ingesta → T08 · Guías | T02 mar 8 · T07 vie 11 · T08 mar 15 |
| **Luis** | T09 · Indicadores + T10 · Consulta | mar 15 |
| **Marco** | T11 · Contrato RP-TECH + T12 · Entrega + coordinación | mar 15, 18:00 |

### Por qué

- **Renzo** ya tiene T05 implementado; le falta el merge y el piloto real.
- **Esteban** arranca con T02 porque es el gate que desbloquea a Renzo; después sigue con T07 y T08, que son su cadena natural.
- **Luis** toma las dos tareas de medición: T09 indicadores y T10 consulta.
- **Marco** cierra contrato y entrega, y coordina el sprint.

## 3. Camino crítico

```mermaid
flowchart LR
  T02[Esteban · T02] --> T05[Renzo · T05 real]
  T05 --> T07[Esteban · T07]
  T07 --> T08[Esteban · T08]
  T07 --> T10[Luis · T10]
  T05 --> T09[Luis · T09]
  T09 --> T12[Marco · T12]
  T08 --> T12
  T10 --> T12
  T11[Marco · T11] --> T12
```

**T02 es el primer bloqueante.** Sin anonimización de texto libre no se puede procesar el reporte real ni llamar a modelos.

## 4. Handoffs

| Sale de | Entra a | Qué |
|---|---|---|
| Esteban · T02 | Renzo · T05 | Texto libre anonimizado + verificador en cero |
| Renzo · T05 | Esteban · T07 | Esquema de ficha + fichas reales + modelo elegido |
| Renzo · T05 | Luis · T09 | Fichas para calcular indicadores |
| Esteban · T07 | Luis · T10 | Wiki completa para la consulta |
| Esteban · T07 | Marco · T12 | Comando de ingesta |
| Luis · T09 | Marco · T11 | Tarifario base |
| Marco · T11 | Renzo · T05 | Catálogos definitivos para las fichas |
| Marco · T12 | Luis · T12 B | README para la prueba independiente |

## 5. Semana

| Día | Renzo · T05 | Esteban · T02/T07/T08 | Luis · T09/T10 | Marco · T11/T12 |
|---|---|---|---|---|
| Lun 7 | Merge T05; preparar modo real | T02 A | T09 A con fichas sintéticas; preguntas T10 | T11 borrador; T12 esqueleto |
| Mar 8 | Estimación con 5 reportes | **T02 cerrado al mediodía** | T09 B; preguntas T10 cerradas | T11 tablas; T12 README |
| Mié 9 | Piloto real 100 × 2 | T07 A con 10 fichas | T09 con datos reales | Entrega 1: cerrar aceptación T01–T04 |
| Jue 10 | Revisión 30 × 2; decisión | T07 incremental | T09 informe | T11 con RP-TECH |
| Vie 11 | **Cierre T05** | **T07 completo** | T10 listo para calificar | **Entrega 2** |
| Sáb 12 / Dom 13 | Buffer | Buffer | Buffer | Buffer |
| Lun 14 | Apoyo | T07 B/C; T08 | Calificación ciega | T12 B con Luis |
| Mar 15 | Verificación | T08 B/C y merge | T09/T10 merge | **Entrega 3, 18:00** |

## 6. Riesgos y bloqueos humanos

- **Exportación real:** sin ella, T01/T03/T04 no cierran aceptación y T05 no tiene insumos. Es lo primero a confirmar.
- **Claves API:** T05 real no arranca sin claves y tarifas verificadas (`modo_real_habilitado` está en `false`).
- **Técnico:** T03, T05 y T10 dependen de su revisión.
- **T03 con 4/10 en «otro»:** es un fixture de 10 reportes, no una medición real. No se declara hecha ni fallida sin los 706 y la revisión del técnico.
- **RP-TECH:** T11 necesita contacto y proyecto de pruebas.
- **T09 contra esquema final:** recalcular cuando T05 cierre.
- **`openspec/`:** lo creó una exploración automática; no es parte del plan. Decidir si se borra o se ignora.

## 7. Reglas

- 3 commits por tarea: `MATRIX-S2-TXX A/B/C`. En la rama compartida, commits chicos y con prefijo.
- Pull con `--rebase`, nunca `--force`, tests verdes antes de pushear.
- Datos reales solo en `raw/`, `limpio/`, `fuentes/`, `datos_privados/`.
- Cada dato con cita o `no registrado`; los números salen de scripts.
- Presupuesto: USD 80 Claude / USD 15 DeepSeek.
- Sin `Co-Authored-By` ni atribución de IA.

## 8. Revisión

| Trabajo | Revisa |
|---|---|
| T02 | Renzo |
| T05 | Esteban |
| T07 | Renzo |
| T08 | Renzo |
| T09 | Marco |
| T10 | Esteban |
| T11 | Luis |
| T12 | Luis (prueba independiente) |

## 9. Briefs

- [Renzo · Fichas](Renzo-fichas.md)
- [Esteban · Datos y wiki](Esteban-wiki.md)
- [Luis · Medición](Luis-medicion.md)
- [Marco · Contrato y entrega](Marco-contrato-entrega.md)
