# Catálogos base T04

## Alcance y estado

Los cuatro JSON tienen versión y validación. Las causas son una propuesta derivada
de los requisitos, no de reportes medidos. Equipos y repuestos siguen siendo
fixtures sintéticos porque la exportación real no trae especificaciones
estructuradas. El catálogo de técnicos se completó con los códigos TEC reales
anonimizados. Ninguno representa un catálogo aprobado por el técnico.

## Cobertura real (2026-12-07)

| Catálogo | Valores reales | Reconocidos | Cobertura | Brecha |
|---|---:|---:|---:|---|
| Causas | 0 | 0 | sin entradas | El export no trae campo de causa. |
| Equipos | 672 | 0 | 0,00 % | El export solo trae línea/modelo, sin cabezales ni ancho. |
| Técnicos | 703 | 703 | 100,00 % | 54 códigos TEC incorporados. |
| Repuestos | 148 | 12 | 8,11 % | Texto libre con varios repuestos por reporte; falta normalización y revisión. |

Los detalles y variantes huérfanas quedan en `datos_privados/cobertura_*.json`.

Para cerrar T04 falta revisión técnica de causas y repuestos, y una fuente con
cabezales y ancho por equipo. No se inventaron especificaciones.

La resolución es exacta después de normalizar acentos, mayúsculas y puntuación.
No se usa similitud difusa: una variante desconocida queda sin correspondencia en
vez de fusionarse con un repuesto o equipo parecido.

## Causas

Fuente: [causas.json](../config/catalogos/causas.json).

| ID | Nombre canónico | Variantes asignadas |
|---|---|---|
| CAU-01 | Cabezal seco por falta de uso | cabezal seco; cabezal reseco por desuso |
| CAU-02 | Damper o filtro gastado | damper gastado; filtro gastado |
| CAU-03 | Tinta de terceros | tinta de terceros; tinta no original |
| CAU-04 | Falla eléctrica del local | falla eléctrica en el local; problema eléctrico del local |
| CAU-05 | Manipulación del operador | manipulación del operador; uso incorrecto por el operador |
| CAU-06 | Desgaste normal | desgaste normal; desgaste por uso |
| CAU-07 | Falla de fábrica | falla de fábrica; defecto de fabricación |
| CAU-08 | No se determinó | causa no determinada; no se identificó la causa |

La validación exige exactamente CAU-01 a CAU-08 y la categoría “No se determinó”.
La lista requiere revisión técnica antes de atribuir cualquiera de estas causas a
un reporte.

## Equipos

Fuente: [equipos.json](../config/catalogos/equipos.json). Nombres y especificaciones
son exclusivamente de prueba.

| ID | Nombre canónico | Línea | Cabezales | Ancho (mm) | Variantes |
|---|---|---:|---:|---:|---|
| EQM-01 | Modelo sintético DTF 1 cabezal 300 mm | DTF | 1 | 300 | DTF 1 cabezal 300 mm; modelo ficticio DTF 30 cm |
| EQM-02 | Modelo sintético UV 2 cabezales 600 mm | UV | 2 | 600 | UV 2 cabezales 600 mm; modelo ficticio UV 60 cm |
| EQM-03 | Modelo sintético ecosolvente 2 cabezales 1600 mm | Ecosolvente | 2 | 1600 | ecosolvente 2 cabezales 1600 mm; modelo ficticio ecosolvente 160 cm |

No usar estas etiquetas como identificación de equipos reales. Faltan modelos,
variantes, número de cabezales y anchos confirmados por una fuente autorizada.

## Técnicos

Fuente: [tecnicos.json](../config/catalogos/tecnicos.json). Solo contiene códigos:

| Código sintético | Variantes sintéticas |
|---|---|
| TEC-01 | TEC 01; tec-01 |
| TEC-02 | TEC 02; tec-02 |

Los códigos no corresponden a personas. No se incorporan nombres ni se deducen
identidades. Para producir el catálogo operativo se necesita una relación de
códigos anonimizados aprobada y sus variantes inequívocas.

## Repuestos

Fuente: [repuestos.json](../config/catalogos/repuestos.json).

| ID | Nombre canónico | Tipo propuesto | Variantes |
|---|---|---|---|
| REP-01 | Damper genérico | consumible | damper; dampers |
| REP-02 | Damper DX5 | consumible | damper DX5; dampers DX5 |
| REP-03 | Tinta UV | consumible | tinta UV; tintas UV |
| REP-04 | Cabezal de impresión | no consumible | cabezal; cabezales de impresión |

“Damper” genérico y “Damper DX5” se conservan como entradas distintas; la
clasificación consumible/no consumible es provisional y requiere revisión técnica.

## Verificación y cobertura sintética

Ejecutar desde la raíz:

```powershell
python scripts/catalogos.py base-validar
python scripts/catalogos.py base-cobertura causas pruebas/datos_catalogos_base/causas.json
python scripts/catalogos.py base-cobertura equipos pruebas/datos_catalogos_base/equipos.json
python scripts/catalogos.py base-cobertura tecnicos pruebas/datos_catalogos_base/tecnicos.json
python scripts/catalogos.py base-cobertura repuestos pruebas/datos_catalogos_base/repuestos.json
```

La cobertura compara etiquetas de entrada con nombres y variantes normalizados.
No aplica similitud. Los valores sin correspondencia se escriben solo bajo
`datos_privados/`; la consola muestra cantidades, no los textos.

| Catálogo | Reconocidos / entradas sintéticas | Cobertura sintética | Sin correspondencia |
|---|---:|---:|---:|
| Causas | 8 / 9 | 88.89% | 1 |
| Equipos | 3 / 4 | 75.00% | 1 |
| Técnicos | 3 / 4 | 75.00% | 1 |
| Repuestos | 5 / 6 | 83.33% | 1 |

Estas cifras corresponden únicamente a los fixtures rotulados en
`pruebas/datos_catalogos_base/`. No son estimaciones ni mediciones reales. Los
catálogos no contienen variantes huérfanas: los JSON declaran listas vacías y el
validador rechaza cualquier variante no asignada.

## Pendientes de revisión

1. El técnico valida la lista cerrada de causas y el significado de “No se determinó”.
2. Coordinación aporta modelos y especificaciones confirmadas; reemplaza o retira
   los equipos sintéticos.
3. Coordinación entrega solo códigos TEC-xx y variantes ya anonimizadas; se
   investigan alias ambiguos antes de unificarlos.
4. El técnico confirma nombres canónicos y tipos de repuesto, en particular si
   los repuestos propuestos son consumibles.
5. Se vuelve a medir cobertura con exportaciones autorizadas en entorno local y
   se documenta como medición real solo si se ejecutó sobre esa fuente.
