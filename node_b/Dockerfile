FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends openssh-server curl \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/ssh/ssh_host_* \
    && useradd --create-home --shell /bin/bash lab \
    && passwd -d lab

WORKDIR /app
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY sshd_config /etc/ssh/sshd_config
COPY start-sshd.sh /usr/local/bin/start-sshd
RUN chmod 755 /usr/local/bin/start-sshd

EXPOSE 22 5051
ENTRYPOINT ["/usr/local/bin/start-sshd"]
