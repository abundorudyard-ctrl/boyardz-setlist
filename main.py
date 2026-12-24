import os
import uuid
import shutil
import urllib.request
from pathlib import Path

import replicate
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

BASE = Path("/tmp/boyardz")
UPLOADS = BASE / "uploads"
OUTPUTS = BASE / "outputs"

UPLOADS.mkdir(parents=True, exist_ok=True)
OUTPUTS.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Boyardz Stem Separation API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/files", StaticFiles(directory=OUTPUTS), name="files")

MAX_UPLOAD = 100 * 1024 * 1024

@app.get("/")
def home():
    return {"status": "ok", "service": "Boyardz Stem Server"}

@app.get("/health")
def health():
    return {
        "status": "ok",
        "engine": "Replicate",
        "stems": ["vocals", "drums", "bass", "other"]
    }

def run_separation(source, destination):
    with open(source, "rb") as audio:
        result = replicate.run(
            "cjwbw/demucs",
            input={
                "audio": audio,
                "model_name": "htdemucs",
                "output_format": "mp3",
                "mp3_bitrate": 320,
                "shifts": 1,
                "overlap": 0.25,
                "clip_mode": "rescale"
            }
        )

    if not isinstance(result, dict):
        raise RuntimeError("Unexpected Replicate output")

    saved = {}

    for name, file_output in result.items():
        if name not in ["vocals", "drums", "bass", "other"]:
            continue

        target = destination / f"{name}.mp3"

        if hasattr(file_output, "read"):
            data = file_output.read()
        else:
            with urllib.request.urlopen(str(file_output), timeout=180) as response:
                data = response.read()

        with open(target, "wb") as output:
            output.write(data)

        saved[name] = f"/files/{destination.name}/{name}.mp3"

    if len(saved) != 4:
        raise RuntimeError("Not all four stems were returned")

    return saved

@app.post("/separate")
async def separate(file: UploadFile = File(...)):
    if not os.getenv("REPLICATE_API_TOKEN"):
        raise HTTPException(500, "Replicate API token is missing")

    suffix = Path(file.filename or "audio.mp3").suffix.lower()

    if suffix not in [".mp3", ".wav", ".m4a", ".flac", ".ogg"]:
        raise HTTPException(400, "Unsupported audio format")

    job_id = uuid.uuid4().hex
    source = UPLOADS / f"{job_id}{suffix}"
    destination = OUTPUTS / job_id
    destination.mkdir(parents=True, exist_ok=True)

    size = 0

    try:
        with open(source, "wb") as saved_file:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break

                size += len(chunk)

                if size > MAX_UPLOAD:
                    raise HTTPException(413, "Maximum upload size is 100 MB")

                saved_file.write(chunk)

        stems = await run_in_threadpool(
            run_separation, source, destination
        )

        return {
            "job_id": job_id,
            "status": "completed",
            "engine": "Replicate",
            "format": "mp3",
            "stems": stems,
            "files": stems
        }

    except HTTPException:
        shutil.rmtree(destination, ignore_errors=True)
        raise

    except Exception as error:
        shutil.rmtree(destination, ignore_errors=True)
        raise HTTPException(500, str(error))

    finally:
        source.unlink(missing_ok=True)
        await file.close()
