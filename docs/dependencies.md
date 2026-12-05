# Dependencias de Netfree

## Inventario de solo lectura

```bash
python3 tools/check_dependencies.py
```

El inventario comprueba presencia de ejecutables y versiones de Python. No instala
paquetes, no abre perfiles o credenciales y no inicia servicios. La presencia de un
binario no demuestra que su protocolo este configurado o funcione de extremo a extremo.

En la VPS revisada, todos los ejecutables de `active_transport` y `administration`
estan presentes. El transporte usado sigue siendo SSH + Stunnel + BadVPN. Python 3
es 3.10.12. La comprobacion posterior del tunel recibe el banner SSH a traves de TLS.

| Dependencia opcional ausente | Efecto y tratamiento |
| --- | --- |
| `python` / `python2` | `install/python.py` usa sintaxis Python 2 (`thread`, `print` sin parentesis). No debe darse por funcional al activarlo. Requiere una migracion separada a Python 3 y pruebas de protocolo; no es necesario para SSH/TLS + BadVPN. |
| `dropbear`, `squid`, `openvpn`, `wg` | Modulos apagados y no instalados. Su ausencia no es un fallo de la conexion actual. Sus instaladores opcionales no se han ejecutado en esta revision. |
| `qrencode` | Utilidad opcional para generar QR; no se necesita para transportar trafico. |
| `trans` | Traduccion opcional; el panel conserva el texto original cuando no esta disponible. |

V2Ray, Xray e Hysteria tienen ejecutables, pero eso no acredita configuraciones
validas. V2Ray e Hysteria siguen inactivos y deshabilitados por decision del usuario.
No se instalaron dependencias para intentar activar todos los modulos.

## Rutas antiguas corregidas

Los dos instaladores opcionales de V2Ray solicitan Python 3 y pip al gestor de paquetes
del sistema y comprueban su disponibilidad. Ya no descargan y ejecutan un instalador
Python externo ni alteran variables del shell del panel mediante `source` de una
descarga. Esta revision cambia el codigo futuro; no ejecuta apt, yum, dnf o pip en la VPS.

El panel descarga el instalador V2Ray a un temporal, exige respuesta HTTP correcta,
archivo no vacio y sintaxis Bash valida, y lo ejecuta como proceso hijo. El temporal
se elimina tanto en exito como en fallo. Esto no verifica autenticidad criptografica
del contenido remoto: su origen sigue siendo el repositorio configurado.

Los perfiles se editan como texto; no se ejecuta su contenido al terminar el instalador.
La codificacion necesaria se exporta explicitamente. Si falla una dependencia, la
sincronizacion de hora o la inicializacion del perfil, el flujo no anuncia exito.
Una desinstalacion fallida no se convierte en una instalacion.

## Estado y consumidores dinamicos

El estado de tiempos conserva el formato historico `TIMEUS[usuario]='300'`, pero el
panel lo interpreta como datos con claves y numeros admitidos, sin `source` ni `eval`.
Se conservan arrays compartidos con el bot aunque ShellCheck no vea todos sus usos.
No se leen archivos reales de usuarios para ejecutar estas pruebas.

La antigua lectura ejecutable de `pid-vps-mx` no tiene consumidor `PID[...]` en el
proyecto; el panel conserva la creacion compatible del archivo sin ejecutarlo.
El controlador de desbloqueo no usa esos dos estados y deja de cargarlos en su fuente.
Los controladores de sesiones instalados no se sustituyen en caliente.

## Limites de la revision

Quedan 130 advertencias ShellCheck; 85 son variables aparentemente sin uso. Algunas
son API compartida o referencias generadas de ShellBot; otras necesitan pruebas del
modulo correspondiente. Tambien quedan rutas antiguas de instalacion y avisos del
bot que no se han reescrito sin comprobar su contrato. No se silencian reglas y no
se declara una auditoria exhaustiva ni compatibilidad de todos los protocolos.

Referencias de la skill bash-script-validator:

- `docs/shellcheck-reference.md` -> `SC2046: Quote Command Substitutions`.
- `docs/common-mistakes.md` -> `1. Unquoted Variables` -> `Solution`.
- `docs/common-mistakes.md` -> `9. Using eval Unsafely` -> `Solution`.
- `docs/common-mistakes.md` -> `17. Incorrect Exit Codes`.

La aplicacion a estado no ejecutable (SC1090), variables compartidas (SC2034), arrays
(SC2048) y etiquetas ausentes (SC2154) se justifica con estas pautas generales y las
pruebas de consumidores, no con una subseccion especifica inexistente en la referencia.
