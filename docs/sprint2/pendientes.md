# Sprint 2 — Qué falta

**Actualizado:** jueves 10 de diciembre de 2026
**Rama de trabajo:** `correcciones` (pusheada en `origin/correcciones`)
**Rama de integración:** `01` (intacta en `6ebfaa6`)
**Pruebas:** 122 aprobadas
**Datos reales:** 706 reportes procesados; 0 campos perdidos; 0 nombres en fuentes

---

## 1. Estado por tarea

| Tarea | Estado | Qué falta |
|---|---|---|
| T01 Importación | Hecha | Nada de código; informe real ya está en `docs/calidad-datos.md`. |
| T02 Anonimización | Hecha | Revisión manual de la muestra de 30 reportes por el técnico. |
| T03 Motivos | Cobertura lograda (3,34 % en `otro`) | Revisión de la muestra de 50 asignaciones y aprobación de la taxonomía. |
| T04 Catálogos base | Parcial | Revisión de causas y repuestos; fuente con cabezales y ancho por equipo. |
| T05 Fichas | Pipeline determinista + capa de modelos mock/real | Piloto real 100 × 2, revisión 30 × 2 y decisión de modelo. |
| T06 Esquema wiki | Revalidado con 10 fichas reales | Aprobación de umbrales por el técnico. |
| T07 Ingesta real | Hecha en modo simulado | 706 reportes, 61 páginas, 0 enlaces/citas rotas; falta wiki generada con modelo real. |
| T08 Guía por línea | Hecha | Validación de Héctor. |
| T09 Indicadores | Hecho | Revisión de Coordinación y validación del tarifario. |
| T10 Consulta | Mecanismo listo | 30 preguntas del técnico y calificación ciega. |
| T11 Contrato | Documento borrador | Acuerdo con RP-TECH, carga en su proyecto de pruebas y aprobación de Coordinación. |
| T12 Entrega | Documentación y reporte borrador | Merge a `01`/`main`, bundle, clon limpio y prueba independiente del README. |

---

## 2. Bloqueos que no dependen del código

### T05 · piloto real

- Clave `GEMINI_API_KEY` en `.env` (no versionado), únicamente cuando se autorice el modo real.
- `modelo_id`, versión y tarifas oficiales en `config/modelos.json`.
- `modo_real_habilitado: true` y estado `verificado`.
- Técnico para revisar 30 fichas por modelo.
- Presupuesto: USD 80 Claude / USD 15 DeepSeek; primero estimar con 5 reportes.

### T10 · prueba de consulta

- 30 preguntas escritas por un técnico **antes** de ver la wiki.
- Respuesta esperada y cita de respaldo por pregunta.
- Calificación ciega: `Acierto` / `Sirve` / `No sirve`.
- Tabla de citas correctas, incorrectas y datos inventados.
- No se inventaron preguntas ni resultados.

### T11 · contrato RP-TECH

- Acuerdo formal sobre catálogos, tablas de fichas, tarifario y evento de ingesta.
- Carga de catálogos en el proyecto de pruebas de RP-TECH.
- Aprobación de Coordinación.
- El documento está en `docs/contrato-matrix.md`; las relaciones en `config/contrato/relaciones.json`.

### Revisiones humanas

| Tarea | Quién | Qué revisa |
|---|---|---|
| T02 | Técnico | Muestra de 30 reportes anonimizados. |
| T03 | Técnico | Muestra de 50 asignaciones de motivo. |
| T04 | Técnico / Coordinación | Causas, repuestos y especificaciones de equipos. |
| T06 | Técnico | Umbrales 1/3/5 y niveles de conocimiento. |
| T08 | Héctor | Guías por línea y paso a nivel `estándar`. |
| T09 | Coordinación | Tarifario y cifras de facturación. |

---

## 3. Integración y cierre

### 3.1 Merge

Cuando terminen las revisiones y el piloto:

```bash
git switch correcciones
git fetch origin
git merge origin/01
python -m unittest discover -s pruebas

git switch 01
git pull --ff-only
git merge --ff-only correcciones
git push origin 01

git switch main
git merge --ff-only 01
git push origin main
```

### 3.2 Entrega final

- [ ] Completar `docs/entregas/2026-12-15.md` con el hash real.
- [ ] `git tag sprint2-final`.
- [ ] `git bundle create matrix_2026-12-15.bundle main`.
- [ ] `git bundle verify matrix_2026-12-15.bundle`.
- [ ] Clon limpio desde el bundle.
- [ ] Instalar dependencias y correr las 122 pruebas en el clon.
- [ ] `git ls-files` sin `raw/`, `limpio/`, `fuentes/`, `datos_privados/`, tabla de códigos ni `.env`.
- [ ] Bundle menor de 5 MB.
- [ ] Hash del informe == `git rev-parse HEAD`.
- [ ] Persona que no participó repite importación, fichas e indicadores de 10 reportes solo con el README.

---

## 4. Qué se puede mostrar hoy

- 706 reportes limpios y anonimizados.
- 706 fichas deterministas.
- 100 fichas mock con `fichas_modelo.py` (sin costo).
- 61 páginas de wiki simulada, 0 enlaces rotos.
- Guía por línea con 610 casos.
- Indicadores calculados.
- Contrato borrador.

**No presentar como hecho:**
- El piloto real de modelos.
- La decisión de modelo y los costos reales.
- T10 y la aprobación de RP-TECH.
- La wiki generada por modelo real.

---

## 5. Orden recomendado

1. Conseguir claves, IDs y tarifas.
2. Correr estimación de 5 reportes reales.
3. Si el costo proyectado está dentro del límite, piloto 100 × 2.
4. Revisión de 30 fichas por modelo y decisión.
5. T10 con el técnico.
6. T11 con RP-TECH.
7. Revisiones humanas restantes.
8. Merge a `01` y `main`.
9. Bundle, clon limpio e informe final.
