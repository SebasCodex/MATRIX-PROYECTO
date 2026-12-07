# Recepción local de materiales P2

## Privacidad

Las carpetas de recepción se crearon localmente bajo `datos_privados/recepcion_p2/`
y están excluidas de Git por la regla `datos_privados/`. No se inspeccionó ni procesó
su contenido. No copie datos reales en `pruebas/`, `docs/` ni otros directorios
versionados. No suba reportes, resultados privados, nombres de clientes, teléfonos,
direcciones, firmas ni credenciales.

Antes de usar cualquier material real, obtenga autorización y confirme que la
anonimización y el almacenamiento local cumplen las reglas del proyecto. La
recepción de un archivo no equivale a autorización para procesarlo.

## Material pendiente y ubicación exacta

| Material requerido | Ubicación local | Formato/contenido esperado | Situación |
|---|---|---|---|
| Fixture P1 para validar T03 | `datos_privados/recepcion_p2/fixture_p1/` | Fixture exportado o preparado por el responsable de datos; mantener original local y no subir | Pendiente |
| Diez fichas T05 para revalidar T06 | `datos_privados/recepcion_p2/fichas_t05/` | Diez archivos de ficha, idealmente anonimizados, con IDs/citas consistentes | Pendiente |
| Variantes anonimizadas de técnicos | `datos_privados/recepcion_p2/tecnicos/` | Códigos `TEC-xx` y variantes ya anonimizadas; no depositar nombres reales en catálogos versionados | Pendiente |
| Variantes reales de equipos | `datos_privados/recepcion_p2/equipos/` | Modelos/variantes por línea, cantidad de cabezales y ancho; eliminar datos personales asociados | Pendiente |
| Revisión de causas | `datos_privados/recepcion_p2/revision_causas/` | Copia completada de la tabla de revisión T04 | Pendiente |
| Revisión de repuestos | `datos_privados/recepcion_p2/revision_repuestos/` | Copia completada de la tabla de revisión T04 | Pendiente |
| Revisión del catálogo y hasta 50 casos «otro» | `datos_privados/recepcion_p2/revision_t03/` | Copia completada de T03; cualquier texto fuente permanece solo en esta carpeta privada | Pendiente |

## Estructura creada

```text
datos_privados/
└── recepcion_p2/
    ├── equipos/
    ├── fichas_t05/
    ├── fixture_p1/
    ├── revision_causas/
    ├── revision_repuestos/
    ├── revision_t03/
    └── tecnicos/
```

No se crearon archivos de datos ni se copiaron materiales. Las revisiones en
`docs/revision/` son plantillas vacías; las copias completadas deben permanecer
locales.

## Secuencia de validación al recibir materiales

1. Confirmar autorización, procedencia y tratamiento permitido de cada material.
2. Verificar localmente el fixture P1 sin compartir su contenido; ejecutar T03 y medir
   la proporción real de «otro» sin ajustar reglas para alcanzar un umbral.
3. Revisar los motivos y las asignaciones con el técnico, hasta 50 casos si hay
   suficientes.
4. Completar la revisión de causas, equipos, técnicos y repuestos; incorporar al
   repositorio únicamente catálogos aprobados y anonimizados.
5. Revalidar el esquema con las diez fichas T05 reales autorizadas y revisar los
   umbrales con el técnico.
6. Guardar evidencia privada solo en las carpetas ignoradas; publicar únicamente
   conclusiones agregadas permitidas y nunca material fuente.
