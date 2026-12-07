# Runbook: восстановление k3s-кластера с нуля

Если мастер или агенты потерялись (переустановка ОС, смена платы).
Актуальные адреса и состав флота — в [STATE.md](state.md).

1. **Мастер (Tinker, LAN 192.168.1.123 / WG 10.77.0.11)**:
   - `curl -sfL https://get.k3s.io | sh -s - --tls-san 10.77.0.11 --write-kubeconfig-mode 600`
   - В `/etc/rancher/k3s/k3s.yaml` заменить `server: https://127.0.0.1:6443` → `https://10.77.0.11:6443`, `systemctl restart k3s`.
   - Токен для агентов: `sudo k3s token create <имя>` (формат `[a-z0-9]{6}\.[a-z0-9]{16}`); также лежит в `/var/lib/rancher/k3s/server/token`.
   - kubeconfig пользователя: скопировать `/etc/rancher/k3s/k3s.yaml` в `/home/orangepi/.kube/config`, `chown orangepi`.
2. **Агент (node1–node5)** — `get.k3s.io` через pipe не работает для агента, ставить вручную:
   - `curl -sfL -o /usr/local/bin/k3s https://github.com/k3s-io/k3s/releases/download/v1.37.3%2Bk3s1/k3s-arm64 && chmod +x /usr/local/bin/k3s` (ассета `k3s-agent-arm64` не существует — агент это тот же бинарь).
   - Юнит `/etc/systemd/system/k3s-agent.service`: `ExecStart=/usr/local/bin/k3s agent --token=<токен> --server=https://10.77.0.11:6443`, `ExecStartPre=-/sbin/modprobe br_netfilter` и `overlay` (с минусом). `daemon-reload && enable --now k3s-agent`.
3. **Проверка**: на мастере `k3s kubectl get nodes` — 6/6 Ready; метки worker: `k3s kubectl label node node1..node5 node-role.kubernetes.io/worker= --overwrite`.
4. **Traefik/servicelb не возвращать**: `.skip`-файлы в `/var/lib/rancher/k3s/server/manifests/` (traefik.skip, servicelb.skip); ingress — nginx на VDS.
5. Известные грабли: юнит без `sudo -S` не применить; `token create` с произвольным именем не валиден — только `token generate`/`create` с правильным форматом; в base64-юнитах не терять точность ExecStart (203/EXEC при опечатке).
