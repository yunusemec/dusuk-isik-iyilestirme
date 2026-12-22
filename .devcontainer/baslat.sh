#!/usr/bin/env bash
# Codespace her açıldığında çalışır: arayüzü arka planda başlatır, 8000 portunu public yapmayı dener.
cd "$(dirname "$0")/.."
if ! curl -s -o /dev/null localhost:8000/api/methods; then
  setsid nohup python -u app/server.py > /tmp/arayuz.log 2>&1 < /dev/null &
fi
for _ in $(seq 60); do
  curl -s -o /dev/null localhost:8000/api/methods && break
  sleep 1
done
# Port, codespace yeniden başlayınca özele döner. Komut başarısız olursa PORTS sekmesinden elle public yapılır.
gh codespace ports visibility 8000:public -c "$CODESPACE_NAME" > /tmp/port.log 2>&1 \
  && echo "8000 portu public." || echo "UYARI: port public yapılamadı, PORTS sekmesinden yapın."
exit 0
