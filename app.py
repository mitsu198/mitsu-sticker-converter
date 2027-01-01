import os
import tempfile
import subprocess
from pathlib import Path
from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import Response
from rlottie_python import LottieAnimation

app = FastAPI(title="MITSU Sticker Converter", version="1.0.0")
API_KEY = os.getenv("CONVERTER_API_KEY", "")
MAX_BYTES = 20 * 1024 * 1024

@app.get("/health")
def health():
    return {"service": "MITSU Sticker Converter", "status": "online", "formats": {"tgs": "gif", "webm": "mp4"}}

def authorize(x_converter_key: str | None):
    if not API_KEY or x_converter_key != API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")

async def read_upload(file: UploadFile) -> bytes:
    data = await file.read(MAX_BYTES + 1)
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 20 MB")
    return data

@app.post("/convert/tgs")
async def convert_tgs(file: UploadFile = File(...), x_converter_key: str | None = Header(default=None)):
    authorize(x_converter_key)
    data = await read_upload(file)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "sticker.tgs"
        out = Path(tmp) / "sticker.gif"
        src.write_bytes(data)
        try:
            with LottieAnimation.from_tgs(path=str(src)) as anim:
                frames = anim.lottie_animation_get_totalframe()
                width, height = anim.lottie_animation_get_size()
                if frames < 1 or frames > 900 or width > 2048 or height > 2048:
                    raise HTTPException(status_code=422, detail="Animation dimensions or duration are too large")
                anim.save_animation(str(out))
            if not out.exists() or out.stat().st_size == 0:
                raise RuntimeError("Renderer produced no GIF")
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"TGS render failed: {type(exc).__name__}") from exc
        return Response(content=out.read_bytes(), media_type="image/gif", headers={"Content-Disposition": "attachment; filename=sticker.gif"})

@app.post("/convert/webm")
async def convert_webm(file: UploadFile = File(...), x_converter_key: str | None = Header(default=None)):
    authorize(x_converter_key)
    data = await read_upload(file)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "sticker.webm"
        out = Path(tmp) / "sticker.mp4"
        src.write_bytes(data)
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src), "-t", "30",
               "-an", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
               "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=45, check=False)
        except subprocess.TimeoutExpired as exc:
            raise HTTPException(status_code=408, detail="Video conversion timed out") from exc
        if result.returncode != 0 or not out.exists() or out.stat().st_size == 0:
            raise HTTPException(status_code=422, detail="WEBM to MP4 conversion failed")
        return Response(content=out.read_bytes(), media_type="video/mp4", headers={"Content-Disposition": "attachment; filename=sticker.mp4"})
