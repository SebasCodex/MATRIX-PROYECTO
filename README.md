# MATRIX

Base de conocimiento técnica de GO Service LATAM construida a partir de reportes de
servicio exportados de RP-TECH.

## Preparación

Desde la raíz del proyecto, instale las dependencias:

```powershell
python -m pip install -r requirements.txt
```

`tiktoken` es opcional; sin él se estima el conteo con caracteres/4. Para archivos `.xls`
se incluye `xlrd`.

## Flujo real del Sprint 2

La exportación real, la tabla de códigos y todo archivo con nombres quedan en una carpeta local fuera del repositorio. Por ejemplo:

```powershell
$MATRIX_DATOS = "C:\MATRIX-datos"
```

Pasos, en orden:

```powershell
# 1. Limpieza: un Markdown por reporte + informe de calidad
python scripts/limpieza.py "$MATRIX_DATOS\raw\reportes_aprobados_706.json" --salida "$MATRIX_DATOS\limpio"
python scripts/informe_calidad.py "$MATRIX_DATOS\raw\reportes_aprobados_706.json" --salida "$MATRIX_DATOS\informe_calidad.md"

# 2. Anonimización de campos y texto libre + verificación
python scripts/anonimizar.py --limpio "$MATRIX_DATOS\limpio" --salida "$MATRIX_DATOS\fuentes" --datos-privados "$MATRIX_DATOS\datos_privados"
python scripts/verificar_anonimizacion.py --fuentes "$MATRIX_DATOS\fuentes" --datos-privados "$MATRIX_DATOS\datos_privados" --raiz-wiki "$MATRIX_DATOS"

# 3. Catálogos: cobertura y export para RP-TECH
python scripts/catalogos.py cobertura "$MATRIX_DATOS\fuentes"
python scripts/catalogos.py exportar

# 4. Fichas desde las fuentes anonimizadas
python scripts/fichas.py --fuentes "$MATRIX_DATOS\fuentes" --salida "$MATRIX_DATOS\fichas" --perfil claude --metricas "$MATRIX_DATOS\metricas_fichas.csv"

# 5. Indicadores calculados con scripts
python scripts/indicadores.py --fichas "$MATRIX_DATOS\fichas" --fuentes "$MATRIX_DATOS\fuentes" --salida docs/indicadores.md --json-salida "$MATRIX_DATOS\indicadores.json" --datos-privados "$MATRIX_DATOS\datos_privados" --salida-posventa "$MATRIX_DATOS\resultados_privados\posventa.csv"

# 6. Wiki por lotes y revisión
python scripts/ingesta.py --modo simulado --fuentes "$MATRIX_DATOS\fuentes" --salida-raiz "$MATRIX_DATOS\wiki" --datos-privados "$MATRIX_DATOS\datos_privados"
python scripts/verificar_wiki.py --wiki "$MATRIX_DATOS\wiki\wiki-claude" --fuentes "$MATRIX_DATOS\fuentes"

# 7. Guía de diagnóstico por línea
python scripts/guia_lineas.py --fichas "$MATRIX_DATOS\fichas" --fuentes "$MATRIX_DATOS\fuentes" --salida docs/guia-lineas.md

# 8. Pruebas y entrega
python -m unittest discover -s pruebas
scripts/entrega.ps1
```

El modo real de modelos permanece deshabilitado hasta cargar claves, IDs, versiones y tarifas oficiales en `config/modelos.json`. La posventa con nombres se genera solo en `resultados_privados/` y no se versiona.

## Limpieza de exportaciones

Guarde la exportación en `raw/` (carpeta local ignorada por Git) y ejecute:

```powershell
python scripts/limpieza.py raw/exportacion.xlsx --salida limpio --max 100
python scripts/anonimizar.py
python scripts/verificar_anonimizacion.py
```

También se aceptan archivos `.xls` y `.csv`. La limpieza genera un Markdown por reporte,
con fecha ISO, sin campos vacíos, casillas vacías, texto legal ni pie de página. El
contenido técnico y la ortografía no se corrigen. El programa compara los campos con
contenido antes y después de escribirlos y falla indicando los reportes si detecta
pérdidas. Los alias de encabezados se pueden extender en `scripts/comun.py`, en el
diccionario `ALIAS`; se comparan sin distinguir acentos ni mayúsculas.

La anonimización transforma cliente, técnico y máquina a códigos persistentes; conserva
el modelo del equipo y el número de reporte, y elimina teléfono, contacto, dirección y
firma. La verificación busca los datos reales conocidos en `fuentes/` y en las carpetas
`wiki-*`; sale con código 1 si encuentra coincidencias. Para revertir un código solo cuando
está asociado al reporte indicado:

```powershell
python scripts/verificar_anonimizacion.py --revertir CLI-0003 R-001905
```

La reversión y los códigos solo funcionan en la máquina que conserva los archivos
privados. `limpio/` todavía contiene datos personales y no debe compartirse ni subirse a
Git. `raw/`, `limpio/`, `fuentes/`, `datos_privados/`, archivos `.env`, hojas de cálculo y
CSV también están excluidos por `.gitignore`.

## Pruebas sintéticas

Las pruebas generan sus propios reportes ficticios y no leen exportaciones reales:

```powershell
python -m unittest discover -s pruebas -v
```

Para generar manualmente 100 filas sintéticas:

```powershell
python pruebas/generar_datos_prueba.py --salida $env:TEMP\exportacion_sintetica.xlsx --cantidad 100
```

## Esquema para agentes

Las reglas de escritura, citas y privacidad están en `esquema/CLAUDE.md` y
`esquema/AGENTS.md`. Deben ser idénticos para que ambos perfiles reciban el mismo esquema.
Verifíquelo antes de una ingesta:

```powershell
python scripts/verificar_esquema.py
```

La ingesta debe recibir únicamente Markdown anonimizados de `fuentes/`; no debe leer
`raw/`, `limpio/` ni `datos_privados/`.

## Ingesta dual (modo simulado predeterminado)

Al recibir fuentes anonimizadas y su tabla local de códigos, el flujo determinista de
prueba se ejecuta con ambos perfiles, sin conexión ni claves:

```powershell
python scripts/ingesta.py --modo simulado --perfiles claude deepseek --lote 10 --max-reportes 5
```

El ejemplo limita el conjunto a cinco reportes para validar el esquema antes del piloto.
El proceso escribe `wiki-claude/`, `wiki-deepseek/` y `metricas/lotes.csv`. La versión se
marca `claude-sim` o `deepseek-sim`; tokens se estiman con caracteres/4 y costos se
calculan usando tarifas ilustrativas, no oficiales. Todas las páginas simuladas incluyen
`origen: simulado` y cada wiki tiene `SIMULADO.md`.

El modo real está deshabilitado: `scripts/ingesta.py --modo real` termina con error antes
de leer datos, claves o realizar conexiones. No ejecutar con credenciales reales. La
configuración del modo real requiere una implementación y autorización posteriores.

```powershell
python scripts/ingesta.py --modo real
```

La nota de `config/tarifas.json` es obligatoria: sus tarifas son de ejemplo y no se usan
para representar costos reales. Ninguna clave debe pegarse en la terminal compartida,
documentación o control de versiones.

Para ejecutar el piloto simulado de 100 reportes, primero limpia y anonimiza la
exportación; después pasa solamente `fuentes/` al ingestor:

```powershell
python scripts/limpieza.py raw/exportacion.xlsx --salida limpio --max 100
python scripts/anonimizar.py
python scripts/verificar_anonimizacion.py
python scripts/ingesta.py --modo simulado --perfiles claude deepseek --lote 10
```

La corrida simulada registra cada lote en `metricas/lotes.csv`. No es una medición de
calidad, costo o velocidad de los proveedores reales.

## Revisión automática de wikis

Después de la ingesta, revise citas, enlaces internos, páginas huérfanas y cobertura de
causa y solución contra las fuentes anonimizadas:

```powershell
python scripts/verificar_wiki.py --wiki wiki-claude --fuentes fuentes --informe docs/entregas/revision-claude.md
python scripts/verificar_wiki.py --wiki wiki-deepseek --fuentes fuentes --informe docs/entregas/revision-deepseek.md
```

El verificador termina con código `1` si encuentra enlaces rotos, páginas factuales sin
citas, citas a reportes inexistentes o páginas huérfanas. La ausencia de una causa o de
procedimiento y conclusión se informa por separado y no se infiere de otros campos. Esta
comprobación automática no sustituye la revisión técnica de una persona.

## Banco de evaluación y consulta ciega

`pruebas/banco_preguntas.csv` contiene 30 filas vacías distribuidas en 12 de diagnóstico,
5 de frecuencia, 5 de historia de máquina, 4 de pendientes y 4 de repuestos. El técnico
debe completar las preguntas, respuestas esperadas y reportes de respaldo; no se deben
inventar preguntas ni respuestas para llenar la plantilla. Para frecuencias, use un campo
admitido (`motivo`, `causa`, `modelo` o `repuestos`), el valor exacto del campo y todos
los IDs de reportes coincidentes separados por punto y coma:

```powershell
python scripts/verificar_frecuencias.py --banco pruebas/banco_preguntas.csv --fuentes fuentes
```

La verificación cuenta cada reporte una vez por coincidencia exacta normalizada. Un banco
incompleto termina con código `2`; un conteo o respaldo incorrecto, con código `1`.

Para demostrar el flujo T08 sin usar modelos reales, genere respuestas deterministas solo
desde los fixtures sintéticos. Estas respuestas no representan a Claude ni DeepSeek y no
son evidencia de calidad:

```powershell
New-Item -ItemType Directory -Force resultados_privados | Out-Null
python scripts/generar_datos_sinteticos.py
python scripts/generar_respuestas_sinteticas.py
python scripts/preparar_consulta_ciega.py --banco pruebas\datos_sinteticos\banco_sintetico.csv --claude-sim resultados_privados\respuestas_claude_sim.csv --deepseek-sim resultados_privados\respuestas_deepseek_sim.csv --fuentes pruebas\datos_sinteticos\fuentes
python scripts/resumir_consulta_ciega.py --presentacion resultados_privados\presentacion_ciega.csv --fuentes pruebas\datos_sinteticos\fuentes
```

El flujo exige 30 preguntas sintéticas, citas existentes y perfiles etiquetados como
simulados; oculta la identidad en A/B y guarda la asignación solo en
`datos_privados/asignacion_ciega.csv`. La hoja conserva vacíos todos los campos de
calificación y afirmaciones inventadas. El verificador final comprueba el modo y las citas,
pero no acepta evaluaciones, no revela la asignación y no calcula métricas de calidad.

`pruebas/banco_preguntas.csv` sigue vacío hasta que un técnico escriba las preguntas y
respuestas reales. T08 queda parcial: requiere preguntas del técnico, respuestas reales
obtenidas de ambas wikis y evaluación ciega humana. No se generaron puntuaciones ni se
recomienda un modelo.

## Comparación de perfiles

Después de una corrida de ingesta, genere el informe comparativo a partir de
`metricas/lotes.csv`:

```powershell
python scripts/comparar.py
```

Los valores predeterminados son `--registro metricas/lotes.csv`, `--tarifas
config/tarifas.json`, `--calidad metricas/calidad_t08.json` y `--salida
docs/comparacion.md`. El informe agrupa por perfil y muestra tokens y USD por reporte, costo
total, duración media, errores, archivos creados y modificados, y la paridad de IDs de reportes
por lote. Las métricas estructurales se delegan en `verificar_wiki.analizar_wiki`; si no hay
`fuentes/`, cada celda indica `not available` y no se completa con ceros.

Solo se emite una recomendación si todas las filas tienen `modo=real`,
`tarifas_real_verificadas` es `true` en `config/tarifas.json` y existen resultados T08 en
`metricas/calidad_t08.json`. Mientras falte cualquiera de esas tres entradas, el veredicto queda
bloqueado y las nombra una por una; el informe no ordena ni declara superior a un modelo. Los
códigos de salida son `0` si el informe se escribió, `3` si el veredicto está bloqueado y se usó
`--exigir-recomendacion`, `4` si el archivo de registros falta, está vacío o no se puede leer, y
`5` si falta una columna requerida (el mensaje la nombra). El archivo de registros y las carpetas
`wiki-*` nunca se modifican.

## Preparación de ejecución real

Las instrucciones para una persona autorizada están en
[`docs/modo_real.md`](docs/modo_real.md). La fórmula de proyección para 1434 reportes
está en [`docs/proyeccion_costo.md`](docs/proyeccion_costo.md). El modo real sigue
deshabilitado y el comparador no emitirá recomendación sin datos reales.

## Reproducibilidad y entrega

En Windows, desde la raíz:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\entrega.ps1
```

El script crea `matrix_AAAA-MM-DD.bundle`, verifica el bundle, clona `main`, instala
dependencias, ejecuta las pruebas, audita `git ls-files`, comprueba que el bundle sea
menor de 5 MB y registra el hash HEAD de `main`.

En Git Bash o shells compatibles puede usar:

```sh
sh scripts/entrega.sh
```

Si PowerShell no está disponible, use `scripts/entrega.ps1` desde una terminal Windows
con PowerShell instalado.

## Privacidad y entrega

`datos_privados/tabla_codigos.csv` mantiene los códigos entre exportaciones y
`datos_privados/reportes_codigos.csv` permite la reversión por reporte. Son archivos
locales sensibles. La tabla de códigos se entrega a Coordinación por un canal autorizado y
nunca se sube a Git. No se deben incluir exportaciones reales, tablas de códigos ni datos
de clientes en las pruebas o en el control de versiones. La verificación no sustituye la
revisión de Coordinación ni detecta nombres que nunca aparecieron en campos conocidos.

El código de este proyecto fue generado con asistencia de inteligencia artificial.
