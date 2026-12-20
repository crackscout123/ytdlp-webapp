# ytdlp-webapp

Simple Flask web app: URL einfuegen, Qualitaet (720p / 1080p / 2160p) mit vorab berechneter Dateigroesse waehlen, MP4 herunterladen. YouTube-URLs werden bewusst abgelehnt.

## Start

```bash
docker compose up -d --build
```

Dann http://localhost:8000 oeffnen.

Ohne Docker (ffmpeg muss installiert sein):

```bash
pip install -r requirements.txt
python app.py
```

## Hinweise

- Groessen sind aus den Format-Metadaten (Video + Audio); fehlen diese, wird aus der Bitrate geschaetzt (`~`).
- Es wird die beste Qualitaet bis zur gewaehlten Hoehe geladen; Duplikate (z. B. Quelle nur 1080p) werden als nicht verfuegbar markiert.
- Ausgabe wird per ffmpeg zu MP4 gemuxt; bei 2160p kann der Codec VP9/AV1 sein.
- Keine Authentifizierung: nicht ungeschuetzt ins Internet stellen (Reverse-Proxy mit Auth nutzen).
- yt-dlp regelmaessig updaten: `docker compose build --no-cache`.
