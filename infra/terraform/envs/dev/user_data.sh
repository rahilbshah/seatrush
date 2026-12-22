#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

# Wait for the lock if Ubuntu's own first-boot updates are running
APT="apt-get -o DPkg::Lock::Timeout=300"

$APT update
$APT install -y docker.io docker-compose-v2 unzip
systemctl enable --now docker
usermod -aG docker ubuntu

# AWS CLI v2: needed for the ECR login and Parameter Store
curl -fsSL -o /tmp/awscliv2.zip https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip
unzip -q /tmp/awscliv2.zip -d /tmp
/tmp/aws/install
rm -rf /tmp/aws /tmp/awscliv2.zip

docker compose version
aws --version
