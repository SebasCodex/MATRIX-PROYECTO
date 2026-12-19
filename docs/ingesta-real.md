# Ingesta MATRIX con Gemini

La ingesta conserva el flujo de anonimización, validación de fuentes, lotes, registro de métricas y generación de wiki. El proveedor configurado es Google Gemini.

## Ejecución simulada

```powershell
python scripts/ingesta.py --modo simulado --perfiles gemini --lote 10 --max-reportes 5
```

La ejecución simulada no realiza llamadas a Internet ni requiere clave. Genera `wiki-gemini/`, marca los resultados como `gemini-sim` y registra los lotes en `metricas/lotes.csv`.

## Verificación de wiki

```powershell
python scripts/verificar_wiki.py --wiki wiki-gemini --fuentes pruebas/datos_sinteticos/fuentes
python scripts/verificar_obsidian.py --wiki wiki-gemini
```

## Cliente Gemini

```powershell
python scripts/modelos.py --perfil gemini --modo mock --prompt "Responde solamente: MATRIX OK"
python scripts/fichas_modelo.py --fuentes pruebas/datos_sinteticos/fuentes --salida pruebas/salidas_gemini_mock --perfil gemini --modo mock --max-reportes 5
```

El modo real permanece bloqueado en `config/modelos.json`. Para habilitarlo se requiere clave local `GEMINI_API_KEY`, modelo autorizado, tarifas oficiales verificadas, anonimización aprobada y autorización de Coordinación. No se deben inventar ni reutilizar tarifas antiguas de otros proveedores.
