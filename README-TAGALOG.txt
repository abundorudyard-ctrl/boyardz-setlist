BOYARDZ SETLIST — DEMUCS STEM SERVER

Ang folder na ito ay para sa hiwalay na AI server ng Stems feature. I-deploy bilang Docker Web Service sa isang host na kayang magpatakbo ng Demucs/PyTorch. Hindi ito ang Netlify website.

RENDER SETUP (gabay)
1. Gumawa ng bagong GitHub repository.
2. I-upload ang laman ng ZIP na ito sa repository root: Dockerfile, main.py, requirements.txt.
3. Sa Render, gumawa ng bagong Web Service at ikonekta ang repository.
4. Piliin ang Docker runtime.
5. Environment variable: CORS_ORIGINS = https://ANG-EXACT-NETLIFY-DOMAIN-MO.netlify.app
6. Pumili ng instance na may sapat na RAM/CPU para sa Demucs. Maaaring hindi kayanin ng free/low-memory instance; maaaring kailangan ng paid compute.
7. Deploy at hintaying maging Live.
8. Buksan ang URL na ibinigay ng host, idagdag ang /health. Dapat lumabas ang status ok at engine Demucs.
9. Kopyahin ang base HTTPS URL lamang (walang /health). Sa BOYARDZ SETLIST > Stems, ilagay sa Processing server URL at pindutin ang Test server.

PAALALA
- Unang separation maaaring mabagal dahil ida-download muna ang Demucs model.
- Subukan muna ang maikling audio.
- Standard Demucs 4-stem: vocals, drums, bass, other. Hindi hiwalay ang guitar at piano.
- Starter server ito; huwag ilantad sa publiko nang walang authentication, upload limits at rate limits.
- CORS_ORIGINS ay dapat eksaktong Netlify URL, hindi *.
