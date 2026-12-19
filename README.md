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
python scripts/fichas.py --fuentes "$MATRIX_DATOS\fuentes" --salida "$MATRIX_DATOS\fichas" --perfil gemini --metricas "$MATRIX_DATOS\metricas_fichas.csv"

# 5. Indicadores calculados con scripts
python scripts/indicadores.py --fichas "$MATRIX_DATOS\fichas" --fuentes "$MATRIX_DATOS\fuentes" --salida docs/indicadores.md --json-salida "$MATRIX_DATOS\indicadores.json" --datos-privados "$MATRIX_DATOS\datos_privados" --salida-posventa "$MATRIX_DATOS\resultados_privados\posventa.csv"

# 6. Wiki por lotes y revisión
python scripts/ingesta.py --modo simulado --fuentes "$MATRIX_DATOS\fuentes" --salida-raiz "$MATRIX_DATOS\wiki" --datos-privados "$MATRIX_DATOS\datos_privados"
python scripts/verificar_wiki.py --wiki "$MATRIX_DATOS\wiki\wiki-gemini" --fuentes "$MATRIX_DATOS\fuentes"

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

## Ingesta con Google Gemini

La ingesta mantiene la validación de privacidad, el procesamiento por lotes, el registro de métricas y la revisión de enlaces. El único proveedor configurado es Gemini.

```powershell
# Ejecución simulada: no requiere clave ni conexión a Gemini
python scripts/ingesta.py --modo simulado --perfiles gemini --lote 10 --max-reportes 5

# Revisar la wiki generada
python scripts/verificar_wiki.py --wiki wiki-gemini --fuentes fuentes
python scripts/verificar_obsidian.py --wiki wiki-gemini

# Probar el cliente Gemini en modo mock
python scripts/modelos.py --perfil gemini --modo mock --prompt "Responde solamente: MATRIX OK"

# Ejecutar pruebas
python -m pytest -q
```

La ingesta simulada genera `wiki-gemini/` y registra el perfil `gemini-sim`. No realiza llamadas externas ni representa resultados de un modelo real.

El cliente REST de Gemini se usa desde `scripts/fichas_modelo.py`. El modo real permanece deshabilitado en `config/modelos.json` hasta verificar modelo y tarifas oficiales, completar la anonimización, configurar `GEMINI_API_KEY` localmente y obtener autorización de Coordinación. No se habilita el modo real solo por añadir una clave.

Los scripts de comparación A/B de dos proveedores quedan fuera del flujo operativo de proveedor único; no deben utilizarse para afirmar que Gemini fue comparado contra otro modelo. Las funciones independientes de calidad, validación de wiki, privacidad y métricas se conservan.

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
