# Revision de menus

Revision del 2026-12-04 posterior a la eliminacion de Volver duplicado en protocolos.

## Alcance

Inspeccion estatica de 215 bloques `case` en las fuentes Bash y de la presentacion de
cuentas, protocolos/herramientas, SSL/certificados, archivos online, firewall, BadVPN,
V2Ray, Check-user, Fail2ban, Squid, SlowDNS, WireGuard y SSR. No se ejecutan acciones
de instalacion, cuentas, firewall ni servicios para inspeccionar un menu. Los menus
contenidos en binarios opacos, como OpenVPN, no pueden validarse como fuentes Bash.

La diferencia de numeracion entre el menu principal de cuentas y el auxiliar `usercodes`
es intencional: el auxiliar tiene una opcion de usuario temporal. Se conservan sus teclas.
Las variantes condicionales Instalar/Desinstalar con la misma tecla no son duplicados
porque solo se muestra una segun el estado del servicio.

## Correcciones

- Archivo online ofrece `0 Volver` y acepta 0 sin tocar archivos.
  La seleccion se reinicia al abrirlo otra vez para no reutilizar la opcion anterior.
- Firewall atiende `0` como retorno en vez de mostrar entrada incorrecta.
- SSL y sus selectores de certificados muestran y atienden `0 Volver`.
- Fail2ban muestra y acepta `0 Volver`; colores usan indices definidos y el encabezado
  no afirma ser proteccion DDoS ni fija una version de paquete que puede cambiar.
- UDP-Custom muestra su estado, en vez del estado de UDP Request.
- SOCKS Libev usa la clave de estado `ss-server`, sin espacios incorrectos.
- SlowDNS muestra el estado de su unidad `slowserver`. Puede abrir su menu antes de la
  primera instalacion: los directorios se crean solo al elegir Instalar.
- Usuario temporal y Payload indican que el modulo no esta disponible si falta su script;
  el despacho comprueba su existencia antes de ejecutarlo, conservando la numeracion.
- Indicaciones de seleccion de cuentas incluyen 0 y se corrigen secuencias octales UTF-8
  que aparecian como texto en varios submenus. Se elimina un `\\t` suelto en Check-user.

## Validacion

`tools/test_menus.py` comprueba teclas unicas y un solo Volver al renderizar protocolos a
60 y 120 columnas, los retornos sin operaciones de archivos/firewall/Fail2ban, los estados
y dependencias correctos y la ausencia de teclas numericas repetidas en bloques `case`.

La suite completa tiene 22 pruebas. Se comprueba tambien sintaxis Bash y referencias del
repositorio. SSH, Stunnel y BadVPN no necesitan reinicio ni cambio de configuracion para
aplicar estas correcciones.
