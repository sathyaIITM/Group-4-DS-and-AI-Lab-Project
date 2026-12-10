#!/usr/bin/env bash
# One-time set-up of a fresh Debian 12 VM: Docker Engine with the Compose plugin, git, and the
# repository checkout in ~/analyst. Run on the VM as the login user:
#
#   bash vm_setup.sh https://github.com/sathyaIITM/Group-4-DS-and-AI-Lab-Project.git
#
# For a private repository use the SSH clone URL after adding the VM's deploy key on GitHub
# (deployment/README.md, step 6).
set -euo pipefail

REPO_URL="${1:?usage: vm_setup.sh <clone URL>}"

sudo apt-get update -y
sudo apt-get install -y ca-certificates curl git
if ! command -v docker >/dev/null; then
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
https://download.docker.com/linux/debian $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update -y
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
sudo usermod -aG docker "$USER"

# 2 GB swap: the image build (PyTorch) and the embedding model are tight on 4 GB of memory.
if ! sudo swapon --show | grep -q /swapfile; then
  sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
  sudo mkswap /swapfile && sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

# Docker pulls from Artifact Registry with the VM's service account (gcloud is part of the
# Google Debian image; the account needs roles/artifactregistry.reader on the repository).
gcloud auth configure-docker asia-south1-docker.pkg.dev --quiet

test -d ~/analyst/.git || git clone "$REPO_URL" ~/analyst
mkdir -p ~/analyst/data/processed
echo "done: log out and in again (docker group), then copy data/processed and .env (README step 7)"
