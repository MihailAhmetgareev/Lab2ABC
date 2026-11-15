#!/bin/sh
set -eu

install -d -m 755 /run/sshd
install -d -m 700 /var/lib/ssh
install -d -m 755 -o lab -g lab /app /home/DATA /home/RESULTS

if [ ! -f /var/lib/ssh/ssh_host_ed25519_key ]; then
    ssh-keygen -q -t ed25519 -N '' -f /var/lib/ssh/ssh_host_ed25519_key
fi

echo 'SSH host fingerprint (compare it on the client before accepting):'
ssh-keygen -lf /var/lib/ssh/ssh_host_ed25519_key.pub
echo 'SSH login: lab. The container owner must manually install the partner public key in /home/lab/.ssh/authorized_keys and set ownership and permissions.'
exec /usr/sbin/sshd -D -e -o "SetEnv=RANDOM_STATE=${RANDOM_STATE:-42}"
