# Correcciones de codigo heredado

Revision de 2026-12-04. Cambios de fuentes y herramientas administrativas; no requiere
reinstalar el panel ni reiniciar SSH, Stunnel o BadVPN.

## Fallos corregidos

- Arrays de usuarios recorridos como elementos separados, sin expansion accidental de
  comodines; comprobacion correcta de listas vacias.
- Comparaciones numericas de argumentos/versiones, asignaciones SSR y errores de
  interpolacion en varios instaladores opcionales.
- SlowDNS lee sus puertos como texto, sin confundir sustitucion de comandos con aritmetica.
- Listados de archivos usan globs y comprueban archivos existentes; admiten nombres con espacios.
- Eliminado el codigo residual de limpieza de RAM y los cambios de cache/swap al abrir el menu.
- Retirado un bloqueo heredado que podia sobrescribir comandos y borrar `/etc/VPS-MX`.
- La traduccion ya no ejecuta `texto-mx` con `source`: cache de datos en base64, sin
  descargas automaticas de codigo al abrir el menu y con timeout del traductor.
- Los instaladores/actualizadores usan directorios temporales propios en vez de reutilizar
  y borrar `$HOME/install`. Se retiran permisos administrativos `777` y cambios automaticos
  de la politica global de sesiones de Bash.
- 105 cambios de directorio sin comprobacion ahora abortan si falla `cd`, antes de ejecutar
  descargas, compilaciones o borrados en una carpeta equivocada.
- El selector del monitor guarda servicios en un archivo de datos con nombres permitidos.
  No modifica scripts mediante numeros de linea ni borra lineas del auxiliar SSH.
- El actualizador del gestor V2Ray no restaura reglas globales de firewall ni modifica rc-local.
- La herramienta de puertos SSH valida el candidato antes de instalarlo, conserva las demas
  directivas y restaura el archivo anterior si falla la recarga. Esta ruta se probo con un
  servicio simulado, sin ejecutar una recarga real de SSH.
- El actualizador del motor V2Ray conserva el estado detenido, verifica el checksum y restaura
  los binarios inmediatamente anteriores ante un fallo. No habilita el servicio.

## Comprobaciones reproducibles

```bash
python3 tools/check_repository.py
python3 tools/check_shell.py
python3 -m unittest discover -s tools -p 'test_*.py'
```

Las pruebas usan carpetas temporales y servicios simulados. Cubren cache no ejecutable,
traducciones, checksum y rollback de V2Ray, respeto de servicios deshabilitados, validacion y
rollback de puertos SSH, y ausencia de operaciones automaticas de RAM/swap o bloqueo destructivo.

ShellCheck se ejecuta directamente porque el wrapper de la skill local no esta instalado.
La linea base completa era: 56 fuentes Bash, 138 errores, 830 advertencias, 2532 informativos
y 1203 avisos de estilo. El informe actual lo genera `tools/check_shell.py`; no se silenciaron
diagnosticos para aparentar que se corrigieron.

Resultado al publicar esta revision: **0 errores, 729 advertencias, 2518 informativos y
1227 avisos de estilo**, en las mismas 56 fuentes Bash. Las 15 pruebas automatizadas pasan.

## Limites de esta revision

Eliminar los errores de ShellCheck no certifica la seguridad ni el funcionamiento de todos
los instaladores. Quedan advertencias/informativos de codigo heredado, expansiones sin comillas,
variables compartidas y estilo. No se reescriben masivamente porque requieren revisar el flujo
de cada modulo y probarlo en una VPS aislada antes de cambiar su comportamiento.

Las dependencias y binarios opacos, los modulos opcionales sin uso y los instaladores de
terceros siguen necesitando validacion independiente. Esta revision no los activa ni publica
perfiles de cliente y no realiza una actualizacion de paquetes del sistema.

Referencias de correccion utilizadas: skill bash-script-validator, `docs/common-mistakes.md`
(variables sin comillas y comprobacion de errores de comandos) y `docs/shellcheck-reference.md`
(severidades y diagnosticos por codigo).
