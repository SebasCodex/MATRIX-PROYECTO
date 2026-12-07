# Guía de diagnóstico por línea

> Nivel: **frecuente**. Cada afirmación sale de fichas reales anonimizadas y se cita con su reporte.
> Las páginas pasan a nivel **estándar** solo después de la validación de Héctor.

## Método

- Los síntomas y las frecuencias se calculan desde las fichas y sus motivos.
- Las causas se toman de la ficha o de una mención explícita en la conclusión; si no hay evidencia, quedan como `no registrado`.
- Los pasos se separan por resultado: `Resuelto` y `No resuelto`.
- Ningún número se escribe a mano: se regenera con `scripts/guia_lineas.py`.

Reportes fuera de la guía: sin_linea=96.

## Ecosolvente

Casos en la línea: **22**.

### Síntomas más frecuentes

- **mantenimiento**: 4 caso(s). [R-000904], [R-001224], [R-001268], [R-001850]
- **falla de impresión**: 4 caso(s). [R-000941], [R-001251], [R-001252], [R-001901]
- **cambio de repuesto**: 2 caso(s). [R-001407], [R-001880]
- **Sin motivo registrado**: 2 caso(s). [R-001235], [R-001542]
- **damper o filtro gastado**: 1 caso(s). [R-001586]

### Causas ordenadas por frecuencia

- **CAU-03**: 1 caso(s). [R-000018]

### Pasos que funcionaron

- Se cambio de puerto usb 3 y se reviso el servomotor, viendo que al cambiar de puerto la impresion fluye con normalidad, dejando todo operativo. (1 caso(s)). [R-001901]
- Se cambio el cabezal y los dampers y se realizo prueba de impresion corroborando el correcto funcionamiento (1 caso(s)). [R-000224]
- Se desarmo partes de la placa, ventiladores y subcionadores de la maquina para limpiarlos correctamente ademas se retiraron de ambas maquinas las lineas de tinta y se pusieron nuevas un total de 7 Metros para ambas maquinas, se cambiaron las tintas nuevas ademas de ponerles 8 filtros en ambas maquinas y un total de 32 dampers y se cambio las mangueras que van de los caps al motor de limpieza, despues se les hizo su Filling para llenar los dampers con tinta y se saco su test para verificar que todo este bien :) (1 caso(s)). [R-000904]
- Se detecto la maquina inoperativa y se hizo el primer descarte del informe anterior, al querer finalizar los procesos, se vio otro problema de test, se vio la parte de las entradas del flex con polvo, se limpio y se dejo probando con 2 cabezales, dando con una impresión limpia y operativa (1 caso(s)). [R-001252]
- Se detecto una falla en la impresion (error electronico), se descarto sus variante en componente llegando a la conclusion de placa de impresion malograda, se cambio el cabezal que provoco el cruce por el nuevo, dejando el slack 1 inactivo. (1 caso(s)). [R-001235]

### Pasos que no funcionaron

- Al comenzar se encontro la maquina inoperativa, se prendio y mando limpieza y el test, lo cual dio un error electronico. Se procedio a descartar el cabezal que daba el error y resulto ser el # 2, el cabezal # 1 se encuentra en buen estado permitiendo test y impresión. (1 caso(s)). [R-001251]

### Repuestos

No registrado.

## Sublimación

Casos en la línea: **189**.

### Síntomas más frecuentes

- **falla de impresión**: 25 caso(s). [R-000050], [R-000151], [R-000158], [R-000208], [R-000220], [R-000461], [R-000504], [R-000569], [R-000585], [R-000586], [R-000594], [R-000667], [R-000673], [R-000896], [R-000899], [R-000907], [R-000935], [R-001228], [R-001362], [R-001502], [R-001517], [R-001722], [R-001755], [R-001858], [R-001924]
- **Sin motivo registrado**: 19 caso(s). [R-000002], [R-000074], [R-000163], [R-000168], [R-000277], [R-000454], [R-000809], [R-000947], [R-001129], [R-001171], [R-001213], [R-001386], [R-001388], [R-001403], [R-001450], [R-001488], [R-001498], [R-001954], [R-001993]
- **mantenimiento**: 17 caso(s). [R-000001], [R-000204], [R-000281], [R-000661], [R-000722], [R-000881], [R-000936], [R-001048], [R-001116], [R-001137], [R-001147], [R-001170], [R-001270], [R-001379], [R-001740], [R-001860], [R-001884]
- **instalación**: 15 caso(s). [R-000067], [R-000082], [R-000206], [R-000211], [R-000278], [R-000305], [R-000326], [R-000438], [R-000523], [R-000902], [R-001027], [R-001260], [R-001770], [R-001805], [R-001807]
- **cambio de repuesto**: 14 caso(s). [R-000138], [R-000169], [R-000318], [R-000340], [R-000537], [R-000613], [R-000748], [R-000879], [R-001389], [R-001516], [R-001717], [R-001745], [R-001841], [R-001982]

### Causas ordenadas por frecuencia

- **CAU-02**: 15 caso(s). [R-000126], [R-000160], [R-000438], [R-000481], [R-000661], [R-001021], [R-001147], [R-001263], [R-001395], [R-001494], [R-001502], [R-001517], [R-001565], [R-001671], [R-001982]
- **CAU-04**: 4 caso(s). [R-000001], [R-000051], [R-001260], [R-001514]
- **CAU-06**: 3 caso(s). [R-000227], [R-000313], [R-000318]
- **CAU-05**: 2 caso(s). [R-000909], [R-001403]
- **CAU-07**: 2 caso(s). [R-001551], [R-001847]

### Pasos que funcionaron

- - Instalación de cabezales (02) I3200. (1 caso(s)). [R-000067]
- - Se vio la descalibración, se calibró 1x1 - Se vio led rojo, por lo cual tener precaución con la parte eléctrica. - Se limpió encoder => Observación con el sensor - Máquina operativa, pero se necesita el mantenimiento. (1 caso(s)). [R-000515]
- El equipo presenta problemas de obstrucción de cabezales (1 caso(s)). [R-001289]
- El problema que presenta era tema de limpieza, se pudo corregir pero tambien el cabezal tiene nozzles tapados (provablemente roze con el material) (1 caso(s)). [R-000586]
- Revision de la barra de secado. (1 caso(s)). [R-001129]

### Pasos que no funcionaron

- 1° Máquina. Tiene un problema de voltaje al momento de imprimir. Se tiene que volver a revisar. Mejoró, pero se ve sombreado aun. (1 caso(s)). [R-000001]
- Equipo presenta problemas de limpieza de cabezal (1 caso(s)). [R-001646]
- Se cambio el cabezal Nº 2 debido a un cruze por desgaste (1 caso(s)). [R-000227]
- Se cambio la fuente de poder, ya que la que tenia puesto tenia un defecto electronico. Quedo todo okey (1 caso(s)). [R-000340]
- Se cambio placa por error de impresión con el voltage y daba el mismo error. Se volvio a su placa antigua y se subio el voltage de entrada que estaba en 44.1 a 42.7 (1 caso(s)). [R-000138]

### Repuestos

No registrado.

## Láser

Casos en la línea: **53**.

### Síntomas más frecuentes

- **descalibración**: 12 caso(s). [R-000131], [R-000608], [R-001058], [R-001200], [R-001236], [R-001239], [R-001243], [R-001323], [R-001654], [R-001697], [R-001719], [R-001887]
- **calibración**: 10 caso(s). [R-000057], [R-000119], [R-000284], [R-000615], [R-000789], [R-000840], [R-001202], [R-001326], [R-001549], [R-001888]
- **instalación**: 9 caso(s). [R-000373], [R-000526], [R-000786], [R-000787], [R-000791], [R-000843], [R-000934], [R-000950], [R-001245]
- **lámpara o curado**: 6 caso(s). [R-000638], [R-001032], [R-001244], [R-001342], [R-001657], [R-001686]
- **mantenimiento**: 3 caso(s). [R-000296], [R-000533], [R-001851]

### Causas ordenadas por frecuencia

- **CAU-04**: 3 caso(s). [R-000258], [R-001085], [R-001239]
- **CAU-06**: 1 caso(s). [R-001244]

### Pasos que funcionaron

- Revisión (1 caso(s)). [R-001651]
- Se calibro los ocho espejos de ambos brazos y se limpiaron con isopropilico lo mejor que se pudo, se observo las piezas dañadas y se le dio una segunda vida util calibrando el laser en todo su recorrido. (1 caso(s)). [R-001887]
- Se Cambio el lente del brazo 2 y se Calibro los puntos Correctamente. y se limpio los espejos sucios. (1 caso(s)). [R-001342]
- Se concluyó la instalación de la láser con la capacitación del uso del software de la cámara y sacando muestras de corte. (1 caso(s)). [R-000791]
- Se continuo la instalación de la laser continuando con Calibrar la camara con los brazos y la capacitación de los programas con y sin camara. (1 caso(s)). [R-000373]

### Pasos que no funcionaron

- Se comenzo colocando los tubos laser y calibrando los espejos se calibro los espejos de los dos brazos y se sacaron pruebas de corte. (1 caso(s)). [R-000786]
- Se desarmo la maquina en los sectores de las placas y los caps, Se le CLI-0126 la tapa a la maquina y se continuo con la limpieza. Se lubricaron las reles y los rodajes. (1 caso(s)). [R-000533]
- Se encontro que el cable del chiler estaba haciendo falso contacto. Se conecto y aseguro el cable para evitar que siga dando el fallo. (1 caso(s)). [R-000638]
- Se inicio desarmando las tapas de la laser, sacando los soportes del panel y el panel también, se limpie el puntero laser, los espejos, el tubo de la laser y el almacenamiento de residuos, se limpio sus tarjetas y todo componente electrico, se limpio tanto interior como exterior, se puso todo en su lugar y se calibro los espejos y se monto la prueba de corte. (1 caso(s)). [R-001851]
- Se instalaron los programas y se calibraron los espejos. (1 caso(s)). [R-000843]

### Repuestos

No registrado.

## UV

Casos en la línea: **129**.

### Síntomas más frecuentes

- **Sin motivo registrado**: 14 caso(s). [R-000075], [R-000107], [R-000110], [R-000409], [R-000444], [R-001164], [R-001177], [R-001354], [R-001485], [R-001629], [R-001879], [R-001885], [R-001898], [R-001932]
- **calibración**: 12 caso(s). [R-000083], [R-000350], [R-000446], [R-000453], [R-000815], [R-000955], [R-000973], [R-001015], [R-001165], [R-001212], [R-001940], [R-001997]
- **cambio de repuesto**: 11 caso(s). [R-000406], [R-000421], [R-001002], [R-001059], [R-001067], [R-001094], [R-001117], [R-001169], [R-001211], [R-001824], [R-001911]
- **instalación**: 10 caso(s). [R-000161], [R-000205], [R-000311], [R-000633], [R-000643], [R-000933], [R-001096], [R-001337], [R-001477], [R-001955]
- **calidad de impresión**: 10 caso(s). [R-000229], [R-000404], [R-000451], [R-001090], [R-001158], [R-001374], [R-001760], [R-001825], [R-001831], [R-001923]

### Causas ordenadas por frecuencia

- **CAU-02**: 5 caso(s). [R-000419], [R-000449], [R-001518], [R-001760], [R-001863]
- **CAU-04**: 5 caso(s). [R-001247], [R-001267], [R-001825], [R-001883], [R-001938]
- **CAU-05**: 2 caso(s). [R-000815], [R-001631]
- **CAU-06**: 1 caso(s). [R-000128]

### Pasos que funcionaron

- - Se envio test, estaba un poco tapado (H2) (1 caso(s)). [R-000229]
- - SE INSTALO 2 CAPPINGS AL WHITE Y COLOR (1 caso(s)). [R-000177]
- Cambio de lampara + calibración (1 caso(s)). [R-001164]
- De un inicio se detecto la cama descalibrada y el rodaje del puente desviado ya que el personal de la maquina al recostarse sobre ello se descalibro considerablemente, el proceso de ajuste fue: Sacar la carcaza de la parte izquierda y empujar la barra de soporte al engranaje para acomodar el puente, que es pieza de el primer problema de la descalibracion. segundo, pasamos al plano de la calibracion de mesa, se realizo manualmente la calibracion, dejando el detallado en bidireccional lo mejor posible dejando la maquina operativa. Respecto al sensor de altura se tiene que trabajar con ello ya que el descalibramiento por parte de los Operadores hizo que el sensor sea mas corto de distancia. (1 caso(s)). [R-001242]
- El cliente reporto fallas en el cabezal blanco. Se reviso y se encontro que el cabezal estaba abollado. Se procedio a realizar el cambio, se cambio cabezal y dampers. Se realizo pruebas y quedo ok. (1 caso(s)). [R-001013]

### Pasos que no funcionaron

- - Se nivelo el rodillo de goma (1 caso(s)). [R-000205]
- Se encontro la maquina inoperativa por un error dado por el servomotor, se diagnostico sus funcionalidades tanto mecanicas como sistematicas, reprogramando el servomotor para que su funcionalidad este 100% operativa. (1 caso(s)). [R-001259]
- Se hizo una revisión inicial y se comenzó a colocar los cabezales. (1 caso(s)). [R-000633]
- Se mando test inicial para ver el estado del cabezal, Se cambio los dampers del blanco y se envio limpieza y test y impresión, pero sigue con el mismo problema. (1 caso(s)). [R-000132]
- Se reviso enviando test para la comprobacion de las boquillas se vio que salio mal, se calibro se mando varias limpiezas se hizo load pero el tapado se mantiene como su cabezal o chocado varias veces raspado el material con el cabezal se puede haber tapado las boquillas y es por eso que no sale el test completo se calibro el cap entre otras pruebas que se hizo pero no mejoro. (1 caso(s)). [R-000118]

### Repuestos

No registrado.

## DTF

Casos en la línea: **217**.

### Síntomas más frecuentes

- **cambio de repuesto**: 24 caso(s). [R-000288], [R-000289], [R-000478], [R-000484], [R-000539], [R-000542], [R-000711], [R-000728], [R-001016], [R-001064], [R-001160], [R-001188], [R-001197], [R-001234], [R-001618], [R-001695], [R-001714], [R-001853], [R-001859], [R-001869], [R-001939], [R-001969], [R-001978], [R-002000]
- **falla de impresión**: 24 caso(s). [R-000048], [R-000120], [R-000173], [R-000226], [R-000471], [R-000475], [R-000496], [R-000500], [R-000705], [R-000845], [R-000866], [R-000919], [R-001009], [R-001040], [R-001338], [R-001341], [R-001356], [R-001358], [R-001604], [R-001623], [R-001633], [R-001640], [R-001765], [R-1e9fc06e-e007-460a-ba6b-919f2e4c7a89]
- **tapado de cabezal**: 22 caso(s). [R-000162], [R-000264], [R-000440], [R-000459], [R-000466], [R-000495], [R-000607], [R-000769], [R-000924], [R-000986], [R-001037], [R-001049], [R-001133], [R-001175], [R-001313], [R-001345], [R-001347], [R-001383], [R-001408], [R-001444], [R-001834], [R-001935]
- **Sin motivo registrado**: 21 caso(s). [R-000086], [R-000241], [R-000384], [R-000418], [R-000832], [R-001093], [R-001098], [R-001124], [R-001161], [R-001187], [R-001279], [R-001284], [R-001302], [R-001328], [R-001331], [R-001439], [R-001440], [R-001482], [R-001545], [R-001692], [R-001976]
- **instalación**: 16 caso(s). [R-000008], [R-000016], [R-000019], [R-000060], [R-000088], [R-000171], [R-000372], [R-000887], [R-000892], [R-000982], [R-001082], [R-001292], [R-001397], [R-001603], [R-001861], [R-001970]

### Causas ordenadas por frecuencia

- **CAU-02**: 24 caso(s). [R-000012], [R-000149], [R-000384], [R-000418], [R-000440], [R-000460], [R-000465], [R-000470], [R-000678], [R-000832], [R-000986], [R-001037], [R-001136], [R-001197], [R-001246], [R-001328], [R-001345], [R-001348], [R-001546], [R-001575], [R-001578], [R-001619], [R-001633], [R-6a0f5164-4795-478b-8b84-c05c9135dbcc]
- **CAU-04**: 7 caso(s). [R-000155], [R-000162], [R-000496], [R-000666], [R-000866], [R-001121], [R-001936]
- **CAU-05**: 3 caso(s). [R-000265], [R-000919], [R-001906]
- **CAU-06**: 3 caso(s). [R-000226], [R-000539], [R-000769]
- **CAU-07**: 1 caso(s). [R-001397]

### Pasos que funcionaron

- - Instalación Cabezales 13200. (1 caso(s)). [R-000016]
- - Instalación de cabezales (02) 13200. (1 caso(s)). [R-000019]
- - Revisión por un efecto con la tinta blanca. (1 caso(s)). [R-001126]
- - Se explico como variar la temperatura de las 3 resistencias al cliente (1 caso(s)). [R-000173]
- - Se realiza la perfilación de color correctamente utilizando el espectrofotómetro para poner el límite máximo de tinta para llegar a una tonalidad con gama de grises, RGB, por parte del cliente los colores solidos se purificarán para no tener veteo (1 caso(s)). [R-001953]

### Pasos que no funcionaron

- - Se realizo el cambio de la tarjeta mainboard. (1 caso(s)). [R-001695]
- EQUIPO NO RECONOCE EL PUERTO DE RED. (1 caso(s)). [R-001124]
- Equipo presenta corto circuito. (1 caso(s)). [R-001121]
- Se cambio cabezal blanco con sus dampers se calibro y quedo okey (1 caso(s)). [R-000487]
- Se desarmar las tapas que cubren las placas, el cabezal y la parte electrica para poder limpiarlas, Tambien se limpio parte del motor, se cambiaron los dampers que tenia el cliente y se puso 15 filtros en total, 4 para la coleres y 1 para el blanco, despues se inspecciono la maquina para ver si esta correctamente y se le hizo un breve ajuste a la calibración del vertical dejando la maquina OK. (1 caso(s)). [R-000885]

### Repuestos

No registrado.

