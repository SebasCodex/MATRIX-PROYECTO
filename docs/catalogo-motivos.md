# Catálogo de motivos de servicio

## Alcance y estado

El catálogo de `config/catalogos/motivos.json` contiene 30 motivos propuestos y la
categoría `otro`. La versión inicial y el umbral de similitud están marcados como
pendientes de revisión técnica. No se han validado con reportes reales.

El clasificador no reescribe los reportes ni corrige su contenido. Devuelve un ID
propuesto por reporte y conserva el texto original cuando lo asigna a `otro`. Los
textos, candidatos y muestras de reportes se guardan bajo `datos_privados/`; no se
deben copiar al repositorio ni a una wiki.

## Clasificación

El proceso aplica, en orden:

1. Coincidencia exacta con el nombre o una variante del catálogo.
2. Reglas declarativas configuradas en el JSON.
3. Similitud de texto con `difflib`, usando el umbral del catálogo.
4. `otro`, conservando el texto para revisión local.

Si hay un empate, prevalece el ID ordenado primero. La normalización elimina
acentos, mayúsculas y puntuación, y trata `DTF`, `Ploter DTF`, `DTF 2H` y
`DTF 2HD` como la misma línea.

## Uso local

Desde la raíz del repositorio:

```powershell
python scripts/catalogos.py candidatos pruebas/datos_catalogos/reportes_sinteticos
python scripts/catalogos.py clasificar pruebas/datos_catalogos/reportes_sinteticos
python scripts/catalogos.py cobertura pruebas/datos_catalogos/reportes_sinteticos
python scripts/catalogos.py muestra pruebas/datos_catalogos/reportes_sinteticos -n 50
python scripts/catalogos.py exportar
```

`candidatos`, `clasificar` y `muestra` escriben sus resultados por defecto bajo
`datos_privados/`. La muestra es aleatoria y contiene hasta 50 reportes que
quedaron en `otro`; si hay menos de 50, se guarda la cantidad disponible. `exportar`
genera un JSON neutro versionado en `config/catalogos/exportacion_motivos_v1.json`
con la nota de que el formato debe confirmarse con P3. Se puede cambiar cada ruta
de salida con `--salida`.

El comando `cobertura` informa el porcentaje asignado a `otro`. Solo lo etiqueta
como sintético si todos los reportes de entrada contienen el marcador de origen
sintético. Un resultado sobre fixtures no es una medición de cobertura real ni
permite concluir que se cumple un umbral de aceptación.

## Fixture y revisión humana

`pruebas/datos_catalogos/reportes_sinteticos/` contiene diez reportes inventados de
impresoras DTF, UV y ecosolvente. El diagnóstico no identificó un fixture P1 ni
diez fichas T05; por tanto, el fixture es únicamente una base de pruebas sintética.

Antes de usar el catálogo en operación, el técnico debe revisar sus nombres,
definiciones, variantes y reglas, y corregir la propuesta con evidencia real
procesada localmente. Coordinación y el técnico deben evaluar `otro` en la
exportación completa y revisar una muestra de hasta 50 casos. No se debe cambiar
el umbral para forzar un porcentaje objetivo. Los textos reales y resultados de
esa revisión permanecen en almacenamiento privado local.
