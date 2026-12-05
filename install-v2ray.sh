#!/bin/bash
# Author: Jrohy
# github: https://github.com/Jrohy/multi-v2ray

#定时任务北京执行时间(0~23)

#记录最开始运行脚本的路径
BEGIN_PATH=$(pwd)

#安装方式, 0为全新安装, 1为保留v2ray配置更新
INSTALL_WAY=0

#定义操作变量, 0为否, 1为是
HELP=0

REMOVE=0

CHINESE=0

#BASE_SOURCE_PATH="https://multi.netlify.app"
BASE_SOURCE_PATH="https://raw.githubusercontent.com/robertfenyiner/Netfree/main/multi-v2ray-x"
UTIL_PATH="/etc/v2ray_util/util.cfg"

UTIL_CFG="$BASE_SOURCE_PATH/v2ray_util/util_core/util.cfg"

BASH_COMPLETION_SHELL="$BASE_SOURCE_PATH/v2ray"

CLEAN_IPTABLES_SHELL="$BASE_SOURCE_PATH/v2ray_util/global_setting/clean_iptables.sh"

#Centos 临时取消别名
[[ -f /etc/redhat-release && -z $(echo $SHELL|grep zsh) ]] && unalias -a

[[ -z $(echo $SHELL|grep zsh) ]] && ENV_FILE=".bashrc" || ENV_FILE=".zshrc"

#######color code########
RED="31m"
GREEN="32m"
BLUE="36m"

colorEcho(){
    COLOR=$1
    echo -e "\033[${COLOR}${*:2}\033[0m"
}

#######get params#########
while [[ $# -gt 0 ]];do
    key="$1"
    case $key in
        --remove)
        REMOVE=1
        ;;
        -h|--help)
        HELP=1
        ;;
        -k|--keep)
        INSTALL_WAY=1
        colorEcho ${BLUE} "keep config to update\n"
        ;;
        --zh)
        CHINESE=1
        colorEcho ${BLUE} "安装中文版..\n"
        ;;
        *)
                # unknown option
        ;;
    esac
    shift # past argument or value
done
#############################

help(){
    echo "bash v2ray.sh [-h|--help] [-k|--keep] [--remove]"
    echo "  -h, --help           Show help"
    echo "  -k, --keep           keep the config.json to update"
    echo "      --remove         remove v2ray,xray && multi-v2ray"
    echo "                       no params to new install"
    return 0
}

removeV2Ray() {
    #卸载V2ray脚本
 #   bash <(curl -L -s https://multi.netlify.app/go.sh) --remove >/dev/null 2>&1
 bash <(curl -L -s https://raw.githubusercontent.com/robertfenyiner/Netfree/main/go.sh) --remove >/dev/null 2>&1
    rm -rf /etc/v2ray >/dev/null 2>&1
    rm -rf /var/log/v2ray >/dev/null 2>&1

    #卸载Xray脚本
 #   bash <(curl -L -s https://multi.netlify.app/go.sh) --remove -x >/dev/null 2>&1
 bash <(curl -L -s https://raw.githubusercontent.com/robertfenyiner/Netfree/main/go.sh) --remove -x >/dev/null 2>&1
    rm -rf /etc/xray >/dev/null 2>&1
    rm -rf /var/log/xray >/dev/null 2>&1

    #清理v2ray相关iptable规则
    bash <(curl -L -s $CLEAN_IPTABLES_SHELL)

    #卸载multi-v2ray
    pip uninstall v2ray_util -y
    rm -rf /usr/share/bash-completion/completions/v2ray.bash >/dev/null 2>&1
    rm -rf /usr/share/bash-completion/completions/v2ray >/dev/null 2>&1
    rm -rf /usr/share/bash-completion/completions/xray >/dev/null 2>&1
    rm -rf /etc/bash_completion.d/v2ray.bash >/dev/null 2>&1
    rm -rf /usr/local/bin/v2ray >/dev/null 2>&1
    rm -rf /etc/v2ray_util >/dev/null 2>&1
    rm -rf /etc/profile.d/iptables.sh >/dev/null 2>&1
    rm -rf /root/.iptables >/dev/null 2>&1

    #删除v2ray定时更新任务
    crontab -l|sed '/SHELL=/d;/v2ray/d'|sed '/SHELL=/d;/xray/d' > crontab.txt
    crontab crontab.txt >/dev/null 2>&1
    rm -f crontab.txt >/dev/null 2>&1

    if [[ ${PACKAGE_MANAGER} == 'dnf' || ${PACKAGE_MANAGER} == 'yum' ]];then
        systemctl restart crond >/dev/null 2>&1
    else
        systemctl restart cron >/dev/null 2>&1
    fi

    #删除multi-v2ray环境变量
    sed -i '/v2ray/d' ~/$ENV_FILE
    sed -i '/xray/d' ~/$ENV_FILE
    # The edited profile is applied on the next login; do not execute it here.

    RC_SERVICE=`systemctl status rc-local|grep loaded|egrep -o "[A-Za-z/]+/rc-local.service"`

    RC_FILE=`cat $RC_SERVICE|grep ExecStart|awk '{print $1}'|cut -d = -f2`

    sed -i '/iptables/d' ~/$RC_FILE

    colorEcho ${GREEN} "	\e[91m\e[43mV2RAY DESINSTALADO!\e[0m"
}

closeSELinux() {
    #禁用SELinux
    if [ -s /etc/selinux/config ] && grep 'SELINUX=enforcing' /etc/selinux/config; then
        sed -i 's/SELINUX=enforcing/SELINUX=disabled/g' /etc/selinux/config
        setenforce 0
    fi
}

checkSys() {
    #检查是否为Root
    [ "$(id -u)" != "0" ] && { colorEcho ${RED} "Error: You must be root to run this script"; exit 1; }

    if [[ `command -v apt-get` ]];then
        PACKAGE_MANAGER='apt-get'
    elif [[ `command -v dnf` ]];then
        PACKAGE_MANAGER='dnf'
    elif [[ `command -v yum` ]];then
        PACKAGE_MANAGER='yum'
    else
        colorEcho $RED "Not support OS!"
        exit 1
    fi
}

#安装依赖
installDependent() {
    case "$PACKAGE_MANAGER" in
        apt-get) apt-get update && apt-get install -y socat cron bash-completion ntpdate gawk python3 python3-pip || return 1 ;;
        dnf|yum) "$PACKAGE_MANAGER" install -y socat crontabs bash-completion which python3 python3-pip || return 1 ;;
        *) printf '%s\n' 'Netfree: gestor de paquetes no compatible.' >&2; return 1 ;;
    esac
    command -v python3 >/dev/null && python3 -m pip --version >/dev/null
}

updateProject() {
    [[ ! $(type pip 2>/dev/null) ]] && colorEcho $RED "pip no instalado!" && exit 1

    # Netfree leaves firewall persistence and rc-local under the administrator control.

    pip install -U v2ray_util

    if [[ -e $UTIL_PATH ]];then
        [[ -z $(cat $UTIL_PATH|grep lang) ]] && echo "lang=en" >> $UTIL_PATH
    else
        mkdir -p /etc/v2ray_util
        curl $UTIL_CFG > $UTIL_PATH
    fi

    [[ $CHINESE == 1 ]] && sed -i "s/lang=en/lang=zh/g" $UTIL_PATH

    rm -f /usr/local/bin/v2ray >/dev/null 2>&1
    ln -s "$(command -v v2ray-util)" /usr/local/bin/v2ray
    rm -f /usr/local/bin/xray >/dev/null 2>&1
    ln -s "$(command -v v2ray-util)" /usr/local/bin/xray

    #移除旧的v2ray bash_completion脚本
    [[ -e /etc/bash_completion.d/v2ray.bash ]] && rm -f /etc/bash_completion.d/v2ray.bash
    [[ -e /usr/share/bash-completion/completions/v2ray.bash ]] && rm -f /usr/share/bash-completion/completions/v2ray.bash

    #更新v2ray bash_completion脚本
    curl $BASH_COMPLETION_SHELL > /usr/share/bash-completion/completions/v2ray
    curl $BASH_COMPLETION_SHELL > /usr/share/bash-completion/completions/xray
    if [[ -z $(echo $SHELL|grep zsh) ]];then
        source /usr/share/bash-completion/completions/v2ray
        source /usr/share/bash-completion/completions/xray
    fi
    
    #安装V2ray主程序
    [[ ${INSTALL_WAY} == 0 ]] && bash <(curl -L -s https://raw.githubusercontent.com/robertfenyiner/Netfree/main/go.sh)
}

#时间同步
timeSync() {
    [[ $INSTALL_WAY == 0 ]] || return 0
    printf '%s\n' 'Time Synchronizing..'
    if command -v ntpdate >/dev/null; then
        ntpdate pool.ntp.org || return 1
    elif command -v chronyc >/dev/null; then
        chronyc -a makestep || return 1
    else
        printf '%s\n' 'Netfree: no hay cliente de sincronizacion horaria.' >&2
        return 1
    fi
    printf '%s\n' 'Time Sync Success'
    date -R
}

profileInit() {
    local profile_path="$HOME/$ENV_FILE"
    if [[ -f $profile_path ]]; then
        sed -i '/v2ray/d' "$profile_path" || return 1
    else
        (umask 077; touch "$profile_path") || return 1
    fi
    if ! grep -qFx 'export PYTHONIOENCODING=utf-8' "$profile_path"; then
        printf '%s\n' 'export PYTHONIOENCODING=utf-8' >>"$profile_path" || return 1
    fi
    export PYTHONIOENCODING=utf-8
    [[ $INSTALL_WAY != 0 ]] || v2ray new || return 1
    printf '\n'
}

installFinish() {
    #回到原点
    cd ${BEGIN_PATH} || exit 1

    [[ ${INSTALL_WAY} == 0 ]] && WAY="install" || WAY="update"
    colorEcho  ${GREEN} "multi-v2ray ${WAY} success!\n"

    if [[ ${INSTALL_WAY} == 0 ]]; then
        clear

        v2ray info

        echo -e " \e[91m\e[43m ESCRIBE 'v2ray' PARA ENTRAR AL MENÚ V2RAY\e[0m\n"
    fi
}


main() {

    [[ ${HELP} == 1 ]] && help && return

    if [[ ${REMOVE} == 1 ]]; then removeV2Ray; return $?; fi

    [[ ${INSTALL_WAY} == 0 ]] && colorEcho ${BLUE} "	\e[91m\e[43mNUEVA INSTALACION\e[0m\n"

    checkSys

    installDependent || return 1

    closeSELinux

    timeSync || return 1

    updateProject

    profileInit || return 1

    installFinish
}

main
