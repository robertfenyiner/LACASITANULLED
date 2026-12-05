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

## Segunda ronda: pruebas aisladas de las 245 pendientes

Resultado actual: **0 errores, 190 advertencias, 2465 informativos y 1210 de estilo**
en las mismas 56 fuentes Bash. Se corrigieron 55 advertencias adicionales sin
desactivar reglas. La suite pasa de 30 a **46 pruebas**. Estos contadores no
significan que todos los modulos opcionales hayan sido auditados o probados en uso.

Cambios comprobados:

- Las listas de puertos/reglas usan `read -a` y no expanden comodines del disco.
  La validacion IPv4 de HAProxy mantiene el separador IFS del llamador.
- Las expresiones de CentOS y puertos se pasan literalmente a grep. Se corrigieron
  las comillas de las pantallas SSR y el formato de los contadores numericos.
- La desactivacion de BadVPN tenia `awk '{print $1'}`; ahora usa un vector de PID,
  igual que otras tres rutas de detencion. El helper rechaza valores no numericos,
  PID 0/1 y el shell actual, y no llama a kill si la lista esta vacia. Las pruebas
  sustituyen kill por una funcion local: no se senalizan procesos reales.
- ShellBot diferencia la respuesta escalar de los campos en array. Sus constructores
  JSON conservan los campos opcionales y la concatenacion. La lectura JSON y el
  parser largo getopt propagan errores en vez de ocultarlos con `local`.
- Squid ya no intenta borrar cuatro rutas `_tmp*` nunca definidas ni ejecutar un
  traductor para pintar el estado. Se retiraron referencias a etiquetas inexistentes.
- El arranque futuro del bot usa `install/bot_config.py`: configuracion JSON privada
  root 0600 en directorio 0700 y unidad sin credenciales. El lanzador pasa datos por
  entorno y un adaptador inicial mantiene la interfaz antigua del script, sin
  incluir secretos en los argumentos del proceso. Se probaron permisos, caracteres
  especiales, datos invalidos, argumentos antiguos y la unidad con systemd-analyze.
  Las pruebas usan datos ficticios y directorios temporales, nunca configuracion real.
- En el controlador `verifi` se separaron acumuladores y asignaciones asociativas;
  tambien se corrigio el `#` pegado a la duracion de sleep. Esta fuente queda solo
  versionada: no se reemplaza el controlador activo ni se ejecuta su bucle en pruebas.

Las 190 pendientes siguen necesitando revision de consumidores dinamicos y modulos
opcionales: 123 son variables que el analizador considera sin uso, 18 corresponden
a source dinamico y las demas a expansiones, referencias y argumentos heredados.
No se borran variables compartidas ni se silencian avisos para forzar el cero.

Despliegue limitado a ocho archivos administrativos, comparados byte a byte con la
version previa antes de reemplazarlos atomicamente y con copia privada de respaldo.
Sin cambios de configuracion, kernel, firewall, puertos ni reinicios/recargas de
servicios. SSH, Stunnel y BadVPN conservan su funcionamiento. V2Ray y Hysteria siguen
deshabilitados; no se inicia el bot. La biblioteca y modulos opcionales se publican
en el repositorio sin activar sus instaladores. Los controladores activos siguen
en su version instalada para preservar las sesiones.

## Tercera ronda: dependencias y 190 advertencias

Resultado actual: **0 errores, 130 advertencias, 2449 informativos y 1188 de estilo**
en las mismas 56 fuentes Bash. Son 60 advertencias menos; no se desactivaron reglas.
La suite suma **61 pruebas**. [Dependencias y pendientes](dependencies.md) documenta
la diferencia entre binarios presentes y protocolos realmente comprobados.

Se revisaron consumidores del estado y variables antes de retirar asignaciones sin
uso: lecturas de RAM/version/arquitectura duplicadas, estados de pantallas retiradas,
campos OpenVPN no utilizados y constantes internas. Las pausas de instaladores
conservan lectura en subshell y descarte de salida, sin guardar un byte que nadie usa.
Las variables compartidas con ShellBot no se borran solo para reducir el contador.

El panel carga los tiempos con un parser de datos y deja de ejecutar los archivos
de estado. Se verificaron valores validos, duplicados, ultima linea sin salto, nombres
admitidos, archivos maliciosos, creacion privada y rechazo de enlaces simbolicos.
La nueva comprobacion de puertos compara campos y valida limites, manteniendo los
prefijos de servicio de lsof; no cambia ni abre ningun puerto durante las pruebas.
ShellBot conserva argumentos literales al ejecutar reglas previamente configuradas.

Los instaladores opcionales de V2Ray usan dependencias del gestor del sistema, validan
las descargas temporales y propagan fallos sin afirmar exito ni ejecutar perfiles
como codigo. Las pruebas sustituyen descargas, gestores, NTP, servicios y comandos
de protocolo por fixtures. No se ejecutaron paquetes ni sincronizacion horaria real.

Se aplican tres archivos administrativos (menu, usercodes y editor de puertos) con
comparacion exacta contra la version instalada y respaldo privado. No se reemplazan
autodes, desbloqueo, monitor ni verifi activos; sus cambios de fuente quedan en Git.
No se modifican SSH, Stunnel, BadVPN, firewall, kernel o configuraciones, ni se
reinicia o recarga ningun servicio. V2Ray, Hysteria y el bot no se activan.

## Cuarta ronda: 130 advertencias y autorizacion de reinicio

Resultado actual: **0 errores, 66 advertencias, 2399 informativos y 1157 de estilo**
en 56 fuentes Bash. Se corrigieron 64 advertencias adicionales sin desactivar reglas.
La suite suma **75 pruebas**. Los cambios de codigo no necesitan reiniciar el servidor;
no se ejecutan reinicios, paquetes ni modificaciones de configuracion durante esta ronda.

Correcciones comprobadas:

- El bot compara credenciales literalmente; los caracteres `*` y `[]` ya no actuan
  como patrones de autenticacion. Los valores vacios no autentican.
- El bot carga tiempos como datos con el mismo parser probado del panel. Se conservan
  arrays compartidos y no se ejecutan archivos de estado ni traducciones como shell.
- Siete rutas de creacion de cuentas (tres del panel, tres del controlador y una del
  bot) usaban una comprobacion de duplicados cuya salida se descartaba dentro de `$()`;
  esa prueba no podia detectar usuarios existentes. Ahora usan una consulta exacta
  `getent passwd`, probada sin leer cuentas reales ni ejecutar useradd.
- La ruta del bot deja de incluir la contrasena en el comentario publico de useradd.
  No se modifican cuentas existentes. En dos actualizaciones de contrasena opcionales
  se validan errores/resultado del hash, se usan argumentos literales y se pasa el
  dato a OpenSSL por stdin. Se mantiene el algoritmo historico de esas rutas; no se
  presenta esta revision como una modernizacion criptografica completa.
- Se corrigieron arrays/indices de comandos, traduccion y texto del bot; mensajes con
  variables inexistentes, parametros OpenVPN ausentes y el campo duration de ShellBot.
  Se preservan argumentos con espacios y comodines sin expandir archivos del disco.
- La herramienta DNS valida ambos valores y deja de ignorar el secundario. Las pruebas
  solo generan texto: no leen ni escriben el resolv.conf real ni reinician protocolos.
- El limpiador periodico V2Ray no procesa registros ni lo reinicia si esta apagado.
  Su prueba simula el estado del servicio. No se ejecuta el limpiador en la VPS.
- Se retiraron payloads de notificaciones cuyos envios estaban comentados, lecturas
  y variables sin consumidor, y el bootstrap Node 10 sin consumidores en el proyecto.

El controlador de desbloqueo se probo completo en una carpeta temporal: passwd,
registros y comandos de cuentas sustituidos por fixtures. Solo selecciona cuentas
vencidas; conserva las vigentes y las que no caducan. La prueba no toca cuentas reales.

Despliegue atomico con respaldo de los archivos administrativos y del controlador
de desbloqueo, tras validar propietario y version instalada contra Git. Los binarios
opcionales no instalados no se crean para forzar su activacion. El limitador verifi
y el supervisor autodes activos no se sustituyen ni reinician; sus cambios sin uso
quedan versionados. SSH, Stunnel, BadVPN y Fail2ban mantienen su estado, y se comprueba
el banner SSH a traves de TLS. V2Ray, Hysteria y el bot permanecen apagados.

Las 66 pendientes se distribuyen en 57 SC2034 (uso no observado), seis SC2120
(argumentos/API) y tres SC2154 (variables dinamicas). Incluyen consumidores externos,
nameref y campos generados de ShellBot, ademas de declaraciones antiguas que necesitan
seguir revisandose por funcion. No se afirma que todas sean falsos positivos ni que
los modulos opcionales esten auditados de extremo a extremo.

Referencias: `docs/common-mistakes.md` -> `1. Unquoted Variables` -> `Solution`;
`9. Using eval Unsafely` -> `Solution`; `17. Incorrect Exit Codes`.
`docs/shellcheck-reference.md` -> `SC2046: Quote Command Substitutions`.
Para SC2053/SC2206/SC2124 se aplican las mismas pautas de comillas/arrays y pruebas
de contrato; la skill instalada no incluye una subseccion especifica para cada codigo.


## Quinta ronda: 66 advertencias pendientes

Resultado: **53 advertencias, cero errores**, en 56 fuentes Bash; antes habia 66.
Se mantienen visibles los avisos: no se han deshabilitado reglas ni agregado usos
ficticios para reducir el contador. Quedan 45 SC2034, cinco SC2120 y tres SC2154.

- Cuatro modulos comprobaban/creaban herramientas al preparar protocolos.
  Ahora crean la carpeta correcta, citan su ruta y se detienen si falla mkdir.
- ShellBot.forwardMessage declaraba form_chat_id pero asignaba from_chat_id:
  la llamada filtraba su origen a una variable global y podia reutilizarlo despues.
  La variable correcta es local; las pruebas rechazan origen ausente aun cuando
  exista un valor global residual. La biblioteca se publica sin activar el bot.
- El instalador heredado go.sh identificaba arquitectura pero siempre descargaba
  el mismo archivo V2Ray amd64, incluso para Xray. Ahora rechaza esas peticiones
  incompatibles antes de tocar staging o red; mantiene la ruta de archivo local.
  El actualizador moderno sigue siendo la ruta normal sin argumentos.
- NOTIFY conserva nombre/ID/configuracion, pero no anuncia un mensaje enviado:
  su curl estaba comentado. Se retiran el payload sin consumidor y una consulta
  externa de IP que no intervenia en ninguna operacion activa.
- Retiradas lecturas/sondeos de estados sin salida ni consumidor en el resumen
  de cuentas y en dos ramas opcionales. Las pausas Enter usan read -r sin guardar
  una variable inutil; no consumen una segunda linea por una barra invertida.

Pruebas: 91 unittest aislados, bash -n y verificacion de manifiesto/rutas. Las
nuevas pruebas usan directorios temporales y curl/mkdir/errores simulados. No
ejecutan instaladores, Telegram, cuentas reales ni cambios de red.

Despliegue limitado a seis archivos administrativos con comparacion exacta
contra codex/before-warnings66-20261204 y respaldo fechado. No se reemplazan
controladores en ejecucion, no se instala la biblioteca ShellBot ausente y no
se reinician/recargan SSH, Stunnel, BadVPN, Fail2ban ni modulos opcionales.

Los restantes SC2034 incluyen namerefs/TIMEUS, campos descartados de parsers,
declaraciones antiguas del SDK y estados compartidos. SC2154 incluye arrays que
genera ShellBot al recibir actualizaciones. SC2120 incluye interfaces con
argumentos opcionales y funciones anidadas. No se consideran todos inocuos ni
imposibles de corregir: cambiar su contrato requiere pruebas de sus consumidores
dinamicos. No se borraron locales del SDK que pueden proteger el ambito de una
llamada sin haber comprobado ese contrato. Este recuento tampoco cubre las
2294 recomendaciones informativas y 1153 de estilo.

Referencias de la habilidad bash-script-validator:
- docs/common-mistakes.md -> 1. Unquoted Variables -> Solution (rutas citadas).
- docs/common-mistakes.md -> 2. Not Checking Command Success -> Solution
  (fallos de creacion y arquitectura incompatibles; aplicacion contextual).
Para SC2034/SC2120/SC2154 no hay subseccion especifica en esa referencia local;
se validaron consumidores y comportamiento mediante los fixtures descritos.
