# Diagnóstico estructural del JSON de prueba autorizado

## Alcance y privacidad

Se examinó únicamente la copia del archivo autorizada para esta prueba, ubicada
localmente bajo `datos_privados/recepcion_p2/autorizado_prueba_706/`. No se
inspeccionaron otros archivos privados. Este documento registra nombres de claves,
tipos y conteos agregados; no contiene valores de reportes, nombres de clientes ni
texto libre.

## Estructura observada

La raíz del JSON es una **lista de 706 objetos**, no un objeto individual. Las rutas
anidadas indicadas por el usuario existen en los 706 objetos; lo que cambia es si
`valor` contiene una cadena o `null`. No se detectó una ruta estructurada cuyo nombre
corresponda a causa.

| Dato | Ruta disponible | Presencia/tipo observado | Diagnóstico |
|---|---|---:|---|
| Motivo extraído | `campos_extraidos.motivo.valor` | 706 rutas; 629 cadenas y 77 `null` | Ruta válida en 629 registros; 77 sin valor |
| Motivo raíz | `motivo` | 706 cadenas; 629 no vacías | En los 629 casos con ambos valores, 623 son iguales y 6 difieren. Clasificarlos con T03 produjo el mismo ID en los 629 |
| Equipo/modelo extraído | `campos_extraidos.equipo.valor` | 706 rutas; 672 cadenas y 34 `null` | Hay 672 valores disponibles para comparar |
| Serie de equipo raíz | `serie_equipo` | 706 cadenas; 672 no vacías | Ruta alternativa observada; no se asume que equivalga al modelo |
| Técnico extraído | `campos_extraidos.tecnico.valor` | 706 rutas; 703 cadenas y 3 `null` | Ninguna cadena coincide con el patrón `TEC-xx` |
| Técnico asignado raíz | `tecnico_asignado` | 706 cadenas; 702 no vacías; 0 con patrón `TEC-xx` | No puede usarse como catálogo T04 sin anonimización/autorización |
| Perfil técnico raíz | `tecnico_perfil_id` | 706 cadenas; 0 con patrón `TEC-xx` | No es un código TEC válido para el catálogo |
| Causa | No se encontró una clave relacionada con `causa`, `diagnóstico`, `falla` o `avería` | Sin ruta detectada | La causa no está disponible como campo estructurado; no se infiere del motivo |
| Tipo de repuesto extraído | `campos_extraidos.repuestos_tipo.valor` | 706 rutas; 29 cadenas y 677 `null` | Campo indicado para T04; sus 29 valores no coincidieron con el catálogo actual |
| Descripción de repuesto extraída | `campos_extraidos.repuestos_descripcion.valor` | 706 rutas; 148 cadenas y 558 `null` | Ruta candidata para revisión técnica; no se sustituyó automáticamente |
| Cantidad de repuestos extraída | `campos_extraidos.repuestos_cantidad.valor` | 706 rutas; 145 cadenas y 561 `null` | Cantidad, no debe mezclarse con nombres canónicos |
| Código de repuesto extraído | `campos_extraidos.codigo_repuesto.valor` | 706 rutas; 3 cadenas y 703 `null` | Se conserva por separado; no se usa como nombre ni para cobertura |

Los objetos bajo `campos_extraidos.<campo>` también contienen metadatos de
extracción/revisión. El adaptador solo utiliza `.valor` y no copia esos metadatos.

## Resultados diagnósticos

### T03

Sobre los 629 motivos no vacíos de la ruta configurada:

- 616 quedaron en `MOT-31` («otro»): **97.93 %**.
- 13 coincidieron con motivos propuestos: 3 por variante exacta y 10 por regla
  declarativa; ninguno por similitud.
- El archivo de candidatos privados registra 446 textos distintos de «otro»; sus
  contenidos no se incluyeron en este documento.

La diferencia de seis valores entre las dos rutas de motivo no explica el porcentaje:
las dos rutas produjeron el mismo ID de clasificación en los 629 registros comparables.
La causa inmediata comprobable es que los textos no coincidieron con las variantes,
reglas ni el umbral de similitud existentes. Los catálogos son propuestas sintéticas;
sin revisar los textos con el técnico no se puede atribuir una causa semántica más
precisa. No se modificó el umbral.

### T04

- **Causas:** no hay ruta detectada; salida vacía y cobertura no calculable.
- **Equipos:** 0/672 reconocidos por el catálogo actual, cuyos modelos son sintéticos.
- **Técnicos:** 703 valores no cumplen `TEC-xx`; fueron excluidos, sin imprimirlos.
- **Repuestos:** 0/29 reconocidos al usar `repuestos_tipo.valor`. La ruta de descripción
  tiene 148 cadenas y requiere confirmación técnica antes de usarla como nombre de pieza.
- **Códigos de repuesto:** 3 valores se conservaron en archivo auxiliar privado y no se
  mezclaron con los nombres del catálogo.

Estos son conteos de diagnóstico del archivo autorizado, no coberturas reales aprobadas.
Los porcentajes de equipos y repuestos reflejan comparación contra catálogos sintéticos,
no una medición de aceptación.

## Pendientes de revisión

1. El técnico confirma si `repuestos_descripcion.valor` contiene nombres de repuesto
   adecuados para el catálogo y cómo tratar `repuestos_tipo.valor`.
2. Coordinación proporciona códigos TEC-xx anonimizados; no se incorporan nombres ni
   se derivan identidades.
3. La causa permanece sin fuente estructurada. No se debe inferir de motivo o
   procedimiento sin una regla aprobada.
4. Confirmar si `motivo` raíz o `campos_extraidos.motivo.valor` es la fuente canónica.
   Sus clasificaciones agregadas coinciden en este archivo, pero seis pares de textos
   no son idénticos.
5. Cualquier otro archivo o lote requiere autorización independiente y revisión de su
   propia estructura antes de adaptar sus campos.

## Verificación final de integración

El 2026-12-04 se verificó el flujo adaptador → lectores T03/T04 con datos inventados en
una prueba aislada. Esta revisión no volvió a abrir ni procesar el archivo privado de
706 registros y no recalculó sus conteos.

La integración sintética conservó los motivos T03 no reconocidos como `MOT-31` («otro»)
y los valores T04 sin correspondencia en `variantes_huerfanas`, sin asignarles un ID
canónico. `null`, vacíos y campos ausentes quedaron omitidos y contabilizados; los tipos
incorrectos quedaron señalados como inválidos. La suite completa resultó en 23 pruebas
aprobadas. El detalle de cobertura sintética, catálogos y verificaciones Git está en
`PR_P2.md`; nada de ello modifica la conclusión del diagnóstico privado ni constituye
validación funcional real.

La combinación posterior de la rama P2 con `MATRIX-PROYECTO/01` se validó sin volver a
procesar el JSON privado: 85 pruebas pasaron en la suite combinada. La verificación cubrió
la compatibilidad del esquema histórico y v2, los cuatro catálogos T04 y los fixtures
sintéticos; no modifica ni sustituye los conteos de este diagnóstico.
