# Mapa de Netfree

Revision: 2026-12-04. Estado de servicios observado en la VPS personal; no es un valor
que se imponga automaticamente a otras instalaciones.

## Componentes usados actualmente

| Componente | Fuente / recursos | Funcion |
| --- | --- | --- |
| Instalador | `netfree.sh`, `lista-arq` | Instalar el panel y copiar sus modulos |
| Panel | `install/menu`, `usercodes`, `verifi`, `monitor`, `autodes`, `style` | Cuentas, menus y tareas auxiliares |
| SSH/TLS | `ZETA/sshd`, rutinas SSL del menu, `onssl.sh` | Transporte SSH protegido con Stunnel |
| BadVPN | `ArchivosUtilitarios/badvpn-udpgw`, `SCRIPTMOD/test/badvpn-master.zip` | Reenvio UDP para clientes SSH compatibles |
| Monitor web | `SCRIPT-8.4/Utilidad/monitor.sh`, `estilos.css` | Mostrar estado de servicios |
| Fail2ban | `install/fai2ban.sh` | Proteccion de autenticacion |

## Opcionales que conservan dependencias

| Ruta | Uso |
| --- | --- |
| `install/hysteria2.py` | Instalar/gestionar Hysteria 2; detenido y deshabilitado en esta VPS |
| `install/update_v2ray.py`, `install-v2ray.sh`, `go.sh`, `multi-v2ray-x/` | Motor V2Ray y su gestor; detenido y deshabilitado |
| `assets/v2ray/v2ray-linux-64.zip` | Paquete antiguo que aun usa la ruta de instalacion con argumentos de `go.sh`; el actualizador sin argumentos usa releases oficiales |
| `BIN/BINARIOS/UDP/ZipVPN/udp-x64_v1.bin`, `UDP/autSSH` | Opcion UDP-ZIVPN |
| `BIN/BINARIOS/udp-*.bin`, `evozi/` | Recursos de protocolos UDP opcionales |
| `SCRIPTMOD/SLOWDNS/`, `install/slowdns.sh` | Tunel DNS |
| `docs.google/psiphond` | Opcion Psiphon; el nombre de carpeta es heredado y sigue referenciado |
| `SCRIPTMOD/Reiniciar/reboot`, `SCRIPTMOD/jesus` | Opciones WebSocket; son binarios, no scripts de reinicio auditados |
| `ZETA/sha/`, `libsodium/`, `shadowsocks_install/` | Instaladores y recursos Shadowsocks |
| `vendor/shellbot/ShellBot.sh`, `install/ADMbot.sh` | Biblioteca y modulo de administracion Telegram |
| `Repositorios/` | Listas descargadas por version del sistema; se conservan las ramas referenciadas por el instalador |

No se borran componentes solo por estar apagados: sus opciones aun los descargan o
los usan. Antes de retirar una opcion hay que quitar tambien su instalador y referencias.
Los creditos, encabezados y licencias de bibliotecas de terceros deben conservarse.

## Limpieza realizada

- Instalador renombrado a `netfree.sh`; enlaces propios apuntan a `robertfenyiner/Netfree`.
- Funcion compartida de puertos y sus llamadas renombradas a `netfree`.
- Biblioteca ShellBot movida a `vendor/shellbot/`; ZIP V2Ray movido a `assets/v2ray/`.
- Eliminado el binario externo de acceso root que ya no se ejecutaba.
- Eliminados ZipVPN v2 y tres plantillas sin referencias, y la lista Ubuntu 14.04 que no estaba admitida por el selector.
- Eliminados `backsocz` y `blockBT.sh`: eran paginas HTML, no herramientas ejecutables.
  TCP bypass informa que el paquete no esta disponible; el firewall integrado se actualiza con el panel.
- Eliminadas credenciales Cloudflare heredadas incrustadas. La funcion de subdominios
  exige configuracion propia mediante `NETFREE_CF_EMAIL`, `NETFREE_CF_ZONE_ID`,
  `NETFREE_CF_API_KEY` y `NETFREE_CF_DOMAIN`; no se guardan valores en Git.
- Eliminado un bloque de notificacion de instalacion que solo contenia llamadas comentadas.
- Corregido el monitor: ya no reinicia servicios deshabilitados o no instalados. Se
  verifico con pruebas de servicio activo, fallo de servicio habilitado y servicio deshabilitado.
- Se conserva el historial Git; retirar archivos del arbol actual no reduce el historial descargado.

## Limites

La revision comprobo referencias locales, sintaxis y compatibilidad de los archivos
desplegados. No ejecuto instaladores opcionales ni comprobo todos sus servicios de extremo
a extremo. OpenVPN y varios recursos heredados son binarios opacos. La descarga de
software externo de terceros sigue necesitando una revision separada.

ShellCheck encontro incidencias heredadas en los scripts revisados. Los cambios no
aumentaron los conteos por codigo y severidad frente a la revision anterior; esto no
significa que el proyecto este libre de errores de ShellCheck ni sea una auditoria completa.

No se regeneran ni se copian archivos de autenticacion del servidor durante esta limpieza.
No ejecutar el instalador completo sobre la VPS actual para aplicar estos cambios.
