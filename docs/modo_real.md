# Modo real de Google Gemini

El modo real permanece bloqueado por seguridad hasta que Coordinación autorice su uso y se verifiquen el modelo, las tarifas y la anonimización.

## Configuración local

1. Copie `.env.example` como `.env`.
2. Añada localmente su clave: `GEMINI_API_KEY=...`.
3. No comparta ni versiona `.env`.
4. Revise `config/modelos.json` y `config/tarifas.json` con los datos oficiales vigentes y autorizados.

## Condiciones para habilitarlo

- Fuentes anonimizadas y verificación de privacidad satisfactoria.
- Clave válida de Google AI Studio o del proyecto autorizado.
- Identificador de modelo disponible para la cuenta.
- Tarifas oficiales verificadas para ese modelo.
- Límite de gasto aprobado por Coordinación.
- `estado` del proveedor en `verificado` y `modo_real_habilitado` en `true`, únicamente después de cumplir los puntos anteriores.

La configuración incluida en este repositorio deja `modo_real_habilitado: false` y las tarifas en `null`. Por tanto, el proyecto no hará llamadas facturables por accidente.

## Prueba simulada

```powershell
python scripts/modelos.py --perfil gemini --modo mock --prompt "Responde solamente: MATRIX OK"
python scripts/fichas_modelo.py --fuentes pruebas/datos_sinteticos/fuentes --salida pruebas/salidas_gemini_mock --perfil gemini --modo mock --max-reportes 5
```

La API REST utilizada es `generateContent` de Gemini. El cliente envía `GEMINI_API_KEY` mediante la cabecera `x-goog-api-key`, incorpora la instrucción de sistema cuando existe y registra los tokens informados por `usageMetadata`.
