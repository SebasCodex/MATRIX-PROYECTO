## Desviaciones

- Por restricción de costos se utilizó únicamente el proveedor Gemini; no se usaron Claude ni DeepSeek.
- La prueba inicial real de Gemini no obtuvo una respuesta utilizable: terminó en timeout después de los reintentos con backoff configurados.
- No se ejecutó el piloto de 10 reportes ni una corrida masiva real. La wiki entregada fue generada localmente en modo simulado determinista.
- No se registró costo real de API ni se mostraron datos facturables al usuario.
- El modelo configurado `gemini-3.8-flash` no aparece en la documentación oficial vigente consultada; se sustituyó de forma segura por `gemini-helium`, pendiente de verificación humana de tarifa y habilitación real.
- Las variantes T03 se ampliaron con mapeos exactos locales; los casos ambiguos permanecen en `MOT-31/otro` cuando no existe evidencia suficiente para asignarlos.
- La verificación de anonimización informó 392 coincidencias potenciales y requiere revisión humana antes de aprobar la publicación.
- Excepción aprobada y confirmada del verificador: se excluyen 248 coincidencias de máquina correspondientes a códigos, modelos o series técnicas confirmadas. No se excluyen nombres personales, teléfonos, correos ni contactos.
- En la cobertura de indicadores, confirmación manual: `sin_linea: 207`, `sin_tiempo: 1109` y `fecha_invalida: 8`. Estos huecos son información incompleta del dato fuente, no valores inferidos.
- Estado Gemini: la corrida real sigue pendiente de aprobación humana y de presupuesto confirmado. No se ejecutó ningún piloto real ni una corrida masiva. Claude y DeepSeek siguen descartados por costo.
- El borrador no contiene datos privados, nombres reales, teléfonos completos, direcciones, correos ni otros PII; toda referencia personal se mantiene fuera del repositorio público.
