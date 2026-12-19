# Adaptación segura de entrada P2

## Estado de autorización y formato

El usuario autorizó exclusivamente un archivo JSON como dato de prueba; no autorizó
procesar otros archivos privados. Indicó que ese archivo tiene un objeto de reporte en
la raíz, las rutas de motivo/equipo/técnico/repuestos que aparecen abajo, y que no hay
campo de causa. La autorización no implica que otros reportes tengan el mismo esquema.
El adaptador se probó con datos sintéticos antes de aplicar esta única configuración.

## Contratos de los lectores actuales

| Lector | Forma que consume | Campos que necesita | Salida/resultado | Información que falta del JSON recibido |
|---|---|---|---|---|
| T03: `cargar_reportes` | Carpeta recursiva de archivos Markdown | Campo `Motivo`; el ID se deriva del nombre `R-######.md` o del nombre base; origen opcional para distinguir fixtures sintéticos | Candidatos, clasificaciones y métricas de motivos. Los textos «otro» se almacenan en privado | Ruta de la lista de reportes y ruta del campo que contiene el motivo |
| T04: `base-cobertura` | Un JSON por catálogo, objeto con `valores: []` y `origen` | Valores para causas, equipos/modelos, técnicos y repuestos; técnicos deben ser códigos TEC-xx anonimizados | Conteos y cobertura; las variantes sin correspondencia se almacenan en privado | Rutas de cada campo/categoría; confirmar si hay valores múltiples por registro |
| Adaptador | JSON privado con un objeto raíz, una lista raíz o una lista en ruta configurable | Mapeos explícitos para motivo y categorías T04; la ruta de causa puede faltar | Markdown mínimo T03, cuatro JSON T04, códigos de repuesto auxiliares y manifiesto, todo bajo `datos_privados/` | La autorización cubre un solo JSON; no se conocen ni infieren los esquemas de otros reportes |

### Rutas recibidas para el único JSON autorizado

| Dato | Ruta indicada | Tratamiento |
|---|---|---|
| Registros | `-` (objeto raíz) | Se procesa como un único registro |
| Motivo | `campos_extraidos.motivo.valor` | Requerido por T03 |
| Causa | No existe | Se genera entrada T04 vacía; no se inventa una causa |
| Equipo/modelo | `campos_extraidos.equipo.valor` | Entrada de cobertura T04 bajo almacenamiento privado |
| Técnico | `campos_extraidos.tecnico.valor` | Solo se conserva si es código TEC-xx; cualquier otro valor se omite y se reporta sin imprimirlo |
| Repuestos | `campos_extraidos.repuestos_tipo.valor` | Entrada de cobertura T04 bajo almacenamiento privado |
| Código de repuesto | `campos_extraidos.codigo_repuesto.valor` | Se conserva por separado; no se suma a la cobertura por nombres de repuesto |

No se requieren para la adaptación los campos de cliente, contacto, teléfono,
dirección, firma ni otros datos personales; no se copian a las salidas. El adaptador
usa identificadores secuenciales internos `R-000001`, etc., para no exportar el
número original del reporte.

## Validación y tratamiento de errores

- La entrada y la carpeta de salida deben estar bajo `datos_privados/`.
- El archivo original se abre solo para lectura; la carpeta de salida debe ser nueva.
  Si ya existe, el adaptador se detiene y no la sobrescribe.
- Se informa el índice del registro y los nombres de los campos faltantes/inválidos,
  nunca sus valores.
- El motivo es obligatorio para generar la ficha T03. Las rutas T04 deben estar
  mapeadas; los valores vacíos se cuentan y no se consideran una variante.
- El catálogo de técnicos solo admite códigos con formato `TEC-xx`; cualquier otro
  valor se omite de esa salida y el registro se marca inválido sin imprimir el valor.
- `codigo_repuesto` se guarda aparte como dato auxiliar privado, no se mezcla con
  `repuestos.json` ni se usa para medir cobertura T04, que compara nombres y variantes.
- Los datos fuente y de salida permanecen locales; el script no hace solicitudes de
  red ni registra los textos de los reportes.

## Ejemplo de ejecución futura

El siguiente ejemplo usa las rutas autorizadas para este único archivo. Se debe
seleccionar el archivo exacto autorizado; no apuntar a una carpeta o lote completo.

```powershell
python scripts/adaptar_entrada_p2.py `
  datos_privados\recepcion_p2\autorizado_prueba_706\reportes_aprobados_706.json `
  datos_privados\adaptacion_p2\autorizado_prueba_706 `
  --ruta-registros - `
  --campo-motivo campos_extraidos.motivo.valor `
  --campo-equipos campos_extraidos.equipo.valor `
  --campo-tecnicos campos_extraidos.tecnico.valor `
  --campo-repuestos campos_extraidos.repuestos_tipo.valor `
  --campo-codigo_repuesto campos_extraidos.codigo_repuesto.valor
```

La adaptación genera `t03_reportes/`, `t04_entradas/` y `manifiesto.json` bajo la
carpeta privada indicada. Luego de autorización y confirmación de los campos, los
lectores existentes pueden ejecutarse así (sin publicar los resultados):

```powershell
python scripts/catalogos.py --catalogo config\catalogos\motivos.json cobertura datos_privados\adaptacion_p2\ejecucion_001\t03_reportes
python scripts/catalogos.py --catalogo config\catalogos\motivos.json candidatos datos_privados\adaptacion_p2\ejecucion_001\t03_reportes
python scripts/catalogos.py base-cobertura causas datos_privados\adaptacion_p2\ejecucion_001\t04_entradas\causas.json --salida datos_privados\adaptacion_p2\ejecucion_001\cobertura_causas.json
```

Repetir `base-cobertura` para `equipos`, `tecnicos` y `repuestos`, usando un archivo de
salida diferente por categoría. No se debe cambiar el umbral T03 para forzar una
cobertura determinada.

## Verificación realizada

Las pruebas usan registros inventados para comprobar mapeos, campos ausentes, códigos
TEC, adaptación T03/T04, salida privada, ausencia de valores en consola/manifiesto,
preservación del archivo sintético y prevención de sobrescritura. El adaptador se ejecutó
anteriormente una vez contra el JSON de prueba autorizado para producir el diagnóstico
agregado documentado; esta revisión final no volvió a leer ni procesar ese archivo. La
prueba integrada más reciente usa únicamente datos sintéticos y completa adaptador,
archivos generados y lectores T03/T04.
