# Revision de advertencias

Revision del 2026-12-04, partiendo de 729 advertencias de ShellCheck en 56 fuentes Bash.
No se desactivaron reglas para reducir el contador.

Resultado: **0 errores y 245 advertencias** (484 menos), con 2496 informativos y
1210 avisos de estilo. La suite completa tiene **30 pruebas aprobadas**.

## Correcciones comprobadas

- Separadas 181 declaraciones locales y asignaciones de comandos para no ocultar su estado
  de salida. Se conservan alcance local y argumentos de las funciones.
- Accesos escalares a arrays especiales de Bash (`FUNCNAME`, `BASH_REMATCH`, `BASH_LINENO`)
  expresan explicitamente el elemento cero, conservando su comportamiento.
- Las listas de usuarios se cargan por lineas, sin expansion de comodines, con indice cero
  reservado. Los listados omiten ese elemento y detectan correctamente la lista vacia.
- La seleccion de menus acepta solamente numeros dentro del rango y termina si se cierra
  la entrada. No interpreta patrones de grep ni modifica el contador del menu padre.
- Las etiquetas de opciones se separan con `read -a`, sin expandir nombres de archivos.
- Corregidas comparaciones literales de versiones y opciones; rutas, nombres de interfaz,
  salidas de comandos y documentos JSON escalares se mantienen en un solo argumento.
- Corregidos programas awk con comillas mal colocadas y lecturas de puertos con llaves
  literales. Se conserva la semantica de las listas de procesos sin convertirlas a un solo PID.
- Eliminadas alternativas repetidas del selector de archivos del instalador que apuntaban
  al mismo destino; se conserva el manifiesto y el enrutamiento de todos sus archivos.
- Corregidas redirecciones de salida y mensajes con variables inexistentes; contadores de
  conexiones usan nombres locales propios para no alterar arrays de otros menus.

## Criterio para las pendientes

Se mantienen los avisos que necesitan contexto adicional o pruebas aisladas antes de
cambiar su semantica: variables globales compartidas con modulos externos, referencias
dinamicas de ShellBot, `source` de estado de controladores y expansiones que son listas
de argumentos/procesos. Los avisos de estilo e informativos se cuentan por separado.

No se eliminaron variables solo porque ShellCheck no vea su consumidor y no se reescribieron
operaciones que pueden cerrar sesiones activas para obtener un contador artificialmente cero.
Los controladores de sesiones activos no se reinician ni se actualizan en caliente en esta
pasada. Sus cambios de fuente quedan versionados para una actualizacion controlada.

## Validacion

```bash
python3 tools/check_shell.py
python3 tools/check_repository.py
python3 -m unittest discover -s tools -p 'test_*.py'
```

Las pruebas usan entradas simuladas y carpetas temporales, sin cuentas reales, red ni
comandos de servicios. Incluyen seleccion invalida/EOF, indices de usuarios, literalidad
de comodines y lectura de puertos, ademas de las pruebas anteriores del panel y rollback.

La aplicacion de los archivos administrativos no requiere reiniciar o reconfigurar SSH,
Stunnel o BadVPN. Los modulos opcionales no se instalan ni se activan para ejecutar el analisis.

Referencias: skill bash-script-validator, `docs/shellcheck-reference.md` (SC2155, SC2046)
y `docs/common-mistakes.md` (variables sin comillas y estado de salida de comandos).
