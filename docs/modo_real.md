# Cómo desbloquear y ejecutar el modo real

Esta guía no contiene claves ni tarifas oficiales. El modo real permanece bloqueado.

## Variables necesarias

Copie `.env.example` a `.env` y complete solo localmente:

- `ANTHROPIC_API_KEY`
- `DEEPSEEK_API_KEY`
- `MODELO_CLAUDE`
- `MODELO_DEEPSEEK`
- `LIMITE_CLAUDE_USD=25`
- `LIMITE_DEEPSEEK_USD=10`
- `MATRIX_MODO=real`

No confirme `.env`, no lo imprima y no lo envíe a un modelo.

## Antes de ejecutar

Coordinación debe autorizar las claves, verificar las páginas oficiales de tarifas y
anotar la versión exacta que devuelve cada proveedor. Esa versión debe quedar en
`metricas/lotes.csv` como `modelo`, sin abreviar ni tomarla de nombres comerciales.

## Límites y parada

- El presupuesto máximo es USD 25 para Claude.
- El presupuesto máximo es USD 10 para DeepSeek.
- El script debe detenerse antes de cruzar el 80% de cada límite.
- Al llegar a 80%, Coordinación debe recibir un aviso y autorizar continuar.
- Cada lote debe registrar modelo exacto, entrada, salida, costo, tiempo, archivos y errores.

No se debe activar el modo real hasta disponer de datos reales, claves, versiones,
tarifas oficiales y autorización de Coordinación.
