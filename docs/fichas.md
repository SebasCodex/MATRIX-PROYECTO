# Generación de fichas técnicas MATRIX
## Objetivo
Generar una ficha técnica individual por cada reporte, conservando la información respaldada por su fuente y evitando inventar datos.

## Funcionamiento
El procesamiento se realiza mediante `scripts/fichas.py`.
El script:
- Lee reportes Markdown.
- Identifica y normaliza sus campos.
- Obtiene el origen desde el encabezado YAML.
- Genera una ficha individual en formato Markdown.
- Conserva evidencias asociadas al identificador del reporte.
- Registra métricas de procesamiento local.

## Campos de la ficha
Cada ficha contiene:
- `motivo_id`
- `causa_id`
- `acciones`
- `resultado`
- `repuestos_usados`
- `repuestos_recomendados`
- `pendiente`
- `tiempo_sitio`

También registra indicadores de calidad:
- `sin_causa`
- `sin_resultado`
- `procedimiento_vago`
Los campos sin información disponible se registran como `no registrado`.
Los códigos de motivo y causa se asignan desde `config/catalogos/` por coincidencia de variantes. Si el motivo no coincide, queda como `otro`; si la causa no coincide, queda como `no registrado`.
El resultado se clasifica solo con frases explícitas de la conclusión o del estado del equipo: `Resuelto`, `Parcial`, `No resuelto` o `No registrado`.

## Ejecución
Ejemplo con fuentes sintéticas:
```powershell
python scripts/fichas.py --fuentes pruebas/datos_sinteticos/fuentes --salida pruebas/salidas_fichas --perfil claude --metricas metricas/fichas.csv
```
Para limitar el procesamiento:
```powershell
python scripts/fichas.py --fuentes pruebas/datos_sinteticos/fuentes --salida pruebas/salidas_fichas --perfil claude --max-reportes 5
```

## Pruebas
Las pruebas unitarias se encuentran en `pruebas/test_fichas.py`.
Comprueban:
- Lectura de reportes y origen YAML.
- Tratamiento de campos vacíos.
- Clasificación conservadora de resultados.
- Asignación de motivo y causa desde catálogos.
- Cálculo de tiempo en sitio y marca de hora ambigua.
- Conservación de evidencias.
- Generación del documento Markdown.
- Evitar modificaciones innecesarias de archivos.

Ejecución:
```powershell
python -m unittest pruebas.test_fichas -v
```

## Modelo real y mock

`scripts/fichas.py` es determinista y no llama a proveedores. Para el piloto real se usa `scripts/fichas_modelo.py`, que sí habla con Claude o DeepSeek a través de `scripts/modelos.py`.

```powershell
# Prueba sin claves
python scripts/fichas_modelo.py --fuentes fuentes --salida fichas_mock --perfil claude --modo mock --max-reportes 5

# Ejecución real (requiere .env, modelo_id, tarifa y modo_real_habilitado)
python scripts/fichas_modelo.py --fuentes fuentes --salida fichas --perfil claude --modo real --limite-usd 80
```

El cliente exige `modo_real_habilitado: true`, `estado: verificado`, `modelo_id` y tarifas en `config/modelos.json`. Las claves se leen de `.env` o del entorno; nunca se imprimen.

## Métricas y limitaciones
Las métricas del script corresponden al procesamiento local. Los tokens son estimaciones basadas en caracteres divididos entre cuatro.
El costo se registra como `no_aplica_procesamiento_local`. Estas mediciones no representan llamadas ni tarifas reales de proveedores.
El parámetro `--perfil` de `fichas.py` identifica el perfil registrado, pero ese script no realiza llamadas a Claude ni DeepSeek. Las llamadas reales se hacen con `fichas_modelo.py` y el cliente `modelos.py`.
El tiempo de sitio se calcula con la diferencia entre hora de llegada y salida. Si alguna hora no indica AM/PM, el valor se marca como `[hora ambigua]`. Si falta una hora, queda como `no registrado`.

## Seguridad y estado
Las pruebas actuales utilizan exclusivamente reportes sintéticos.
El modo real continúa deshabilitado hasta completar las verificaciones de anonimización, autorización, identificadores de modelos y tarifas oficiales.
La implementación y las pruebas se prepararon con asistencia de IA y deben pasar por revisión técnica antes de utilizarse con información real.