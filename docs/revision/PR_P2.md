# Preparación de PR — carril P2

## Estado de apertura

No hay PR abiertas para las ramas T03, T04 ni T06. No se realizó ningún merge. El
cliente `gh` no está disponible en este entorno; los enlaces siguientes abren la
comparación para crear cada PR manualmente. No abrir las PR dependientes hasta que
se integre su predecesora.

Las ramas están apiladas: T04 incluye la historia de T03 y T06 incluye la de T04.
Si las PR predecesoras se integran conservando los commits de la rama, la comparación
posterior contra `main` mostrará solo la tarea restante. Si la integración usa squash
u otro método que no conserve esa ascendencia, revisar y aislar los cambios antes de
abrir la PR siguiente; no forzar actualizaciones de ramas sin autorización.

## T03 — catálogo de motivos

- **Título:** `MATRIX-S2-T03: agregar catálogo y clasificador de motivos`
- **Base:** `main`
- **Rama:** `feature/s2-t03-catalogo-motivos`
- **Enlace manual:** <https://github.com/SebasCodex/MATRIX/compare/main...feature/s2-t03-catalogo-motivos?expand=1>
- **Archivos:** `config/catalogos/motivos.json`, `scripts/catalogos.py`,
  `pruebas/test_catalogos_motivos.py`, fixture sintético de diez reportes,
  `docs/catalogo-motivos.md` y entrega T03.
- **Pruebas registradas:** cinco pruebas específicas aprobadas; en fixture sintético,
  4 de 10 reportes quedaron en «otro» (40 %).
- **Dependencias:** base Sprint 1 en `main`.
- **Riesgos/pendientes:** el 40 % es sintético; no hay fixture P1 real ni medición real.
  Los 30 motivos, reglas y asignaciones requieren revisión técnica. No se ha demostrado
  el criterio real `otro <= 5 %`.

**Descripción sugerida**

> Añade una propuesta versionada de 30 motivos más «otro», normalización y clasificación
> determinista con variantes, reglas declarativas y similitud. Incluye pruebas y fixture
> explícitamente sintéticos, documentación y exportación neutra.
>
> Verificación disponible: cinco pruebas específicas aprobadas sobre datos sintéticos.
> En ese fixture 4/10 (40 %) quedaron en «otro»; no representa cobertura real.
>
> Pendiente antes de declarar aceptación: validar el fixture P1 autorizado, revisar los
> motivos y las asignaciones con el técnico y medir el porcentaje real sin ajustar
> artificialmente las reglas.

## T04 — catálogos base

- **Título:** `MATRIX-S2-T04: agregar catálogos base de causas, equipos, técnicos y repuestos`
- **Base:** `main`, solo después de integrar T03.
- **Rama:** `feature/s2-t04-catalogos-base`
- **Enlace manual:** <https://github.com/SebasCodex/MATRIX/compare/main...feature/s2-t04-catalogos-base?expand=1>
- **Archivos:** `config/catalogos/causas.json`, `equipos.json`, `tecnicos.json`,
  `repuestos.json`, extensión de `scripts/catalogos.py`, `pruebas/test_catalogos_base.py`,
  fixtures sintéticos y `docs/catalogos.md`.
- **Pruebas registradas:** cuatro pruebas específicas aprobadas. Cobertura de fixtures
  sintéticos: causas 88.89 %, equipos 75 %, técnicos 75 %, repuestos 83.33 %.
- **Dependencia:** T03, porque T04 amplía `scripts/catalogos.py`; integrar T03 primero.
- **Riesgos/pendientes:** causas derivadas del brief; equipos, códigos de técnicos y
  repuestos son sintéticos. Falta revisión técnica y validación con variantes reales
  anonimizadas.

**Descripción sugerida**

> Incorpora catálogos versionados de causas, equipos, técnicos (solo códigos TEC-xx) y
> repuestos, con variantes, validación, cobertura y pruebas. Los resultados y valores
> actuales proceden exclusivamente de fixtures sintéticos.
>
> Verificación disponible: cuatro pruebas específicas aprobadas. Coberturas sintéticas:
> causas 88.89 %, equipos 75 %, técnicos 75 % y repuestos 83.33 %.
>
> Dependencia: requiere que T03 se integre primero por la extensión de `scripts/catalogos.py`.
> Pendiente: revisión técnica de causas y repuestos y validación de equipos/técnicos con
> información autorizada y anonimizada.

## T06 — esquema wiki v2

- **Título:** `MATRIX-S2-T06: definir esquema wiki v2 y verificador`
- **Base:** `main`, solo después de integrar T04.
- **Rama:** `feature/s2-t06-esquema-wiki-2`
- **Enlace manual:** <https://github.com/SebasCodex/MATRIX/compare/main...feature/s2-t06-esquema-wiki-2?expand=1>
- **Archivos:** `config/esquema_wiki.json`, `scripts/verificar_esquema.py`,
  `esquema/AGENTS.md`, `esquema/CLAUDE.md`, `pruebas/test_esquema_v2.py`,
  diez fichas y siete páginas sintéticas, y `docs/esquema-v2.md`.
- **Pruebas registradas:** cuatro pruebas específicas y 15 pruebas en la suite completa;
  el verificador aprobó siete páginas y diez fuentes sintéticas. `AGENTS.md` y
  `CLAUDE.md` se comprobaron idénticos byte a byte.
- **Dependencia:** T03/T04, cuyos catálogos alimentan tipos y nombres de página.
- **Riesgos/pendientes:** no están las diez fichas T05 reales; los umbrales 1/3/5 son
  propuestas pendientes de aprobación. Solo «estándar» habilita capacitación.

**Descripción sugerida**

> Define los tipos de página, niveles de conocimiento y umbrales propuestos para la wiki;
> añade instrucciones idénticas para agentes, verificador automático y pruebas sintéticas.
> Los nombres de página se vinculan a catálogos y se conserva la agrupación por motivo.
>
> Verificación disponible: cuatro pruebas específicas; suite integrada de 15 pruebas;
> `verificar_esquema.py` aprobó siete páginas y diez fuentes sintéticas. Los archivos
> `AGENTS.md` y `CLAUDE.md` son idénticos byte a byte.
>
> Dependencia: integrar T03 y T04 primero. Pendiente: validar los umbrales con el técnico
> y revalidar las diez fichas T05 reales autorizadas. Ningún umbral se declara aprobado.

## Orden de integración

1. Abrir/revisar T03 contra `main`; no integrar hasta revisión y autorización.
2. Tras integrar T03, abrir T04 contra `main`; comprobar que la comparación excluya T03.
3. Tras integrar T04, abrir T06 contra `main`; comprobar que la comparación excluya T03/T04.
4. No hacer merge desde este trabajo. La decisión y el método de integración corresponden
   a los responsables del repositorio.

## Verificación local final — 2026-12-04

Se ejecutó esta verificación exclusivamente con los catálogos y fixtures sintéticos del
repositorio. No se volvió a abrir ni procesar el JSON privado. No se creó ni actualizó
ninguna PR.

- **Suite:** `python -m unittest discover -s pruebas -v` — 23 pruebas aprobadas.
- **Integración sintética:** adaptador → Markdown T03/JSON T04 → lectores. T03 reconoció
  un motivo como `MOT-01` y conservó otro como `MOT-31` («otro»). Cada catálogo T04
  conservó el valor desconocido en `variantes_huerfanas`: 2 de 3 valores reconocidos y
  1 pendiente/no reconocido.
- **Valores incompletos:** `null` y vacíos se omitieron y contabilizaron; campos ausentes
  se registraron en el manifiesto; tipos incorrectos se marcaron inválidos sin asignar
  categorías.
- **T04:** `base-validar` confirmó causas (8), equipos (3), técnicos (2) y repuestos (4).
  Los cuatro archivos requeridos existen; hay cinco JSON en `config/catalogos`
  incluyendo T03, sin nombres duplicados bajo `config`.
- **T03 sintético:** CLI sobre diez reportes; 4/10 («otro»), 40 %. No es un resultado real.
- **T06 sintético:** esquema válido con siete páginas y diez fichas. `AGENTS.md` y
  `CLAUDE.md` son idénticos.
- **Privacidad/Git:** `git ls-files` no contiene entradas bajo `raw/`, `limpio/`,
  `fuentes/`, `datos_privados/`, `resultados_privados/`, `.venv/`, ni archivos `.env`,
  `.csv`, `.xls`, `.xlsx` o `.bundle`. `.venv/` y `resultados_privados/` están ignorados.

La validación demuestra compatibilidad técnica con los fixtures sintéticos, no aceptación
funcional. Continúan pendientes la revisión humana de los 30 motivos y sus asignaciones,
la validación autorizada de variantes reales de equipos/repuestos/técnicos, la confirmación
de causas y la revisión de umbrales de T06 con las fichas T05 reales. El diagnóstico
privado histórico no se recalculó en esta ejecución.

Estado de las PR: no se abrieron PR ni se hizo merge a `main`. La integración descrita a
continuación conserva la rama destino `MATRIX-PROYECTO/01` y no constituye aprobación
funcional de P2.

## Integración de P2 con MATRIX-PROYECTO/01

En la combinación de historiales del 2026-12-04 se conservaron tanto el historial previo
de `MATRIX-PROYECTO/01` como los commits P2. Se resolvieron los conflictos de instrucciones
y del verificador manteniendo las reglas históricas de privacidad, la especificación v2 y
la función `verificar()` que usa la ingesta existente.

- Suite completa combinada: **85 pruebas aprobadas**.
- Verificador T06: siete páginas y diez fichas sintéticas válidas; archivos de instrucciones
  idénticos.
- Catálogos T04: causas (8), equipos (3), técnicos (2) y repuestos (4) válidos.
- Adaptador T03/T04 y pruebas existentes de ingesta ejecutados; no se procesó ningún JSON
  privado.
- El diagnóstico 706 y los porcentajes sintéticos no se recalcularon ni modificaron.

La integración no implica aprobación funcional de T03/T04/T06 ni merge a `main`. Siguen
pendientes las revisiones humanas y la validación con materiales reales autorizados.
