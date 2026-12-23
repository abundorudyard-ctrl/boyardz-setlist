import os, uuid, shutil, subprocess
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

BASE=Path(__file__).parent
UPLOADS=BASE/'uploads'; OUTPUTS=BASE/'outputs'
UPLOADS.mkdir(exist_ok=True); OUTPUTS.mkdir(exist_ok=True)
app=FastAPI(title='Boyardz Stem Separation API')
origins=os.getenv('CORS_ORIGINS','*').split(',')
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_methods=['*'],allow_headers=['*'])
app.mount('/files',StaticFiles(directory=OUTPUTS),name='files')

@app.get('/health')
def health(): return {'status':'ok','engine':'Demucs','stems':['vocals','drums','bass','other']}

@app.post('/separate')
async def separate(file: UploadFile=File(...)):
    suffix=Path(file.filename or 'audio.mp3').suffix.lower()
    if suffix not in {'.mp3','.wav','.m4a','.flac','.ogg'}: raise HTTPException(400,'Unsupported audio format')
    job=uuid.uuid4().hex; src=UPLOADS/f'{job}{suffix}'; dest=OUTPUTS/job; dest.mkdir(parents=True,exist_ok=True)
    try:
        with src.open('wb') as f: shutil.copyfileobj(file.file,f)
        # Standard Demucs 4-stem separation. Processing requires CPU/GPU and model download on first run.
        proc=subprocess.run(['python','-m','demucs','-n','htdemucs','--out',str(dest),str(src)],capture_output=True,text=True,timeout=60*60)
        if proc.returncode!=0: raise RuntimeError(proc.stderr[-3000:] or proc.stdout[-3000:])
        # Demucs writes: output/htdemucs/<trackname>/<stem>.wav
        track_dir=dest/'htdemucs'/src.stem
        if not track_dir.exists():
            candidates=list(dest.glob('**/vocals.wav'))
            if not candidates: raise RuntimeError('Demucs completed but output stems were not found')
            track_dir=candidates[0].parent
        stems={}
        for name in ['vocals','drums','bass','other']:
            path=track_dir/f'{name}.wav'
            if path.exists(): stems[name]=f'/files/{job}/htdemucs/{src.stem}/{name}.wav'
        if len(stems)<4: raise RuntimeError('Not all expected stems were produced')
        return {'job_id':job,'stems':stems,'format':'wav','model':'htdemucs'}
    except subprocess.TimeoutExpired:
        raise HTTPException(504,'Audio processing timed out. Try a shorter file.')
    except Exception as e:
        raise HTTPException(500,str(e))
    finally:
        try: src.unlink(missing_ok=True)
        except: pass
