# Hoja de ruta

## Beta 2.6.0b20 (22-12-2026) — pendiente de probar

- [ ] **Esperando la carga programada:** con el plan encendido y el cable AC
      puesto antes de la hora, «Estado de carga» = «Esperando la carga
      programada», «Cargando» apagado y ningún aviso de carga iniciada.
- [ ] **Asientos y volante:** apagarlos desde la app; en Home Assistant deben
      quedar apagados (y encendidos al encenderlos).
- [ ] **Carga programada:** encender y apagar con el coche dormido (debe
      despertarlo) y comprobarlo en la app.
- [ ] **PHEV** (falta uno real): con un plan viejo de la app, el interruptor
      sigue lo que enseña la app y deja cambiar las horas.

## Beta 2.6.0b18 (23-11-2026) — pendiente de probar

Guía: [carga-clima-y-diario.md](carga-clima-y-diario.md).

- [ ] **Humedad interior:** que salga un % creíble (30-70 %) y no salte; la
      «Humedad absoluta interior» (desactivada) en g/m³.
- [ ] **Carga programada:** encender, cambiar las horas, «Sin hora de fin» y
      apagar; mirar en la app oficial que el plan del coche es el mismo. En
      el PHEV, con un plan puesto desde la app, debe salir el aviso de
      quitarlo allí.
- [ ] **Carga en vivo:** activarla en el panel para un móvil y cargar: una
      notificación que se actualiza (Android: barra y cuenta atrás) y se
      quita al acabar.
- [ ] **Coche abierto:** dejarlo apagado sin bloquear 10 min; el botón
      **Bloquear** de la notificación (con PIN activo) debe cerrarlo.
- [ ] **Climatización programada:** programarla a una hora cercana; probar
      también con batería por debajo del mínimo y sin enchufar (no debe
      encender y debe avisar).
- [ ] **Diario:** un viaje y una carga deben salir en el Registro; poner los
      precios y ver «Energía cargada», «Coste de las cargas» y «Consumo
      medio». Probar `dec_deepal.export_car_log`.
- [ ] **Conexión permanente (experimental):** activarla en Ajustes con un
      solo coche; los datos deben llegar al momento al abrir el coche o
      enchufarlo. Mirar `mqtt_permanente` en el diagnóstico tras unas horas
      (reconexiones, último error). Si falla, desactivarla.

## Beta 2.6.0b17 (23-11-2026) — pendiente de probar

- [ ] **Al despertar el coche:** que no salgan ruedas a 0 bar, 400 A de DC
      sin cargar, 0 min de carga restante ni una temperatura de consigna
      imposible; deben quedarse los valores anteriores.
- [ ] **Testigos al encender:** encender el coche y comprobar que en el primer
      minuto no salta ningún testigo; airbag, ABS y dirección ya salen del
      REST (si alguno se queda encendido sin motivo, mandar diagnóstico).
- [ ] **Reiniciar Home Assistant con el coche dormido:** asientos, volante,
      clima, testigos, ruedas y combustible deben seguir con su último valor
      (no "Desconocido").
- [ ] **PHEV:** ninguna corriente de carga por encima de 250 A.
- [ ] **Home Assistant 2026.11:** el clima sin avisos de nombres obsoletos
      en el registro.

## Beta 2.6.0b16 (10-11-2026) — pendiente de probar

- [ ] **Tarjeta «A medida»:** añadirla desde el selector, probar los cuatro
      estilos, ordenar botones en el editor (que se arrastren), los botones
      directos (clima, asiento, volante, luces) y la vista de carga al
      enchufar. En el móvil y en tema oscuro.

## Betas 2.6.0b12 a b15 (28/29-10-2026) — revisión de código

- [ ] Sin cambios que se vean: comprobar que todo sigue igual tras
      actualizar (cargadores, avisos, lectura y despertar del coche).

## Beta 2.6.0b11 (28-10-2026) — pendiente de probar

- [ ] **Código de modelo:** en el diagnóstico de Changote y Changuito,
      `codigo_modelo` con `...BEV` y sin aviso en Reparaciones.
- [ ] **PHEV** (falta uno real): sin «Límite de carga» ni testigo del
      refrigerante; si se configuró como EV, sale el aviso «Revisa el modelo».

## Beta 2.6.0b10 (26-10-2026) — pendiente de probar

- [ ] **Carga detenida:** con el V2C bloqueado y el cable puesto (límite de
      carga, bloquear al terminar o a mano), el «Estado de carga» dice
      «Carga detenida» y no «Desconectado». Mirar en el diagnóstico el
      `ChrgSts` en bruto (¿5?) y el `acChargeGunConnectionState` con el cable
      puesto y quitado (Deepal Alternative dice 1 = puesta; nosotros vimos 1
      desenchufado).
- [ ] En una carga DC, la corriente sale en positivo.

## Beta 2.6.0b9 (21-10-2026) — pendiente de probar

- [ ] **Revisión de HACS:** tras actualizar, en Ajustes → Paneles → Recursos
      sale `/dec_deepal/frontend/dec-icons-loader.js` y ya no el de
      `/local/`; la carpeta `www/dec_deepal/` ha desaparecido; los iconos
      `dec:` y las tarjetas se ven tras reiniciar.
- [ ] Añadir una cuenta nueva (login con código) sigue funcionando.

## Beta 2.6.0b8 (19-10-2026) — pendiente de probar

- [ ] **Dato principal:** en el editor de la tarjeta del coche y de la de
      planta, «Batería» enseña el % y «Las dos», «76 % · 312 km»; sin tocar
      nada, sigue la autonomía.

## Beta 2.6.0b7 (19-10-2026) — pendiente de probar

- [ ] **Límite de carga:** con el V2C Trydan y un límite del 80 %, la carga se
      para (cargador bloqueado) al llegar, con y sin cobertura, y llega el
      aviso con «Seguir hasta el 100 %» (que desbloquea).
- [ ] «Solo esta: 100 %» en la tarjeta del coche: la siguiente carga no se
      para y, al llegar al 100 %, se vuelve al límite.
- [ ] Recordatorio del 100 % tras N cargas sin llegar; «La próxima al 100 %».
- [ ] **PHEV** (falta uno real): el límite de la tarjeta también cambia el
      «Límite de carga» del coche.

## Beta 2.6.0b6 (18-10-2026) — pendiente de probar

- [ ] **S05 PHEV** (falta un PHEV real): «Nivel de gasolina», «Autonomía con
      gasolina» y «Gasolina en el depósito»; y el control «Límite de carga»
      (60-100 %) cambia el límite de verdad. En el EV no deben aparecer.
- [ ] **Testigos:** pulsar Actualizar con el coche dormido ya no enciende ABS
      ni frenos; con el coche encendido siguen funcionando.
- [ ] **Menos llamadas:** en el diagnóstico, una lectura sin pedir otra vez
      la configuración del broker ni el token (durante 10 minutos).

## Beta 2.6.0b5 (18-10-2026) — pendiente de probar

- [ ] **Con cobertura (caso del usuario):** cargando, cada 15 min el coche se
      despierta y la tarjeta pasa a enseñar el % real (sin «estimado»).
- [ ] **Sin cobertura (Garaje):** tras dos despertares fallidos, «sin
      cobertura» y no lo vuelve a intentar en esa carga.
- [ ] **Energía parada** (el usuario veía +0,0 kWh a 1,8 kW): los kWh avanzan
      con la potencia y el panel enseña «kWh por potencia».

## Beta 2.6.0b4 (18-10-2026) — pendiente de probar

- [ ] **Notificación en el iPhone:** mantenerla pulsada enseña los coches y
      elegir uno desbloquea; tocarla abre el panel en la ventana de elegir.
      (En la carga del 18-10, la pulsación no llegó a Home Assistant.)
- [ ] **Bloquear al terminar:** tras llegar al 100 %, a los 30 min se bloquea
      y avisa; la tarjeta cuenta los minutos que faltan.
- [ ] **Tarjeta del coche sin cobertura:** «≈ %» y «estimado» mientras el
      coche no informa; vuelve al dato real cuando informa.
- [ ] **Tarjeta del cargador:** ✓ al terminar, barra en dos tramos y rayas
      solo cargando.

## Beta 2.6.0b3 (18-10-2026) — pendiente de probar

- [ ] **iPhone:** el editor del cargador (y las demás ventanas) ya no se mete
      bajo la hora; la cabecera y «Cancelar · Guardar» no se pierden.
- [ ] **Ajustes:** todos los selectores y campos debajo del texto, en una
      línea y con ✓; los interruptores a la derecha. En móvil y ordenador.

## Beta 2.6.0b2 (18-10-2026) — pendiente de probar

- [ ] **Editor del cargador en el móvil:** todos los selectores en una línea;
      el nombre se cambia en su campo; las entidades con su estado en palabras.

## Beta 2.6.0b1 (18-10-2026) — pendiente de probar

Cargadores (ver `docs/cargadores.md`). Antes de activarlo, desactivar las
automatizaciones propias del cargador (en el V2C, «V2C Trydan - Inicio de
Carga») para que no se pisen con el bloqueo.

- [ ] **Configurar el Garaje** (V2C Trydan): Conectado, Cargando, Potencia de
      carga, Energía de carga y Bloquear EVSE (encendido = bloqueado), los dos
      coches, sin cobertura, desbloquear al confirmar, bloquear a los 5 min.
- [ ] **Enchufar sin cobertura:** llega «¿Cuál es?» con Changote, Changuito y
      «No desbloquear»; al elegir, se desbloquea y la compañía empieza a
      cargar. Comprobar que el botón funciona desde el iPhone y desde Android.
- [ ] **Nadie contesta:** recordatorio a los 15 min y el cargador sigue
      bloqueado.
- [ ] **Con cobertura** (un coche): se desbloquea solo y llega «Changote
      confirmó la manguera».
- [ ] **Tarjeta del cargador:** esperando (elegir el coche desde la tarjeta),
      cargando (kW, kWh, €, % estimado), libre (resumen del mes), candado y
      «Cargas». Con un usuario que no es de esos coches: sin botones.
- [ ] **Fin de carga:** aviso con % estimado, kWh y €; «Última» en la tarjeta.
- [ ] **Desenchufar:** a los 5 min se bloquea y avisa con «Desbloquear otra vez».
- [ ] **Pérdidas medidas:** tras una carga sin cobertura, cuando el coche
      vuelve a informar, sale «Medido: X %» en el editor del cargador.
- [ ] **Ventana de carga del coche:** con el coche cargando sin cobertura,
      sale «Cargador · Garaje · 3,9 kW» y el % estimado.
- [ ] Pendiente: que el estado del cargador salga también como entidades
      (para automatizaciones).

## Beta 2.5.2b1 (17-10-2026) — pendiente de probar

- [ ] **Ventana de carga, cargando:** el tiempo restante y la hora de fin
      llevan 15 min más que el coche, con «Incluye 15 min de equilibrado».
      Comparar con la hora real a la que termina la carga.
- [ ] **Ajustes → Sumar el equilibrado:** quitarlo y ver que la ventana
      enseña el tiempo del coche, sin la nota.
- [ ] **Botón ⟳** de la cabecera: actualiza y gira mientras tanto; abajo solo
      «Cerrar».
- [ ] La autonomía de la ventana sale sin decimales (Changuito tiene 2 en su
      entidad).

## 2.5.1 (16-10-2026) — publicada

Panel DEC Deepal (también en solo lectura para quien no es administrador),
matrícula, personas, coches nuevos y retirados, ventana de carga, vista
planta, vista lateral del Max sin tapacubos, tema oscuro, conectores desde
`ChrgSts`, 12 idiomas y cuatro países nuevos. Reúne las betas 2.5.0b1 a b12 y
la 2.5.1b1 (no hubo 2.5.0 estable). Probado en una instalación real con dos
S05 EV RWD Max, todo menos la carga.

Pendiente de comprobar:

- [ ] **Conectores:** tras actualizar, «Conector AC» y «Conector DC» están
      activos. Sin manguera, los dos apagados; con la AC (enchufada o
      cargando), solo el AC; con la DC, solo el DC.
- [ ] **Estado de carga (`ChrgSts`):** sin manguera (0 → Desconectado), AC
      enchufado sin cargar (1 → Conectado AC, sin aviso de "carga
      iniciada"), AC cargando (3 → Cargando AC, cable verde en la vista de
      carga) y, si se puede, DC (2 → Conectado DC, 4 → Cargando DC, con la
      corriente de DC). El valor en bruto sale en el diagnóstico.
- [ ] **Última carga:** tras una carga completa, de qué porcentaje a cuál y
      cuánto duró; enchufar y desenchufar sin cargar no apunta nada. (La de
      Changote del 12-10, «del 100 % al 100 % en 14 h 28 min», es de antes
      de la 2.5.0b8.)
- [ ] **Carga terminada con la manguera puesta:** ¿qué `ChrgSts` manda?
      (Con el cargador desactivado, 5 = «Carga detenida», 2.6.0b10.)
- [ ] **Coche nuevo o retirado de la cuenta:** el aviso sale en menos de 30
      minutos sin reiniciar (corregido en la 2.5.0).
- [ ] **Países nuevos:** que alguien de Portugal, Italia, Alemania o Francia
      lo pruebe con su cuenta.
- [ ] Revisión de cada idioma por alguien nativo.
- [ ] Pendiente: potencia (kW) en la ventana de carga, si el coche da el
      voltaje.
- [ ] Pendiente: la vista de planta solo está dibujada en plata.
- [ ] Pendiente: una foto de la llanta sin tapacubos más de frente y con luz
      uniforme mejoraría la vista lateral.
- [ ] Pendiente: saber si está enchufado sin cargar cuando el coche no manda
      el conector (candidato: `charge.chargeConStatus` del REST).

## 2.4.0 (11-10-2026) — publicada

Datos por coche, copia de seguridad, avisos por coche y grupo, fichas de las
cinco versiones del S05, diagnóstico ampliado y tarjeta por módulos.

Pendiente de comprobar:

- [ ] **Copia desde el móvil:** que "Descargar una copia" abra el navegador
      del teléfono y que "Enviar la copia a un móvil" llegue y se descargue
      (iPhone y Android).
- [ ] **Avisos por coche:** repartirlos y ver que cada uno llega a su destino.
- [ ] Con el `historial` de varios días, medir cuánto dura encendido el
      testigo del airbag al despertar y cambiar "no avisa" por "avisa solo si
      sigue encendido X minutos".
- [ ] Verificar con el diagnóstico de un coche real las fichas del EV RWD
      Pro, EV 4WD Max y PHEV (hoy salen del catálogo oficial). Del PHEV
      faltan además las entidades de combustible (depósito de 51 L) y los
      raíles de techo en las vistas.

## 2.3.0 (10-10-2026) — publicada

Probado en una instalación real: mantenimiento, ITV, seguro, botón «Otros»,
manual, colores y llantas de la vista isométrica, idiomas, mandos de la
tarjeta, clima con el coche apagado y despertar del coche.

Pendiente de comprobar:

- [ ] **Avisos de carga**: iniciada, terminada e interrumpida. Sobre todo,
      que al terminar con un límite de carga (p. ej. 80 %) diga "terminada" y
      no "interrumpida", y que desenchufar a media carga diga "interrumpida".
- [ ] **Avisos de testigos, neumáticos y pila del mando**: no se pueden
      provocar; falta ver uno real.
- [ ] **Testigo del airbag**: se quitó de los avisos y de la tarjeta porque
      se enciende unos segundos al despertar el coche. Estudiar si se puede
      recuperar ignorando los encendidos breves.
- [ ] **Clima con el coche encendido**: el servidor lo rechaza; falta un
      mensaje claro en la tarjeta.
- [ ] Revisión de todos los idiomas (menos el español) por alguien nativo.
- [ ] Los mismos colores en la **vista de planta** (las vistas interior y de
      carga no se tocan).
- [ ] Manual del PHEV: cuando se añada ese modelo al catálogo, con su enlace.

## Pendiente de diseño

Del análisis de **Deepal Alternative 1.9** y **S05 Companion** (23-11-2026).
Lo de datos (valores de arranque, testigos, tope del PHEV, último estado,
clima de la 2026.11) entró en la 2.6.0b17; los bloques B, C y D, en la
2.6.0b18 (tachados abajo). Ojo: S05 Companion es **GPL-3.0**; se pueden tomar
ideas, pero **no copiar su código ni sus imágenes** en este proyecto MIT (sus
vistas recoloreadas parten de las nuestras, con atribución).

Lo que queda de esos bloques:

- [ ] **Plan de carga en el PHEV:** «cargar al 100 %» y quitar el plan de la
      app (id `1`) cuando se sepa cómo (hoy el coche lo rechaza).
- [ ] **Diario en el panel:** una pestaña con la lista de viajes y cargas y
      el resumen por mes (hoy: Registro, sensores y `export_car_log`);
      importar un diario; ubicación de las cargas cuando el S05 la mande.
- [ ] **Conexión permanente con varios coches:** una conexión para todos los
      coches de la cuenta (como Deepal Alternative), y usarla también para
      despertar y para las órdenes sin cerrarla.
- [ ] **Tarjeta:** enseñar la carga programada, la climatización programada
      y el diario en la tarjeta «A medida».

- [x] ~~**Humedad interior absoluta**~~ (2.6.0b18): confirmada con nueve
      lecturas reales (`innerHumidity` = g/m³ × 10); relativa con Magnus.
- [x] ~~**Control del plan de carga**~~ (2.6.0b18): interruptor, horas,
      «Sin hora de fin» y `dec_deepal.set_charge_plan`.
- [x] ~~**Carga en vivo**~~ (2.6.0b18): notificación que se actualiza
      (Android Live Update; en iPhone se reemplaza). Pendiente: Live Activity
      propia de iOS cuando la app de Home Assistant la documente.
- [x] ~~**Aviso «coche abierto o sin bloquear»**~~ (2.6.0b18) con botón
      **Bloquear**.
- [x] ~~**Climatización programada**~~ (2.6.0b18) con batería mínima (con
      entidades, no desde el panel).
- [x] ~~**Conexión MQTT permanente**~~ (2.6.0b18, experimental y opcional,
      solo con un coche MQTT).
- [x] ~~**Cargas sin cargador propio**~~ y ~~**diario y estadísticas**~~
      (2.6.0b18): viajes y cargas con kWh y coste, Registro, sensores con
      estadísticas y `export_car_log`.

- [ ] **Configuración MQTT de respaldo:** si `getConnConf` falla, pedirla a
      `appGetCarConfFunc` (lo hace la app y Deepal Alternative; constante
      `MQTT_CONN_CONF_FALLBACK`, sin usar todavía).
- [ ] **Revisión de código (21 y 28-10-2026), lo que queda:** partir
      ~~`chargers.py` en un paquete con sesiones tipadas~~ (hecho en la
      2.6.0b13), una sesión MQTT común para leer y despertar, separar `AlertManager`
      (coche / documentos), `HassKey`, ~~más reglas de ruff, cobertura y
      ESLint~~ (2.6.0b14), ~~sesión MQTT común, `AlertManager` partido,
      `HassKey` y pruebas de las plataformas~~ (2.6.0b15). Queda: **cargar
      solo el idioma del usuario** en la tarjeta y el panel (hoy llevan los 12:
      237 KB y 428 KB). Hay que pedir los textos antes de pintar y probarlo
      en los dos bancos; ahorra peso, pero cambia cómo arrancan en la tarjeta y el
      panel. Hecho en la 2.6.0b12: CI con la versión mínima, versiones
      fijadas, aviso único a las tarjetas, `status()` sin efectos, tareas con
      nombre y docstrings que faltaban.

- [ ] **Distinguir S05 EV y PHEV al dar de alta el coche:** la pista buena es
      el código de modelo del MQTT (`b.mc`: `...BEV` / `...HEV`). Desde la
      2.6.0b11 se guarda y avisa en Reparaciones si no cuadra con el modelo
      elegido. Falta usarlo para **preseleccionar** el modelo en «Configura tu
      vehículo» (el código llega con la primera lectura, después del alta).

- [ ] **Panel generado:** que Home Assistant pueda crear solo un panel «DEC
      Deepal» con nuestras tarjetas (coche, vista planta y cargador), para
      quien instala por primera vez (estrategia de panel; Home Assistant
      2026.5+ para el diálogo de paneles de la comunidad).

- [ ] **Volante a la derecha** (Reino Unido, Irlanda, Malta, Australia):
      hoy se da por hecho que el delantero izquierdo es el del conductor
      (puertas, ventanillas, asientos, vistas). Hace falta una opción por
      coche (o por país) que lo intercambie antes de añadir esos países.
- [ ] **Permisos por persona:** los coches ya tienen personas asignadas
      (2.5.0b9). Falta decidir qué puede hacer cada una con su coche
      (órdenes, ver otros coches, avisos propios...) y cómo se hace cumplir
      también en las entidades y la tarjeta, no solo en el panel.
- [ ] **Normas de cada país nuevo:** Portugal, Italia, Alemania y Francia
      entran sin su inspección (IPO, revisione, HU/TÜV, contrôle technique)
      y con los plazos del seguro de España. Revisar con usuarios de allí
      (en Italia el seguro no se renueva solo; en Alemania se cancela con un
      mes de antelación) y el manual del coche en su idioma.

- [x] **Italiano y polaco**, solo la traducción (2.3.0b10). Pendiente:
      revisor nativo de cada idioma. Las cuentas de Italia y Polonia (países
      nuevos, con sus normas de inspección) no están previstas por ahora.
- [ ] **Aceptar solo el S05** al añadir la cuenta (los demás modelos, "no
      compatible todavía"). Decidir qué pasa con el S05 PHEV.
- [ ] **No enviar el clima con el coche encendido** (el servidor lo rechaza:
      1032 "Power is not off") y decirlo claro en la tarjeta.
- [x] **Fichas ligadas al coche** (2.4.0b1): mantenimiento, ITV, seguro y
      apariencia van por bastidor.
- [x] **Humedad interior** (2.4.0b3). Sigue pendiente el **despertar**
      (falló dos veces el 10-10-2026).
- [x] **Cargando con "conector AC: no"** (visto el 11-10-2026): resuelto en
      la 2.5.0b7, el estado de carga ya no depende de los conectores.
- [ ] El **tiempo de carga restante** (1.353 min con 16 A al 56 %) no cuadra.
- [ ] **Aviso "cargado sin cobertura":** si el coche vuelve a tener cobertura
      con más batería y no se vio la carga, avisar "Cargado: del 40 % al 80 %".
- [ ] Guardar la configuración y el permiso de conexión entre lecturas para
      hacer menos llamadas al servidor.

- [ ] **Adaptación de funciones para modelo Pro.** Hoy la única diferencia
      con el Max es la ventilación de asientos, y es una suposición: no hay
      diagnóstico de ningún Pro. Idea: crear las entidades según las
      capacidades que declara cada coche (`function-config`), con la versión
      elegida a mano como respaldo. Hace falta el diagnóstico de un Pro real.
      En la tarjeta: centrar el botón de calefacción cuando no hay
      ventilación, y ocultar los botones de órdenes que el coche no admita.
- [ ] **Entidades cuyo dato el coche nunca envía** (el segundo coche de
      pruebas no manda testigos ni conector AC): decidir si se crean
      desactivadas, no se crean o se dejan. En la tarjeta, no mostrar el tic
      verde si el coche no informa de los testigos.
- [ ] **Control con PIN por coche.** El PIN es de la cuenta de Deepal (la
      comprobación no lleva el identificador del coche), pero activarlo y
      elegir el modo sí podría ser por coche.

## Publicada la 2.1.0 (05-10-2026) — pendiente de probar con el coche

Lo que la 2.1.0 lleva **sin verificar**. Quien lo pruebe, que lo cuente en
Telegram o en un *issue* y se marca en
[correlacion_endpoints_entidades.csv](correlacion_endpoints_entidades.csv).

### Coche dormido (lo más importante)

- [ ] Botón *Actualizar datos del vehículo* con el coche **dormido** (varias
      horas parado): debe despertarlo y traer datos nuevos en menos de 1 min.
      Pulsarlo otra vez antes de 5 min NO debe volver a despertarlo.
- [ ] Orden con PIN (p. ej. desbloquear) con el coche dormido: debe
      despertarlo antes (hasta ~30 s) y ejecutarse.
- [ ] Con el coche dormido: un comando rechazado muestra un mensaje claro y
      la entidad vuelve a su estado anterior.

Si el despertar no funcionara, la integración se comporta como antes de la
rc4 (datos sin refrescar hasta que el coche se despierte solo) y se puede
desactivar en Configurar → Avanzado.

### Carga

- [ ] Vista de carga: enchufado sin cargar (cable gris) y cargando (cable
      verde), en AC y, si se puede, en DC.
- [ ] Corriente de carga AC / DC y conector DC.
- [ ] **Segundo coche de la cuenta de pruebas ("Changuito"):** su informe MQTT
      trae menos datos que el otro S05 Max (05-10-2026): no manda
      `acChargeGunConnectionState`, ni los testigos del cuadro. Sin conector
      AC, su "Estado de carga" queda en desconocido. Comprobar enchufándolo;
      el REST trae `charge.chargeConStatus`, candidato a respaldo.

### Entidades sin poder provocar

- [ ] **Pila del mando baja** y **testigos del cuadro** (11): sin falsas
      alarmas parado ni en marcha (05-10-2026); falta ver uno encendido de
      verdad.
- [ ] **Apertura de ventanillas** (desactivadas por defecto): entender la
      escala. Lecturas del 05-10-2026: ventilación 19-20; a la mitad 92; del
      todo 97; cerrada 0 en los diagnósticos, pero en pantalla se vio 100.

### Otros

- [ ] Velocidad, km del trayecto, km de ayer y temperatura exterior:
      activadas a mano el 05-10-2026, **no traen ningún dato** en el S05.
      Siguen desactivadas por defecto.
- [x] Login por **SMS**: quitado en la 2.5.0b4 (el servidor respondía éxito
      pero el SMS no llegaba). Solo se entra con correo.
- [ ] Capacidades de un **Pro**: confirmar que no manda `FronSeatVentilationSW`
      ni `#vent3` (pedir diagnóstico a alguien con un Pro).
- [ ] Dejar un SVG nuevo (`outside_temperature.svg`) y comprobar que aparece
      tras reiniciar sin tocar código.
- [ ] `powerStatusFeedBack`: nombres legibles por valor.
- [ ] Servicio de captura y comparación.

## Verificado con el coche el 05-10-2026 (2.1.0b2)

- [x] Bloquear y desbloquear desde HA, y lectura de las cerraduras y del
      cierre centralizado.
- [x] Maletero desde HA (abrir y cerrar) y su lectura.
- [x] Ventanillas: entreabrir (modo ventilación) y **cerrar** desde HA con el
      coche apagado; los 4 sensores de abierta.
- [x] Luz de cruce en las vistas de planta e isométrica.
- [x] Botón *Luces y claxon* a la vez.
- [x] **Luces de posición:** `positionLamp` son las luces de posición
      (entidad renombrada; antes "Luces encendidas (testigo)").
- [x] Antiniebla trasera.
- [x] Recirculación de aire.
- [x] "Encendido" con el coche arrancado, parado y en marcha.
- [x] Iconos propios de puertas, capó y maletero (abierto / cerrado).
- [x] Testigos del cuadro y pila del mando: ninguna falsa alarma.
- [x] **Desempañado delantero:** el S05 no es compatible. Retirado en la 2.0.1.
- [x] **Tapa de carga:** el S05 no informa (`chargeCoverStatus` siempre 0).
      Entidad retirada en la 2.1.0; iconos guardados en `icons/reserva/`.
- [x] **Antiniebla delantera:** el S05 no tiene. Entidad retirada en la 2.1.0.

## Verificado con coches reales antes de la 2.0.0

- [x] Arranque limpio con una cuenta española por **correo**.
- [x] Cuenta con **dos coches**: arranca y los dos muestran datos (rc5, rc10).
- [x] Reautenticación: al entrar en la app oficial con la misma cuenta, HA
      pide volver a entrar y el nuevo acceso funciona (rc10).
- [x] Asistente de Reparaciones "Configura tu vehículo" (b5).
- [x] Batería, autonomía, kilometraje, 4 presiones y avisos de neumáticos,
      temperatura y humedad interior, temperatura del climatizador.
- [x] Climatización: encender a 21 °C y apagar; ventilador.
- [x] Parpadear luces y tocar el claxon; repetir enseguida → "Espera N s".
- [x] Volante calefactado y asientos (calefacción y ventilación), lectura y
      control; encender el clima NO apaga el volante en pantalla (rc10).
- [x] Puertas (4), capó, maletero, "Alguna puerta abierta", cierre
      centralizado con el coche cerrado.
- [x] Ventanillas: los 4 sensores de abierta y el modo ventilación (rc10).
- [x] Luces de cruce y carretera, testigo de luces, intermitentes.
- [x] Matrícula (dos coches, rc10).
- [x] Imagen oficial e Imagen DEC (cambia al elegir versión / color, rc10).
- [x] Iconos `dec:` visibles (luces, intermitentes, volante) (rc10).
- [x] Vista de planta y vista isométrica: puertas, capó, maletero y
      ventanillas (rc10).
- [x] Vista interior: volante y los dos asientos, calor y ventilación (rc10).
- [x] Capacidades de un **Max** (responde con `vehicleId`).

## Después

- [ ] Horario de carga (sin verificar en el S05).
- [x] Testigos del cuadro como sensores de problema (2.1.0b1, sin verificar).
- [x] Traducción al inglés y al portugués (2.3.0b8).
- [ ] Segundo país (Portugal) cuando alguien lo pruebe.
- [x] Tarjeta propia para los paneles (2.2.0, validada en una instalación
      real). Pendiente: opciones (qué botones mostrar), elegir vista, otros
      idiomas y comprobar el tema oscuro.
- [x] Avisos al móvil desde la integración: carga, testigos, neumáticos,
      pila del mando y mantenimiento (2.3.0b1). Pendiente: descuidos (coche
      sin bloquear, ventanillas o maletero abiertos) y coche sin informar.
- [x] Mantenimiento periódico por coche, con testigo en la tarjeta (2.3.0b1).
- [ ] Plan de mantenimiento: confirmar con la comunidad las operaciones de
      cada revisión (el manual y la tabla de la comunidad difieren en algún
      detalle; se ha seguido el manual).
- [ ] Carga inteligente: iniciar / parar y horario (hace falta capturar lo
      que envía la app oficial).
