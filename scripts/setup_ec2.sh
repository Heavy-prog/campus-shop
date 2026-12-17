#!/usr/bin/env bash
# Prepare an Amazon Linux 2023 x86_64 server: Docker, Jenkins, kubectl, Minikube.
# Run once:  sudo bash setup_ec2.sh
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo"; exit 1; }
COMPOSE=v2.31.0; KUBECTL=v1.31.3; MINIKUBE=v1.34.0

if [ ! -f /swapfile ]; then
    dd if=/dev/zero of=/swapfile bs=1M count=2048 status=none
    chmod 600 /swapfile; mkswap /swapfile; swapon /swapfile
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
dnf install -y docker git openssl python3 fontconfig java-21-amazon-corretto-headless
install -d /usr/local/lib/docker/cli-plugins
curl -fsSL "https://github.com/docker/compose/releases/download/$COMPOSE/docker-compose-linux-x86_64" -o /usr/local/lib/docker/cli-plugins/docker-compose
curl -fsSL "https://dl.k8s.io/release/$KUBECTL/bin/linux/amd64/kubectl" -o /usr/local/bin/kubectl
curl -fsSL "https://github.com/kubernetes/minikube/releases/download/$MINIKUBE/minikube-linux-amd64" -o /usr/local/bin/minikube
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose /usr/local/bin/kubectl /usr/local/bin/minikube

curl -fsSL https://pkg.jenkins.io/redhat-stable/jenkins.repo -o /etc/yum.repos.d/jenkins.repo
dnf install -y jenkins
usermod -aG docker jenkins
usermod -aG docker ec2-user
# The service path must include /usr/local/bin for kubectl and minikube.
install -d /etc/systemd/system/jenkins.service.d
printf '[Service]\nEnvironment="PATH=/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"\n' > /etc/systemd/system/jenkins.service.d/path.conf
systemctl daemon-reload
systemctl enable --now docker jenkins

for c in "docker --version" "docker compose version" "kubectl version --client" "minikube version" "java -version" "git --version"; do PATH=/usr/local/bin:$PATH $c; done
systemctl is-active docker jenkins
echo "Jenkins plugins to install: git, github, workflow-aggregator, docker-workflow, junit, htmlpublisher"
