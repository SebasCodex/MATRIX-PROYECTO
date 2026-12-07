# Ingesta incremental y control de costos

## Estado y alcance

`scripts/ingesta.py` procesa las fuentes Markdown anonimizadas en lotes ordenados y
escribe un registro CSV de tokens, costo y duración. El estado
`metricas/estado_ingesta.json` guarda cada lote con una huella de su contenido:
los lotes completados no se vuelven a procesar ni generan una segunda fila de
métricas al repetir el comando. Cada fuente completada conserva además su huella:
al llegar reportes nuevos se asignan a lotes siguientes sin reingestar los IDs ya
completados, y una fuente modificada se detiene para evitar un cargo duplicado.

El repositorio todavía no habilita llamadas reales: `config/modelos.json` tiene
`modo_real_habilitado: false`, IDs de modelo vacíos y estados pendientes; las
tarifas reales tampoco están verificadas en `config/tarifas.json`. Por tanto, las
ejecuciones disponibles son simuladas y su costo es ilustrativo. No presentes sus
resultados como ingesta real ni como selección de modelo.

Los motivos se clasifican con `config/catalogos/motivos.json`; la página de falla
y la de frecuencia usan el ID y nombre canónicos del catálogo. El verificador
comprueba que cada reporte tenga páginas canónicas, que el ID del encabezado
coincida con el catálogo y que dos IDs no colisionen en una ruta.

## Corrida piloto

Después de confirmar que `fuentes/` contiene exclusivamente archivos anonimizados
autorizados y de validar la tabla privada:

```sh
python scripts/ingesta.py \
  --modo simulado \
  --perfiles claude \
  --fuentes fuentes \
  --max-reportes 10 \
  --lote 10 \
  --estado-lotes metricas/estado_ingesta.json \
  --registro-lotes metricas/lotes.csv
```

Para reanudar, vuelve a ejecutar el mismo comando con las mismas fuentes y rutas.
Los lotes completados se omiten. Si el proceso quedó en `en_progreso` o `fallido`,
el script se detiene: revisa el estado y confirma que no hubo cargo antes de
habilitar un reintento con `--reintentar-fallidos`. No borres el archivo de estado
para forzar una corrida.

Valida la wiki resultante con las fuentes autorizadas:

```sh
python scripts/verificar_wiki.py \
  --wiki wiki-claude \
  --fuentes fuentes \
  --catalogo-motivos config/catalogos/motivos.json \
  --informe docs/revision/wiki-claude.md
```

Repite la revisión después de cada incremento y antes de compartir la bóveda.
Esta comprobación estructural no sustituye la verificación humana de afirmaciones,
la revisión de privacidad ni la aprobación técnica.

## Corrida real sobre 706 reportes (2026-12-07)

Se ejecutó la ingesta simulada sobre las 706 fuentes reales anonimizadas:

- 706 reportes en 71 lotes.
- 61 páginas: 29 motivos × página de falla y de frecuencia, más índice y log.
- **0 enlaces rotos, 0 citas faltantes, 0 citas a reportes inexistentes, 0 páginas huérfanas, 0 colisiones y 0 páginas canónicas faltantes.**
- **20 de 20 afirmaciones al azar** coinciden con el motivo de su reporte fuente (una motivación vacía se considera `no registrado`).
- Se aceptan IDs reales como `R-0005-C` y UUID, además de `R-######`.
- Solo quedan 706 reportes sin causa explícita: es una brecha de dato, no un problema estructural.

No se hicieron llamadas a modelos; el contenido sigue siendo simulado.

## Medición y proyección

Mide los tokens de un lote pequeño antes de aumentar el volumen. Registra el
`tokens_entrada`, `tokens_salida`, `costo_usd` y `duracion_segundos` de cada fila
de `metricas/lotes.csv`. Con una corrida real autorizada, proyecta por proveedor:

```text
tokens por reporte = tokens medidos del lote / reportes del lote
proyección tokens = tokens por reporte × reportes pendientes
proyección costo = (tokens entrada × tarifa entrada
                  + tokens salida × tarifa salida) / 1 000 000
```

El valor observado con `claude-sim` o `deepseek-sim` no mide consumo ni tarifas de
un modelo real. Antes de cada lote real, usa `scripts/control_gasto.py` con el
límite aprobado y la proyección conservadora:

```sh
python scripts/control_gasto.py \
  --perfil claude \
  --limite-usd 80 \
  --tokens-entrada-estimados 0 \
  --max-salida-tokens 4000
```

Sustituye los tokens de ejemplo por la medición del lote. El control detiene la
llamada si el máximo estimado alcanzaría el 80% del límite. Si la proyección total
supera el saldo disponible, detén la corrida y consulta a la persona responsable
del presupuesto; no eleves el límite ni cambies tarifas por cuenta propia.

## Habilitación futura del modo real

No ejecutes `--modo real` hasta que Coordinación autorice el proveedor, se
verifiquen IDs/versiones y tarifas oficiales, exista un adaptador de proveedor
revisado y las claves se entreguen por el mecanismo seguro aprobado. En el estado
actual, el comando real falla antes de leer fuentes o claves y no hace llamadas de
red. No guardes claves en el repositorio ni en el estado de lotes.

El comando incremental previsto, una vez implementado y autorizado el adaptador,
es:

```sh
python scripts/ingesta.py \
  --modo real \
  --perfiles claude deepseek \
  --fuentes fuentes \
  --datos-privados datos_privados \
  --esquema esquema \
  --salida-raiz . \
  --registro-lotes metricas/lotes.csv \
  --estado-lotes metricas/estado_ingesta.json \
  --tarifas config/tarifas.json \
  --modelos config/modelos.json \
  --lote 10
```

No lo ejecutes todavía: aunque `modo_real_habilitado` continúe en `false`, el
código actual no tiene adaptador de proveedor y no registra consumo real. Tras
la autorización y la integración del adaptador, conserva exactamente las rutas
de estado y registro para reanudar sin duplicar lotes. Confirma los tokens
estimados y el límite aprobado antes de cada perfil; por ejemplo:

```sh
python scripts/control_gasto.py \
  --perfil claude \
  --limite-usd 80 \
  --tokens-entrada-estimados 2500 \
  --max-salida-tokens 4000
```

El límite de USD 80 y los tokens del ejemplo no son una autorización ni valores
verificados. Sustitúyelos únicamente por el límite aprobado y la proyección
conservadora del lote. Repite el control para `deepseek`. `control_gasto.py`
lee el acumulado `modo=real` del CSV y hace el preflight; el registro de tokens,
costo y tiempo reales dependerá del adaptador autorizado que aún falta.

La carpeta `pruebas/datos_esquema/fichas_sinteticas/` contiene diez fixtures
sintéticos mínimos; sirve para pruebas de esquema, no acredita una wiki real ni
los criterios de T07.

## Proyección piloto 2026-12-07

Se procesaron las diez fichas sintéticas existentes en
`pruebas/datos_esquema/fichas_sinteticas/`, un lote por perfil, en directorios
temporales. La repetición omitió ambos lotes completados. Los tokens son
estimados por caracteres/4 y los costos usan las tarifas de ejemplo, no llamadas
de modelo.

| Perfil | Reportes | Tokens entrada | Tokens salida | Costo simulado | Tiempo | Proyección costo / 706 |
|---|---:|---:|---:|---:|---:|---:|
| `claude-sim` | 10 | 2,242 | 2,536 | USD 0.04476600 | 0.031120 s | USD 3.160480 |
| `deepseek-sim` | 10 | 2,242 | 2,547 | USD 0.00169750 | 0.032750 s | USD 0.119844 |

`control_gasto.py` calculó esos máximos ilustrativos por lote, con gasto real
acumulado cero. Las proyecciones lineales quedan por debajo de los topes
configurados de USD 80 y USD 15, pero no son precios reales ni confirman el saldo
disponible. No iniciar la corrida real hasta confirmar tarifas autorizadas y
saldo con la coordinación responsable.
