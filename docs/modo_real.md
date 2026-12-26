# Modo real de Google Gemini

El modo real está habilitado por autorización de Coordinación desde el 22-12-2026, con el modelo y las tarifas oficiales verificadas.

## Configuración local

1. Copie `.env.example` como `.env`.
2. Añada localmente su clave principal: `GEMINI_API_KEY=...`. Puede configurar hasta dos respaldos con `GEMINI_API_KEY_2` y `GEMINI_API_KEY_3`, o una lista separada por comas en `GEMINI_API_KEYS`.
3. No comparta ni versiona `.env`.
4. Revise `config/modelos.json` y `config/tarifas.json` con los datos oficiales vigentes y autorizados.

## Condiciones para habilitarlo

- Fuentes anonimizadas y verificación de privacidad satisfactoria.
- Clave válida de Google AI Studio o del proyecto autorizado.
- Identificador de modelo disponible para la cuenta.
- Tarifas oficiales verificadas para ese modelo.
- Límite de gasto aprobado por Coordinación.
- `estado` del proveedor en `verificado` y `modo_real_habilitado` en `true`, únicamente después de cumplir los puntos anteriores.

La configuración incluida usa `gemini-3.5-flash-lite`, mantiene un límite presupuestario de USD 80 y aplica el límite de seguridad del 80% en los lotes reales.

## Prueba simulada

```powershell
python scripts/modelos.py --perfil gemini --modo mock --prompt "Responde solamente: MATRIX OK"
python scripts/fichas_modelo.py --fuentes pruebas/datos_sinteticos/fuentes --salida pruebas/salidas_gemini_mock --perfil gemini --modo mock --max-reportes 5
```

La API REST utilizada es `generateContent` de Gemini. El cliente envía una clave disponible mediante la cabecera `x-goog-api-key` y cambia a la siguiente ante `401`, `403` o `429`; incorpora la instrucción de sistema cuando existe y registra los tokens informados por `usageMetadata`.
