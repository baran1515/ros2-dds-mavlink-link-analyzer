# ROS 2 / DDS & MAVLink Haberleşme Analizi — Teknik & Mülakat Rehberi

## 1. Gerçekçi İki Haberleşme Yolu
1. **ROS 2 / DDS:** ArduPilot SITL (`--enable-dds`) → Micro XRCE-DDS Agent (UDP 2019) → ROS 2 Humble / CycloneDDS (`probe_sender`, `probe_echo`, `telemetry_monitor`).
2. **MAVLink UDP Proxy:** `tools/mavlink_link_proxy.py`, **UDP** üzerinde (14550 → 14560) çift yönlü paket aktarımı, gecikme/jitter/kayıp enjeksiyonu (Gilbert-Elliott burst-loss dahil) ve gerçek zamanlı `pymavlink` analizi yapar. *(Not: Proxy TCP değil UDP üzerinden çalışır.)*

## 2. Paylaşılan Metrik Çekirdeği (`linkmetrics.py`)
- `LossCounter`: N-bit saran sıra numarası (`seq`) ile kayıp, sıra bozulması (reordering) ve çift paket (duplicate) tespiti.
- `JitterEstimator`: RFC 3550 §6.4.1 hareketli jitter hesabı (`J += (|D| - J) / 16`).
- `Summary`: `min`, `mean`, `p50`, `p95`, `p99`, `max`.
- CI, `tools/linkmetrics.py` ile `ros2_ws/src/comm_analyzer/comm_analyzer/linkmetrics.py` dosyalarının **birebir aynı** kaldığını `diff` ile zorlar.

## 3. Sentetik Kanal Simülatörü ve HTML Rapor
- `tools/channel_model_sim.py`: Donanım/SITL/root `tc netem` olmadan `ideal`, `wifi`, `degraded`, `bad`, `burst`, `outage` profillerini **sentetik** olarak çalıştırıp CSV üretir.
- `tools/generate_report.py`: CSV çıktılarından harici kütüphanesiz, inline SVG bar grafikli HTML rapor üretir.
- **Dürüst not:** `channel_model_sim.py` çıktıları gerçek radyo veya saha ölçümü değil, tekrarlanabilir sentetik model sonuçlarıdır.
