#!/sbin/openrc-run

name=$RC_SVCNAME
command=/opt/gitea-runner/gitea-runner
command_args="daemon --config config.yaml"
command_user="root"
command_dir="/opt/$SVCNAME"
pidfile=/run/${RC_SVCNAME}.pid
command_background=yes
start_stop_daemon_args="-d /opt/gitea-runner -1 /var/log/${RC_SVCNAME}.log -2 /var/log/${RC_SVCNAME}.log"

depend() {
    #use logger dns
    need net
    after firewall
}
