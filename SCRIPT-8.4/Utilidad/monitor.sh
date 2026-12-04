#!/bin/bash
ll="/usr/local/include/snaps" && [[ ! -d ${ll} ]] && exit
l="/usr/local/lib/sped" && [[ ! -d ${l} ]] && exit
# Directorio destino
DIR=/var/www/html

# Nombre de archivo HTML a generar
ARCHIVO=monitor.html

# Fecha actual
FECHA=$(date +'%d/%m/%Y %H:%M:%S')

# Declaraci\303\263n de la funci\303\263n
EstadoServicio() {
    local servicio="$1"
    if systemctl --quiet is-active "$servicio"; then
        echo "<p>Estado del servicio $servicio | <span class='encendido'> ACTIVO</span>.</p>" >>"$DIR/$ARCHIVO"
    elif systemctl --quiet is-enabled "$servicio"; then
        if systemctl restart "$servicio"; then
            echo "<p>Estado del servicio $servicio | <span class='encendido'> REINICIADO</span>.</p>" >>"$DIR/$ARCHIVO"
        else
            echo "<p>Estado del servicio $servicio | <span class='detenido'> ERROR AL REINICIAR</span>.</p>" >>"$DIR/$ARCHIVO"
        fi
    else
        echo "<p>Estado del servicio $servicio | <span class='detenido'> DESHABILITADO O NO INSTALADO</span>.</p>" >>"$DIR/$ARCHIVO"
    fi
}

# Comienzo de la generaci\303\263n del archivo HTML
# Esta primera parte constitute el esqueleto b\303\241sico del mismo.
echo "
<!DOCTYPE html>
<html lang='es'>
<head>
  <meta charset='UTF-8'>
  <meta name='viewport' content='width=device-width, initial-scale=1.0'>
  <meta http-equiv='X-UA-Compatible' content='ie=edge'>
  <title>Monitor de Servicios Netfree</title>
  <link rel='stylesheet' href='estilos.css'>
</head>
<body>
<h1>Monitor de Servicios Netfree</h1>
<p id='ultact'>Ultima actualizacion: $FECHA</p>
<hr>
" >$DIR/$ARCHIVO
# Servicios a chequear (podemos agregar todos los que deseemos

# An optional list contains service names only; never source this file as shell code.
if [[ -f /etc/netfree/monitor-services ]]; then
    while IFS= read -r monitored_service; do
        case "$monitored_service" in
            ssh|dropbear|stunnel4|squid|squid3|apache2|v2ray) EstadoServicio "$monitored_service" ;;
        esac
    done </etc/netfree/monitor-services
else
    for monitored_service in v2ray ssh dropbear stunnel4 squid apache2; do
        EstadoServicio "$monitored_service"
    done
fi
on="<span class='encendido'> ACTIVO " && off="<span class='detenido'> DESACTIVADO | REINICIANDO "
[[ $(ps x | grep badvpn | grep -v grep | awk '{print $1}') ]] && badvpn=$on || badvpn=$off
echo "<p>Estado del servicio badvpn |  $badvpn </span>.</p> " >>$DIR/$ARCHIVO

#SERVICE BADVPN
PIDVRF3="$(ps aux | grep badvpn | grep -v grep | awk '{print $2}')"
if [[ -z $PIDVRF3 ]]; then
	screen -dmS badvpn2 /bin/badvpn-udpgw --listen-addr 127.0.0.1:7300 --max-clients 1000 --max-connections-for-client 10
	NOM=$(less /etc/VPS-MX/controlador/nombre.log) >/dev/null 2>&1
	NOM1=$(echo $NOM) >/dev/null 2>&1
	IDB=$(less /etc/VPS-MX/controlador/IDT.log) >/dev/null 2>&1
	IDB1=$(echo $IDB) >/dev/null 2>&1
	KEY="xxxxxx"
	URL="https://api.telegram.org/bot$KEY/sendMessage"
	MSG="\342\232\240\357\270\217 _AVISO DE VPS:_ *$NOM1* \342\232\240\357\270\217\342\235\227\357\270\217 _Protocolo_ *[ BADVPN ]* _con Fallo_ \342\235\227\357\270\217 \360\237\233\240 _-- Reiniciando Protocolo_ -- \360\237\233\240 "
	# curl -s --max-time 10 -d "chat_id=$IDB1&disable_web_page_preview=true&parse_mode=markdown&text=$MSG" $URL
else
	for pid in $(echo $PIDVRF3); do
		echo ""
	done
fi

#SERVICE PYTHON DIREC
ureset_python() {
	for port in $(cat /etc/VPS-MX/PortPD.log | grep -v "nobody" | cut -d' ' -f1); do
		PIDVRF3="$(ps aux | grep pydic-"$port" | grep -v grep | awk '{print $2}')"
		if [[ -z $PIDVRF3 ]]; then
			screen -dmS pydic-"$port" python /etc/VPS-MX/protocolos/python.py "$port"
			NOM=$(less /etc/VPS-MX/controlador/nombre.log) >/dev/null 2>&1
			NOM1=$(echo $NOM) >/dev/null 2>&1
			IDB=$(less /etc/VPS-MX/controlador/IDT.log) >/dev/null 2>&1
			IDB1=$(echo $IDB) >/dev/null 2>&1
			KEY="xxxxxx"
			URL="https://api.telegram.org/bot$KEY/sendMessage"
			MSG="\342\232\240\357\270\217 _AVISO DE VPS:_ *$NOM1* \342\232\240\357\270\217\342\235\227\357\270\217 _Protocolo_ *[ PyDirec: $port ]* _con Fallo_ \342\235\227\357\270\217 \360\237\233\240 _-- Reiniciando Protocolo_ -- \360\237\233\240 "
			# curl -s --max-time 10 -d "chat_id=$IDB1&disable_web_page_preview=true&parse_mode=markdown&text=$MSG" $URL
		else
			for pid in $(echo $PIDVRF3); do
				echo ""
			done
		fi
	done
}

#SERVICE PY+SSL

ureset_pyssl() {
	for port in $(cat /etc/VPS-MX/PySSL.log | grep -v "nobody" | cut -d' ' -f1); do
		PIDVRF3="$(ps aux | grep pyssl-"$port" | grep -v grep | awk '{print $2}')"
		if [[ -z $PIDVRF3 ]]; then
			screen -dmS pyssl-"$port" python /etc/VPS-MX/protocolos/python.py "$port"
			NOM=$(less /etc/VPS-MX/controlador/nombre.log) >/dev/null 2>&1
			NOM1=$(echo $NOM) >/dev/null 2>&1
			IDB=$(less /etc/VPS-MX/controlador/IDT.log) >/dev/null 2>&1
			IDB1=$(echo $IDB) >/dev/null 2>&1
			KEY="xxxxxx"
			URL="https://api.telegram.org/bot$KEY/sendMessage"
			MSG="\342\232\240\357\270\217 _AVISO DE VPS:_ *$NOM1* \342\232\240\357\270\217\342\235\227\357\270\217 _Protocolo_ *[ PyDirec: $port ]* _con Fallo_ \342\235\227\357\270\217 \360\237\233\240 _-- Reiniciando Protocolo_ -- \360\237\233\240 "
			# curl -s --max-time 10 -d "chat_id=$IDB1&disable_web_page_preview=true&parse_mode=markdown&text=$MSG" $URL
		else
			for pid in $(echo $PIDVRF3); do
				echo ""
			done
		fi
	done
}

ureset_python
ureset_pyssl

pidproxy3=$(ps x | grep -w "python.py" | grep -v "grep" | awk -F "pts" '{print $1}') && [[ ! -z $pidproxy3 ]] && P3="<span class='encendido'> ACTIVO " || P3="<span class='detenido'> DESACTIVADO | REINICIANDO "
echo "<p>Estado del servicio PythonPort |  $P3 </span>.</p> " >>$DIR/$ARCHIVO
#LIBERAR RAM,CACHE
#sync ; echo 3 > /proc/sys/vm/drop_caches ; echo "RAM Liberada"
# Finalmente, terminamos de escribir el archivo
echo "
</body>
</html>" >>$DIR/$ARCHIVO
