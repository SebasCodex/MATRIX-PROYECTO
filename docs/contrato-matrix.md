# Contrato MATRIX v1 con RP-TECH

**Versión:** 1.0 (borrador para acuerdo)
**Estado:** pendiente de aprobación de RP-TECH y Coordinación
**Fecha:** 2026-12-07

## 1. Alcance

RP-TECH sigue siendo la fuente de verdad del reporte de servicio. MATRIX recibe un evento cuando el reporte se cierra, guarda una copia local y actualiza sus catálogos, fichas e indicadores. MATRIX no modifica el reporte original.

## 2. Tablas de catálogo

### 2.1 Motivos

| ID | Nombre | Línea |
|---|---|---|
| MOT-01 | franjas blancas | DTF |
| MOT-02 | bandas horizontales | universal |
| MOT-03 | inyectores obstruidos | universal |
| MOT-04 | cabezal seco | universal |
| MOT-05 | damper o filtro gastado | universal |
| MOT-06 | alimentación de tinta | universal |
| MOT-07 | presión de tinta | universal |
| MOT-08 | goteo o fuga de tinta | universal |
| MOT-09 | color inconsistente | universal |
| MOT-10 | perfil de color | universal |
| MOT-11 | calibración bidireccional | universal |
| MOT-12 | desalineación de impresión | universal |
| MOT-13 | avance de material | universal |
| MOT-14 | arrugas en material | universal |
| MOT-15 | curado de polvo DTF | DTF |
| MOT-16 | adherencia de transferencia DTF | DTF |
| MOT-17 | circulación de tinta blanca DTF | DTF |
| MOT-18 | curado de tinta UV | UV |
| MOT-19 | lámpara LED UV | UV |
| MOT-20 | mesa de vacío UV | UV |
| MOT-21 | secado de tinta ecosolvente | Ecosolvente |
| MOT-22 | mantenimiento de tinta ecosolvente | Ecosolvente |
| MOT-23 | impresión en blanco | universal |
| MOT-24 | colisión del cabezal | universal |
| MOT-25 | ruido del carro | universal |
| MOT-26 | sensor de material | universal |
| MOT-27 | comunicación con el equipo | universal |
| MOT-28 | software o controlador | universal |
| MOT-29 | alimentación eléctrica | universal |
| MOT-30 | mantenimiento preventivo | universal |
| MOT-31 | otro | — |
| MOT-32 | calibración | universal |
| MOT-33 | descalibración | universal |
| MOT-34 | mantenimiento | universal |
| MOT-35 | instalación | universal |
| MOT-36 | inspección o revisión | universal |
| MOT-37 | capacitación | universal |
| MOT-38 | lavado de línea | universal |
| MOT-39 | cambio de cabezal | universal |
| MOT-40 | cambio de dampers | universal |
| MOT-41 | cambio de repuesto | universal |
| MOT-42 | tapado de cabezal | universal |
| MOT-43 | secado de tinta | universal |
| MOT-44 | falla de impresión | universal |
| MOT-45 | calidad de impresión | universal |
| MOT-46 | contaminación de tinta | universal |
| MOT-47 | lámpara o curado | universal |
| MOT-48 | máquina inoperativa | universal |
| MOT-49 | error electrónico | universal |
| MOT-50 | cambio de tinta | universal |
| MOT-51 | ajuste de equipo | universal |
| MOT-52 | limpieza | universal |
| MOT-53 | reparación | universal |
| MOT-54 | prueba o test | universal |

La tabla completa con definiciones y variantes está en `config/catalogos/motivos.json` (versión 1.1.0).

### 2.2 Causas

| ID | Nombre |
|---|---|
| CAU-01 | Cabezal seco por falta de uso |
| CAU-02 | Damper o filtro gastado |
| CAU-03 | Tinta de terceros |
| CAU-04 | Falla eléctrica del local |
| CAU-05 | Manipulación del operador |
| CAU-06 | Desgaste normal |
| CAU-07 | Falla de fábrica |
| CAU-08 | No se determinó |

### 2.3 Repuestos

| ID | Nombre | Tipo |
|---|---|---|
| REP-01 | Damper genérico | consumible |
| REP-02 | Damper DX5 | consumible |
| REP-03 | Tinta UV | consumible |
| REP-04 | Cabezal de impresión | no consumible |

## 3. Relación motivo → causas probables → repuestos sugeridos

Propuesta inicial; RP-TECH y el técnico deben validarla antes de usarla en producción.

| Motivos | Causas probables | Repuestos sugeridos |
|---|---|---|
| MOT-01, MOT-03, MOT-04, MOT-23, MOT-42, MOT-43 | CAU-01, CAU-03 | REP-04, REP-01 |
| MOT-02, MOT-05, MOT-06, MOT-07, MOT-08, MOT-22, MOT-30, MOT-40 | CAU-02, CAU-03 | REP-01, REP-02 |
| MOT-09, MOT-10, MOT-16, MOT-21, MOT-45, MOT-46, MOT-50 | CAU-03, CAU-05 | REP-03 |
| MOT-15, MOT-18, MOT-19, MOT-47 | CAU-04, CAU-06 | — |
| MOT-24, MOT-26, MOT-27, MOT-28, MOT-29, MOT-48, MOT-49 | CAU-04, CAU-05 | REP-04 |
| MOT-32, MOT-33, MOT-34, MOT-35, MOT-36, MOT-37, MOT-38, MOT-51, MOT-52, MOT-53, MOT-54 | CAU-08 | — |

## 4. Tabla de fichas

| Campo | Tipo | Obligatorio | Origen |
|---|---|---|---|
| `reporte_id` | texto | sí | RP-TECH |
| `origen` | texto | sí | MATRIX |
| `motivo_id` | texto | sí | catálogo |
| `causa_id` | texto | sí | catálogo o `CAU-08` |
| `acciones` | texto | no | reporte |
| `resultado` | enum | sí | reporte (`Resuelto`, `Parcial`, `No resuelto`, `No registrado`) |
| `repuestos_usados` | texto | no | reporte |
| `repuestos_recomendados` | texto | no | reporte |
| `pendiente` | texto | no | reporte |
| `tiempo_sitio` | texto | no | cálculo |
| `calidad.sin_causa` | booleano | sí | cálculo |
| `calidad.sin_resultado` | booleano | sí | cálculo |
| `calidad.procedimiento_vago` | booleano | sí | cálculo |
| `evidencias` | objeto | sí | reporte |

## 5. Tarifario base

- **Mano de obra:** USD 40 por hora o fracción.
- **IGV:** 18 %.
- **Redondeo:** 2 h 01 min se cobra como 3 horas.
- **Repuestos y traslado:** se liquidan aparte, según RP-TECH.
- **Garantía:** mano de obra en cero cuando aplica garantía de equipo o de insumos.
- El tarifario es una propuesta y requiere aprobación de Coordinación.

## 6. Evento de ingesta

RP-TECH envía un evento cuando el reporte pasa a cerrado:

```json
{
  "evento": "reporte_cerrado",
  "version": "1.0",
  "reporte_id": "R-000001",
  "fecha": "2026-12-07",
  "cliente_id": "CLI-0001",
  "tecnico_id": "TEC-01",
  "equipo_id": "EQ-0001-01",
  "motivo_id": "MOT-34",
  "causa_id": "CAU-08",
  "resultado": "Resuelto",
  "repuestos_usados": [],
  "repuestos_recomendados": [],
  "pendiente": "",
  "hora_llegada": "08:00",
  "hora_salida": "10:22",
  "estado": "cerrado"
}
```

Reglas:

1. `reporte_id` es la clave idempotente. Un evento repetido no crea otra ficha.
2. Si falta un campo obligatorio, el evento se rechaza y se registra el error.
3. Los campos opcionales ausentes se guardan como `no registrado`; no se inventan.
4. Los nombres reales no se envían a MATRIX; se usan códigos `CLI-*`, `TEC-*`, `EQ-*`.
5. La tabla de códigos queda solo en la máquina de MATRIX.
6. MATRIX responde con `aceptado`, `duplicado` o `rechazado` y el motivo.

## 7. Entrada de la wiki

El caso cerrado se consulta desde MATRIX por `reporte_id`, motivo y máquina. La wiki muestra el nivel `registrado` o `frecuente`; solo `estándar` se usa en capacitación.

## 8. Aprobaciones

| Parte | Responsable | Estado |
|---|---|---|
| Catálogos y relación motivo/causa/repuesto | Coordinación + técnico | Pendiente |
| Contrato y evento de ingesta | RP-TECH | Pendiente |
| Carga en proyecto de pruebas RP-TECH | RP-TECH | Pendiente |
| Tarifario base | Coordinación | Pendiente |

## 9. Fuera de alcance de v1

- Facturación automática.
- Confirmación de servicio por WhatsApp.
- Liquidación de repuestos y traslados.
- Roles y permisos de precios.
- Plan preventivo automático.

Estas funciones quedan para una versión posterior.
