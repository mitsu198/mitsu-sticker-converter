# MITSU Sticker Converter

Private conversion backend for the MITSU Telegram sticker bot.

- TGS (gzip Lottie) → animated GIF using rlottie
- WEBM → MP4 using FFmpeg / H.264
- 20 MB upload cap; authenticated API
- `GET /health` health endpoint

## Deploy
Create a Render Docker web service from this repository. Set `CONVERTER_API_KEY` to a long random secret. The caller must send it in `X-Converter-Key`.

The service writes temporary files only and does not persist uploads.
