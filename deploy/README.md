# Netfree en casa: perfil aislado para Cloudflare

Este perfil despliega el transporte VMess sobre WebSocket y TLS para probarlo desde
un cliente compatible, por ejemplo el modo V2Ray de HTTP Injector. Cloudflare termina
TLS en el dominio propio y conecta por Tunnel al servicio WebSocket local.

Es un perfil nuevo del repo, no la ejecucion del instalador legacy completo sobre el
host. No cambia el SSH administrativo, el firewall ni los otros proyectos. Los menus
legacy, SSH/Stunnel y BadVPN no son el transporte de esta prueba y no se presentan
como instalados o compatibles en contenedor. La VPS anterior conserva su servicio.

## Requisitos

- Linux con Docker Compose y sudo disponible para Docker y las dos unidades nuevas.
- `cloudflared` con acceso autorizado a la cuenta y un subdominio propio disponible.
- Python 3.10 o posterior. El runtime usa una imagen oficial V2Fly de version explicita
  y fija su digest al descargarla; el tag inicial no implica que sea la ultima release.

## Preparacion

```bash
python3 deploy/home_lab.py init --hostname netfree.example.com
python3 deploy/home_lab.py up
python3 deploy/home_lab.py cloudflare
python3 deploy/home_lab.py test
python3 deploy/home_lab.py test-denied
python3 deploy/home_lab.py status
```

`init` crea un perfil privado una sola vez, fuera del checkout, en
`~/.local/share/netfree-home/config/netfree.vmess`. No lo imprime ni rota implicitamente.
El usuario puede descargar ese archivo por su acceso privado y usar la importacion
VMess del cliente. No incluirlo en Git, tickets, capturas ni paginas publicas.
El perfil utiliza el dominio propio como direccion, Host y SNI, puerto 443, TLS con
validacion de certificado y la ruta WebSocket indicada en el perfil.

Los JSON de servidor/cliente y la credencial de Tunnel se consumen directamente por
V2Ray/cloudflared. El instalador no lee ni publica su contenido. La credencial de
Cloudflare permanece en el directorio privado normal de cloudflared.

## Limites y pruebas

- El perfil SSL/TLS hacia SSH anterior no se reutiliza: el cliente necesita VMess/WS/TLS.
- El contenedor solo publica `127.0.0.1:18080`, sin privilegios, capacidades ni mounts
  del sistema/Docker socket. Su configuracion es de solo lectura y tiene limites de recursos.
- El proxy bloquea destinos LAN, loopback y redes privadas/Tailscale. No es una ruta
  de acceso a los otros proyectos de casa.
- Se crean un Tunnel dedicado y las unidades `netfree-home-cloudflare` y
  `netfree-home-health`. No se reutilizan ni modifican los tuneles existentes y no se
  sobrescriben registros DNS con `--overwrite-dns`.
- `/healthz` solo comprueba que el puerto del transporte esta abierto. La prueba
  autenticada usa un cliente temporal y navega por el dominio publico; comprueba que
  la salida es la de casa. Una prueba adicional exige rechazar una identidad invalida.
- Estas pruebas no miden el rendimiento desde 5G ni garantizan acceso permitido por
  el operador movil. Esa comparacion se hace posteriormente desde el telefono.

## Detener la prueba

```bash
sudo systemctl disable --now netfree-home-cloudflare netfree-home-health
sudo docker compose -p netfree-home -f ~/.local/share/netfree-home/compose.json down
```

Esto no elimina perfiles ni cambios de la cuenta Cloudflare. El registro DNS y Tunnel
dedicados pueden retirarse en Cloudflare al finalizar definitivamente la prueba.

Referencias primarias:
[Cloudflare: protocolos](https://developers.cloudflare.com/tunnel/concepts/routing/),
[V2Fly: Docker](https://github.com/v2fly/docker),
[V2Fly: WebSocket](https://guide.v2fly.org/en_US/advanced/websocket.html).

El cliente temporal de prueba usa DNS públicos únicamente dentro de su contenedor y espera una negociación SOCKS válida antes de medir navegación. No cambia el DNS del host.
