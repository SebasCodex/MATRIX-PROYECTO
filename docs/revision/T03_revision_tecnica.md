# T03 — Revisión técnica del catálogo de motivos

## Alcance y estado

Este formulario se preparó a partir de la propuesta de `config/catalogos/motivos.json`.
Los 30 motivos y sus variantes son una propuesta inicial; `MOT-31` es la categoría
residual «otro». No se procesó el fixture P1 real ni existe aprobación técnica.

Complete una copia de este documento en
`datos_privados/recepcion_p2/revision_t03/`. No agregue texto de reportes reales a
esta copia versionada ni la suba al repositorio.

## Revisión de los 30 motivos

En «Decisión» indique conservar, corregir o retirar. Anote cambios concretos en
«Observaciones/corrección». Las expresiones siguientes son variantes propuestas, no
evidencia de frecuencia real.

| ID | Nombre propuesto | Definición propuesta | Variantes propuestas | Línea | Decisión | Observaciones/corrección |
|---|---|---|---|---|---|---|
| MOT-01 | franjas blancas | Franjas claras o blancas visibles en la impresión. | franja blanca; franjas blancas; líneas blancas; bandas blancas | DTF |  |  |
| MOT-02 | bandas horizontales | Bandas repetidas o banding a través de la impresión. | bandas horizontales; banding horizontal; rayas horizontales | universal |  |  |
| MOT-03 | inyectores obstruidos | Inyectores ausentes u obstruidos según el reporte. | inyectores obstruidos; inyectores tapados; faltan inyectores | universal |  |  |
| MOT-04 | cabezal seco | Cabezal descrito como seco o sin uso suficiente. | cabezal seco; cabezal reseco; cabezal sin tinta por desuso | universal |  |  |
| MOT-05 | damper o filtro gastado | Problema descrito en damper o filtro del circuito de tinta. | damper gastado; filtro gastado; dampers DX5 gastados | universal |  |  |
| MOT-06 | alimentación de tinta | Interrupción o irregularidad en la alimentación de tinta. | falla de alimentación de tinta; no llega tinta; flujo de tinta irregular | universal |  |  |
| MOT-07 | presión de tinta | Presión del sistema de tinta indicada como anormal. | presión de tinta baja; presión de tinta alta; problema de presión de tinta | universal |  |  |
| MOT-08 | goteo o fuga de tinta | Goteo o fuga de tinta descrito en el equipo. | goteo de tinta; fuga de tinta; tinta gotea | universal |  |  |
| MOT-09 | color inconsistente | El reporte describe variación o inconsistencia de color. | color inconsistente; variación de color; colores diferentes entre pasadas | universal |  |  |
| MOT-10 | perfil de color | Incidencia asociada a perfil o configuración de color. | perfil de color incorrecto; configuración del perfil de color; ajuste de color RIP | universal |  |  |
| MOT-11 | calibración bidireccional | Desajuste descrito en la calibración bidireccional. | calibración bidireccional; desajuste bidireccional; bidireccional fuera de registro | universal |  |  |
| MOT-12 | desalineación de impresión | Elementos impresos aparecen desalineados. | impresión desalineada; desalineación de impresión; registro de impresión desplazado | universal |  |  |
| MOT-13 | avance de material | Avance, arrastre o alimentación del material irregular. | avance de material irregular; material no avanza; arrastre de material | universal |  |  |
| MOT-14 | arrugas en material | Material de impresión presenta arrugas durante el trabajo. | material arrugado; arrugas en el material; sustrato con pliegues | universal |  |  |
| MOT-15 | curado de polvo DTF | Incidencia declarada en el curado o polimerizado del polvo DTF. | polvo DTF no cura; curado de polvo irregular; polimerizado DTF deficiente | DTF |  |  |
| MOT-16 | adherencia de transferencia DTF | Transferencia DTF con adherencia descrita como deficiente. | mala adherencia DTF; transferencia DTF se despega; adhesión de transfer DTF | DTF |  |  |
| MOT-17 | circulación de tinta blanca DTF | Incidencia en la circulación de tinta blanca de un equipo DTF. | tinta blanca no circula; circulación de blanco DTF; agitación de tinta blanca | DTF |  |  |
| MOT-18 | curado de tinta UV | Tinta UV descrita como no curada o con curado irregular. | tinta UV no cura; curado UV insuficiente; tinta UV queda húmeda | UV |  |  |
| MOT-19 | lámpara LED UV | Incidencia declarada en la lámpara LED UV. | lámpara LED UV falla; LED UV no enciende; luz UV intermitente | UV |  |  |
| MOT-20 | mesa de vacío UV | La mesa de vacío UV no sujeta el sustrato según lo reportado. | mesa de vacío no sujeta; vacío de mesa UV débil; mesa UV pierde vacío | UV |  |  |
| MOT-21 | secado de tinta ecosolvente | Secado descrito como lento o irregular en impresión ecosolvente. | tinta ecosolvente tarda en secar; secado ecosolvente irregular; impresión ecosolvente húmeda | Ecosolvente |  |  |
| MOT-22 | mantenimiento de tinta ecosolvente | Incidencia de mantenimiento de tinta en una línea ecosolvente. | mantenimiento de tinta ecosolvente; limpieza de tinta solvente; residuo de tinta ecosolvente | Ecosolvente |  |  |
| MOT-23 | impresión en blanco | El equipo entrega una impresión vacía o sin imagen. | impresión en blanco; no imprime imagen; sale la hoja en blanco | universal |  |  |
| MOT-24 | colisión del cabezal | El cabezal golpea o colisiona con el material o una superficie. | cabezal golpea el material; colisión de cabezal; cabezal choca al imprimir | universal |  |  |
| MOT-25 | ruido del carro | Ruido anormal reportado durante el desplazamiento del carro. | carro hace ruido; ruido en el carro de impresión; carro ruidoso | universal |  |  |
| MOT-26 | sensor de material | Sensor de material no detecta o detecta incorrectamente. | sensor de material no detecta; falla sensor de sustrato; sensor de papel incorrecto | universal |  |  |
| MOT-27 | comunicación con el equipo | El equipo pierde o no establece comunicación con el sistema de control. | equipo sin comunicación; se pierde conexión con impresora; error de comunicación | universal |  |  |
| MOT-28 | software o controlador | Incidencia atribuida en el reporte al software o controlador. | falla de controlador; error del software de impresión; problema con el RIP | universal |  |  |
| MOT-29 | alimentación eléctrica | Incidencia declarada en alimentación eléctrica del equipo o local. | falla eléctrica; equipo sin energía; alimentación eléctrica irregular | universal |  |  |
| MOT-30 | mantenimiento preventivo | Solicitud de mantenimiento preventivo sin otra falla especificada. | mantenimiento preventivo; servicio preventivo de impresora; revisión preventiva | universal |  |  |

### Regla de clasificación propuesta

El clasificador intenta, en orden, variante normalizada exacta, reglas declarativas
y similitud difusa (`umbral_similitud`: 0.86); el desempate es determinista por ID.
Si no hay asignación, conserva el texto bajo `MOT-31` («otro»). Revisar si cada regla
es técnicamente correcta y si el orden/umbral es apropiado; no cambiarlos para forzar
un porcentaje de cobertura.

| ID | Regla declarativa actual |
|---|---|
| MOT-01 | Contiene «franja» y «blanca». |
| MOT-02 | Contiene «banding» o «bandas». |
| MOT-03 | Contiene «inyector» o «boquilla». |
| MOT-05 | Contiene «damper» o «filtro». |
| MOT-09 | Contiene «color» e «inconsistente». |
| MOT-11 | Contiene «bidireccional» y «calibración». |
| MOT-13 | Contiene «avance» y «material». |
| MOT-17 | Contiene «tinta», «blanca» y «circula». |
| MOT-18 | Contiene «tinta», «UV» y «cura». |
| MOT-27 | Contiene «comunicación» o «conexión». |

## Revisión de casos clasificados como «otro»

Se observó 40 % (4 de 10) en el fixture **sintético** disponible. No es una medición
real ni demuestra el criterio de aceptación de ≤ 5 %. Para la revisión real, copie esta
plantilla a `datos_privados/recepcion_p2/revision_t03/` y complete hasta 50 filas allí.
Incluya texto fuente únicamente en esa copia privada; no lo pegue en este archivo ni lo
suba al repositorio. Si hay menos de 50 casos, deje las filas restantes vacías.

| N.º | Código de reporte (solo copia privada) | Texto del motivo (solo copia privada) | ID sugerido | ID corregido | Observaciones |
|---:|---|---|---|---|---|
| 01 |  |  |  |  |  |
| 02 |  |  |  |  |  |
| 03 |  |  |  |  |  |
| 04 |  |  |  |  |  |
| 05 |  |  |  |  |  |
| 06 |  |  |  |  |  |
| 07 |  |  |  |  |  |
| 08 |  |  |  |  |  |
| 09 |  |  |  |  |  |
| 10 |  |  |  |  |  |
| 11 |  |  |  |  |  |
| 12 |  |  |  |  |  |
| 13 |  |  |  |  |  |
| 14 |  |  |  |  |  |
| 15 |  |  |  |  |  |
| 16 |  |  |  |  |  |
| 17 |  |  |  |  |  |
| 18 |  |  |  |  |  |
| 19 |  |  |  |  |  |
| 20 |  |  |  |  |  |
| 21 |  |  |  |  |  |
| 22 |  |  |  |  |  |
| 23 |  |  |  |  |  |
| 24 |  |  |  |  |  |
| 25 |  |  |  |  |  |
| 26 |  |  |  |  |  |
| 27 |  |  |  |  |  |
| 28 |  |  |  |  |  |
| 29 |  |  |  |  |  |
| 30 |  |  |  |  |  |
| 31 |  |  |  |  |  |
| 32 |  |  |  |  |  |
| 33 |  |  |  |  |  |
| 34 |  |  |  |  |  |
| 35 |  |  |  |  |  |
| 36 |  |  |  |  |  |
| 37 |  |  |  |  |  |
| 38 |  |  |  |  |  |
| 39 |  |  |  |  |  |
| 40 |  |  |  |  |  |
| 41 |  |  |  |  |  |
| 42 |  |  |  |  |  |
| 43 |  |  |  |  |  |
| 44 |  |  |  |  |  |
| 45 |  |  |  |  |  |
| 46 |  |  |  |  |  |
| 47 |  |  |  |  |  |
| 48 |  |  |  |  |  |
| 49 |  |  |  |  |  |
| 50 |  |  |  |  |  |

## Resultado de la revisión

- Revisor técnico / área: ____________________
- Fecha: ____________________
- Resultado: pendiente / conservar / corregir (marcar uno)
- Observaciones adicionales: ______________________________________________
- Aprobación técnica: pendiente
