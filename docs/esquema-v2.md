# Esquema de wiki MATRIX v2

## Estado

El esquema y sus umbrales son una propuesta pendiente de validación técnica.
Se revalidó con **10 fichas reales anonimizadas** (`origen: fichas`): 9 páginas,
10 citas, y una página que agrupa dos frases distintas del mismo motivo. El
verificador dio verde. La aprobación de los umbrales por el técnico sigue pendiente.

## Tipos de página

`config/esquema_wiki.json` declara siete tipos:

| Tipo | Catálogo de nombres |
|---|---|
| `falla` | Motivos T03 |
| `modelo` | Equipos T04 |
| `maquina` | Equipos T04 |
| `procedimiento` | Motivos, causas o repuestos T03/T04 |
| `repuesto` | Repuestos T04 |
| `pendiente` | Motivos, causas, equipos o repuestos T03/T04 |
| `frecuencia` | Motivos T03 |

Cada página tiene `tipo`, `catalogo_id`, `nivel_conocimiento`,
`para_capacitacion` y `origen` en su encabezado YAML. El nombre del archivo se
deriva del tipo, el ID y el nombre canónico del catálogo. Por ejemplo:
`falla-mot-01-franjas-blancas.md`. El verificador rechaza nombres y títulos
derivados de frases libres, IDs desconocidos y páginas duplicadas para el mismo
tipo e ID.

Una frase diferente que se clasifique en el mismo motivo referencia la misma
página de falla. Las citas de cada afirmación deben referir a un archivo fuente
existente; los enlaces `[[pagina]]` deben resolver dentro de la bóveda.

## Niveles

| Nivel | Umbral propuesto | Uso en capacitación |
|---|---:|---|
| `registrado` | 1 reporte distinto | No |
| `frecuente` | 3 reportes distintos | No |
| `estándar` | 5 reportes distintos | Es el único nivel que puede habilitarse |

Los umbrales son provisionales y requieren validación técnica. El verificador
comprueba que el nivel de cada página corresponda a sus citas distintas y que
ningún nivel distinto de `estándar` tenga `para_capacitacion: true`. No eleva
niveles ni genera citas.

## Instrucciones de ingesta

`esquema/AGENTS.md` y `esquema/CLAUDE.md` contienen las mismas reglas byte a byte:
privacidad, citas, tipos, IDs de catálogo, estructura de páginas y niveles. Las
páginas sobre máquinas se asocian a un modelo del catálogo y a un código de
máquina ya anonimizado; no se identifican máquinas por texto libre.

La sección de plantillas usa únicamente ejemplos de impresoras sintéticas. Los
campos sin evidencia se escriben como `no registrado`; no se infieren causas,
procedimientos ni resultados.

## Verificación reproducible

Desde la raíz del proyecto:

```powershell
python scripts/verificar_esquema.py
python -m unittest discover -s pruebas -p test_esquema_v2.py -v
```

La ejecución por defecto valida siete páginas sintéticas y diez fichas sintéticas.
Para una bóveda autorizada, se deben indicar explícitamente `--wiki` y `--fuentes`;
el origen de rutas no predeterminadas se informa como no verificado:

```powershell
python scripts/verificar_esquema.py --wiki RUTA_WIKI --fuentes RUTA_FUENTES
```

La verificación automática comprueba JSON, identidad de instrucciones, tipos,
niveles, nombres, unicidad de página, citas y enlaces. No sustituye la revisión
humana ni prueba que las categorías o los umbrales sean técnicamente correctos.
