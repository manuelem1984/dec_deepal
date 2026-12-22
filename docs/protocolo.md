# Protocolo de la nube de Deepal

Cómo habla la integración con los servidores oficiales. Reconstruido por
ingeniería inversa de la app "My Changan / Deepal". Qué endpoint alimenta cada
entidad: [correlacion_endpoints_entidades.csv](correlacion_endpoints_entidades.csv).

Leyenda: ✅ verificado con el coche real · ⚠️ implementado sin verificar.

## Servidores (entorno `eu`)

| Pasarela | URL | Uso |
| --- | --- | --- |
| intl | `https://m.iov.changanauto.com.de` | Login, vehículos, estado REST, comandos |
| ca | `https://ca-m.iov.changanauto.com.de` | Configuración y token MQTT |
| sda | `https://sda-m.iov.changanauto.com.de` | Llave digital (no se usa) |

Cabeceras: las de la app Android (`appid: ca`, `apptype: Android`,
`selectcountry: ES`...), ver `api/transport.py`. Autorización:
`authorization: <access>|<cac>`. En la pasarela CA además
`X-Tsp-User-Token: <access>` (✅ con el `cacToken` no funciona).

Los errores llegan con HTTP 200 y `{"success": false, "code", "msg"}`.

## Login por SMS ⚠️ quitado en la 2.5.0b4

> La integración ya **no ofrece** el acceso con teléfono: solo con correo. Lo
> que sigue se conserva como referencia del protocolo, por si Deepal vuelve a
> entregar los SMS.

Desde septiembre de 2026 (probado con la b1-b5), `send-auth-code` responde
éxito completo pero el SMS no llega al móvil (con el teléfono bien asociado a
la cuenta):

```json
{"success": true, "code": "00000", "msg": "success", "data": "SUC"}
```

Descartado en la integración:

- La petición es **idéntica** a la de la v1 (con la que el SMS estaba
  verificado): endpoint, cuerpo y cabeceras, incluidas `appversion V1.12.0`
  y la ausencia de `authorization`.
- Un número, prefijo o cifrado incorrecto produce `success: false`, no `SUC`.

Conclusión: fallo de entrega del lado de Deepal. Por eso el asistente solo
pide el correo.

## Login ✅

| Paso | Endpoint | Cuerpo |
| --- | --- | --- |
| Código SMS (sin uso) | `/intl-app-gw/intl-app-auth/api/login/send-auth-code` | `countryCode`, `mobile` (RSA) |
| Código correo | `…/login/email-send-auth-code` | `type: "0"`, `email` (RSA) |
| Entrar SMS (sin uso) | `…/login/login-by-mobile-code` | `authCode`, `countryCode`, `mobile` (RSA), `salesCountry`, `pubKey` |
| Entrar correo | `…/login/email-code-in` | `authCode`, `salesCountry`, `email` (RSA), `pubKey` |
| Renovar | `/intl-app-gw/intl-app-auth/api/auth/refresh-token` | `refreshToken` |

Respuesta: `token`, `refreshToken`, `cacToken`, `userId`, `caUserId`,
`cacUserId`. `pubKey` es la mitad pública de un par RSA-1024 que generamos:
la privada firma los comandos.

## Lectura

### Vehículos ✅

`POST /intl-app-gw/intl-app-user/api/car/vehicles` → lista con `carId`, `vin`,
`modelName`, `protocolType` (`MQTT` en el S05), URL de imagen…

### REST condition

`POST /intl-app-gw/intl-app-car-condition/api/vehicle/condition`

```json
{"vechileCriteria": {"seat":"1","door":"1","hvac":"1","charge":"1","lamp":"1",
 "window":"1","tire":"1","vehicleStatus":"1","fuel":"1"}, "vehicleId": "<carId>"}
```

(`vechileCriteria` es una errata del servidor.) Respuesta anidada por
categorías. Temperaturas en **décimas**; presión en kPa; `door.doors` y
`window.windows` son listas de 4.

**Testigos de sistema** en `vehicleStatus` (0 = bien), los que pinta la app:
`airBagSysStatus` (airbag), `absAntiLockBrakingSysStatus` (ABS) y
`powerSteeringSysStatus` (dirección asistida). Desde la 2.6.0b17 mandan sobre
los bits `*LightStatus` del MQTT, que en un S05 sano a veces salen
encendidos (Deepal Alternative 1.8.0).

### Valores de arranque al despertar ⚠️

Al despertar, los módulos del coche mandan durante unos segundos valores que
**no son lecturas** (visto por Deepal Alternative 1.8-1.9 en coches reales; pendiente de verlo en nuestras capturas). Desde la
2.6.0b17 se descartan y se conserva el último valor bueno:

| Dato | Valor de arranque | Qué se hace |
| --- | --- | --- |
| Presión de las ruedas (MQTT y REST) | `0` / `0.0` | Desconocido; se conserva la anterior |
| Corriente DC (`BattDCChrgInCurr`) | `-400` sin `ChrgSts` = 4 | Se descarta (con el valor absoluto saldrían 400 A) |
| Tiempo de carga restante | `0` sin estar cargando | Desconocido (no es "carga terminada") |
| Temperatura de consigna | Fuera de 16-32 °C (`0`, `127`...) | Se descarta |
| Testigos del cuadro | Encendidos en el primer minuto | Se ignoran 60 s tras encender el coche |

En el **PHEV**, una corriente de carga de más de 250 A también se descarta
(el EV admite hasta 600 A).

### Capacidades (`function-config`) ✅

`POST /intl-app-gw/intl-app-user/api/vehicle/function-config` con
`{"vehicleId": "<carId>"}` (con `carId` responde `COMMON_1_1_01_005`) →
`{"confList": [...]}`. Códigos vistos en un S05 **Max** de España, entre otros:
`#heat3`, `#vent3`, `FronSeatHeaterSW`, `FronSeatVentilationSW`,
`FronSeatVentilationLevel`, `DriverSeatVentilatorSW`, `SteeringWheelSW`,
`DoorLock`, `WindowSW`, `WindowSlightlyDown`, `TrunkUnlock`, `TrunkAutoSW`,
`FlashHonk`, `ACSW`, `ACTemperature`, `BatteryChargingPlan`,
`#batteryHeatingSchedule`, `#lockControl`, `#windowControl`, `#trunkControl`.
Se usan solo para **proponer** la versión (ventilación → Max).

### MQTT ✅

1. `getConnConf` (pasarela CA) → broker, puerto, topics.
2. `getAuthTokenByUserId` (pasarela CA) → `authToken`.
3. TLS al broker: CONNECT (usuario = id de dispositivo del login), SUBSCRIBE.
4. PUBLISH `loginout` → respuesta con `secretKey`.
5. PUBLISH `properties/get/req` con `car_condition` cifrado
   (AES-CBC, IV = MD5(requestId), base64(gzip(JSON))).
6. Respuesta cifrada con un diccionario plano de ~110 claves. El sobre de la
   respuesta trae en `b.mc` el **código de modelo**: `...BEV` en el S05 EV
   (`SC6464AAKBEV`) y `...HEV` en el PHEV (`SC6460AAAA7HEV`). Se guarda en el
   diagnóstico (`codigo_modelo`) y avisa en Reparaciones si no cuadra con el
   modelo elegido (2.6.0b11).

Servicios aceptados: `car_condition`, `BDC_Service`, `BMS_Service`,
`OBC_Service`, `THU_Service`. Otros se guardan como "desconocidos".

### Humedad interior: absoluta, no relativa ✅

`innerHumidity` es la **humedad absoluta en décimas de g/m³**, no un %
(nueve lecturas reales, 30-09 a 11-10-2026, con `vehicleTemperature` de
26-28,5 °C: 34-157 → 14-62 % de humedad relativa). Desde la 2.6.0b18 la
relativa se calcula con la fórmula de Magnus (`converters.relative_humidity`).
`0` = sin lectura.

### Conexión MQTT permanente (experimental) ⚠️

Desde la 2.6.0b18, opcional (`api/mqtt/live.py`). La misma sesión que la
lectura (CONNECT, SUBSCRIBE, `loginout`), pero sin cerrar: tras la
`secretKey` se pide un `car_condition` completo y después se reciben los
informes que manda el coche solo (completos y trocitos, que se acumulan).
PINGREQ cada 45 s sin mensajes (keepalive de 60 s). Una sola conexión por
cuenta: solo con un coche MQTT. Despertar y la lectura normal la pausan.
Cómo se comporta el broker con una conexión larga lo comprobó Deepal
Alternative 1.9; falta verlo con nuestros coches.

### Despertar el coche (MQTT) ⚠️

Comprobado en un coche real el 30-09-2026; ⚠️ pendiente de comprobar con un S05 de España.

1. Misma sesión MQTT que la lectura (CONNECT, SUBSCRIBE, login → `secretKey`).
2. PUBLISH **QoS 1** en `$vdp/<coche>/properties/set/req` (si la
   configuración no lo trae, se deduce de `properties/get/req`) con el
   servicio cifrado. Con QoS 0 el broker descarta el mensaje si el coche,
   muy dormido, no está conectado; con QoS 1 lo guarda hasta que se conecte:
   ```json
   {"service_code": "TxWakeup", "command_code": "Cnr_ReWakeup",
    "service_req_id": "<r>", "params": {}}
   ```
3. La pasarela confirma con el mismo `r` y `code: "000000"`.
4. El coche publica un informe nuevo en unos 20 s.

Uso en DEC Deepal (`coordinator.async_wake_and_wait`): solo con el botón
"Actualizar datos del vehículo" y antes de órdenes con PIN; solo si el último
informe tiene más de 2 min; como mucho uno cada 5 min por coche; nunca en las
lecturas automáticas. Se puede desactivar en el panel DEC Deepal → Ajustes.

## Comandos

Todos bajo `/intl-app-gw/intl-app-car-control/api/`:

1. `serial-no/get` (`type: "1"`) → nº de serie cifrado con nuestra `pubKey`.
2. Descifrar con la clave privada.
3. Payload + `seriralNo` (sic) + `vehicleId` (+ `rcToken` si lleva PIN).
4. Firma: claves ordenadas sin `sign`/`class`/`command`, `k=v&k=v`,
   booleanos en minúscula, RSA-SHA256 PKCS#1 v1.5, base64 → campo `sign`.
5. POST → `commandId`.
6. `control/control-result` (sin firma) → `resultCode`:

| `resultCode` | Significado |
| --- | --- |
| `0`, `1201` | Éxito |
| `1015` | Ya estaba así |
| `-1`, `-2` | Rechazado |
| `-100` / ausente | Pendiente |
| otro | Rechazado (por prudencia) |

Un error con `TBOX_` suele indicar coche dormido u ocupado.

| Comando | Endpoint | Payload | Estado |
| --- | --- | --- | --- |
| Clima | `control/air-conditioner` | `command: air, enabled, targetTemp (décimas, 18-32 °C; fuera: COMMON_1_1_01_005), runTime: 30, windMode: 1` | ✅ |
| Datos frescos | `control/condition-inquiry` | `command: COMMAND_GET_NEW_CONDITION` | ✅ |
| Luces / claxon / ambos | `control/flashing-honking` | `command: flash_bee, type: 1/2/3` | ✅ / ✅ / ⚠️ |
| Asientos calefacción | `control/seats/heat` | `command: seats_heat, masterSwitch/masterLevel` o `copilotSwitch/copilotLevel` | ⚠️ |
| Asientos ventilación | `control/seats/wind` | `command: seats_wind, …` | ⚠️ |
| Volante | `control/steering-wheel/heat` | `command: steering_wheel_heating, open` | ⚠️ |
| Desempañado | `control/defrost` | `command: defrost, enabled` | ❌ no compatible con el S05 (02-10-2026) |
| Puertas (PIN) | `control/doors` | `command: lock, open` (`open: true` = desbloquear) | ⚠️ |
| Ventanillas (PIN) | `control/windows` | `command: window, open, openType: 10` → **entreabrir** (ventilar) o cerrar todas | ✅ (cerrar exige coche apagado: 1032) |
| Maletero (PIN) | `control/trunk` | `command: trunk, open` | ⚠️ |
| Plan de carga: añadir | `charge/add-plan` (serie tipo 2) | `command: add_charge_plan, startTime "HHMM", endTime "HHMM" (sin él = sin hora de fin), endSwitch 1/0, planType 1, timeFormat 1, timeZone "GMT+01:00"` | ⚠️ (Deepal Alternative 1.9) |
| Plan de carga: borrar | `charge/delete-plan` (serie tipo 2) | `command: delete_charge_plan, planId` | ⚠️ (ídem) |

**Plan de carga** (2.6.0b18): se lee en el REST, `charge.chargePlanList`
(lista de `{planId, startTime, endTime, isValid, timeZone…}`; un historial,
con planes viejos inactivos). El S05 no acepta `modify-plan`: un plan se
sustituye (borrar los activos + añadir) y se apaga borrándolo. En el PHEV el
plan con id `1` es el de la app o el coche: ni se apaga ni se borra desde
fuera (`HW_1_1_01_001`). El id no es único: en el PHEV manda la primera
entrada de la lista, y de las que tienen id `1` solo cuenta la primera (Deepal
Alternative 1.10). Al apagar se relee la lista para confirmarlo. Mínimo 30 minutos. Ver `telemetry/charge_plan.py`.

Asientos: para **apagar**, `switch: 0` **sin** nivel (un nivel 0 lo rechaza el
servidor con `COMMON_1_1_01_005`).

### PIN de control remoto

1. `security-code/get-status` → `retryQuantity` (si es 0, no se intenta).
2. `security-code/check-code` con `safeCode` (PIN cifrado RSA) → `rcToken`.
3. El `rcToken` se reutiliza; si el servidor lo rechaza **con un código** (y no
   es un 5xx), se pide otro una vez. Con un 5xx o sin código no se repite: la
   orden pudo llegar al coche.
4. **Solo** puertas, ventanillas y maletero llevan `rcToken`. Ponerlo en los
   demás provoca `COMMON_1_1_01_008`.

## Códigos de error conocidos

| Código | Significado | Qué hace la integración |
| --- | --- | --- |
| `APP_1_1_02_003…006`, `CAC_1_1_01_045`, `46000` | Sesión expulsada | Renovar; si falla, pedir volver a entrar |
| `APIGW_-1_7_01_004`, `APIGW_1_7_02_001` | Token de la pasarela CA caducado | Renovar y reintentar MQTT |
| `CAC_1_1_01_033` | Demasiados códigos pedidos | Avisar y esperar |
| `HW_1_1_01_047` | Demasiados intentos de PIN | Avisar |
| `APP_1_1_05_001` al enviar una orden | Coche dormido o sin conexión | Avisar y proponer "Actualizar datos" para despertarlo |
| `resultCode 1032` | La orden exige el coche apagado ("Power is not off") | Avisar |
| `HW_1_1_01_073` / `074` | PIN caducado / no creado | Avisar: revisar en la app |
| `COMMON_1_1_01_001` en `serial-no/get` | Clave de firma no registrada | Pedir volver a iniciar sesión |

## Claves MQTT sin interpretar (candidatas)

Llegan del S05 pero aún no se sabe qué significan. Usa las capturas
([depuracion.md](depuracion.md)) para descubrirlas.

- **Carga:** `chargeCoverStatus`, `chargeSystemStatus`, `powerBatteryStatus`, `powerBatteryBreakStatus`.
- **Clima:** `airRecycleStatus`, `airPurifierStatus`.
- **Carrocería:** `skyWindowDegree`, `spoilerPosition`, `spoilerMovement`.
- **Llave y accesos:** `keyLowPower`, `keylessEntryStartSystemStatus`, `unlockKeyDrivingStatus`, `reverseRadarStatus`.
- **Luces:** `frontFoglamp`, `rearFoglamp`, `brakeLightStatus`.
- **Testigos del cuadro:** `absLightStatus`, `airBagLightStatus`, `batt12VLightStatus`, `brakeFluidLightStatus`, `epbLightStatus`, `epsLightStatus`, `espLightStatus`, `tpmsLightStatus`, `powerLimitLightStatus`… (con el coche recién circulando, `aebLightStatus`, `accStatus`, `ldwStatus` aparecieron a 1: probablemente "sistema activo", no avería).
- **No sirven:** `…WindowDegree` (movimiento del cristal, vuelve a 0 al parar).
- **No llegan nunca en el S05 por MQTT:** temperatura exterior, velocidad, km de ayer, km del trayecto, temperatura de neumáticos.
