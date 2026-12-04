"""Local API: immutable same-eye sessions, bounded retakes, robust Stage-2 and 10% triage."""
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import sqlite3
import uuid

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator
from training.capture_quality import readability_status
from training.active_capture import active_workflow_decision
from training.triage import build_review_packet, evaluate_specialist_triage
from .inference import Inference

ROOT = Path(__file__).resolve().parents[1]


class NewSession(BaseModel):
    subject: str = Field(min_length=1, max_length=80)
    eye: str = Field(pattern='^(left|right|unknown)$')
    device: str = Field(min_length=1, max_length=80)
    operator: str = Field(min_length=1, max_length=80)
    max_retakes: int = Field(default=2, ge=0, le=3)
    triage_policy: str = Field(
        default='borderline_negative',
        pattern='^(borderline_negative|gray_zone_uncertainty)$',
    )
    sample_id: str | None = Field(default=None, max_length=40, pattern='^[a-z0-9-]+$')

    @model_validator(mode='after')
    def require_eye_for_user_uploads(self):
        if self.eye == 'unknown' and not self.sample_id:
            raise ValueError('Select the eye for this session')
        return self


class Rating(BaseModel):
    disc_complete: str = Field(pattern='^[YNU]$')
    superior_rim: str = Field(pattern='^[YNU]$')
    inferior_rim: str = Field(pattern='^[YNU]$')
    cup_boundary: str = Field(pattern='^[YNU]$')


def now():
    return datetime.now(timezone.utc).isoformat()


def create_app(storage=None, engine=None):
    storage = Path(storage or ROOT / 'runs/capture_app_local')
    storage.mkdir(parents=True, exist_ok=True)
    database = storage / 'sessions.sqlite3'
    engine = engine or Inference()
    app = FastAPI(title='Eye Sentinel capture workflow')
    with sqlite3.connect(database) as connection:
        connection.execute('CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, record TEXT NOT NULL)')

    def read(connection, identity):
        row = connection.execute('SELECT record FROM sessions WHERE id=?', (identity,)).fetchone()
        if not row:
            raise HTTPException(404, 'Session not found')
        return json.loads(row[0])

    def save(connection, record):
        connection.execute(
            'UPDATE sessions SET record=? WHERE id=?',
            (json.dumps(record, ensure_ascii=False, allow_nan=False), record['id']),
        )

    def triage_cutoffs():
        config = getattr(engine, 'config', None)
        if isinstance(config, dict):
            return config.get('triage_cutoffs')
        return None

    def present(record):
        record.setdefault('triage_policy', 'borderline_negative')
        if record['captures']:
            decision = active_workflow_decision(
                record['captures'],
                closed=record['closed'],
                max_retakes=record.get('max_retakes', 1),
            )
            selected = record['captures'][decision['best_capture_index']]
            decision['triage'] = evaluate_specialist_triage(
                selected,
                policy=record['triage_policy'],
                cutoffs=triage_cutoffs(),
            )
            decision['route'] = selected['disease'].get('route')
            record['decision'] = decision
        else:
            record['decision'] = None
        return record

    @app.get('/api/health')
    def health():
        return {
            'status': 'ok',
            'model_config_available': engine.config_path.exists() if isinstance(engine, Inference) else True,
            'model_artifacts_available': engine.artifacts_available() if isinstance(engine, Inference) else True,
            'stage2_robust': engine.has_stage2() if isinstance(engine, Inference) else False,
            'mode': 'active capture + robust stage-2 + 10% triage',
            'max_retakes': 3,
            'default_triage_policy': 'borderline_negative',
            'expert_confirmation_required': False,
        }

    @app.post('/api/sessions')
    def new_session(data: NewSession):
        record = dict(
            id=uuid.uuid4().hex,
            created_at=now(),
            **data.model_dump(exclude_none=True),
            closed=False,
            captures=[],
            events=[],
        )
        with sqlite3.connect(database) as connection:
            connection.execute(
                'INSERT INTO sessions VALUES (?,?)',
                (record['id'], json.dumps(record, ensure_ascii=False)),
            )
        return present(record)

    @app.get('/api/sessions/{identity}')
    def get_session(identity: str):
        with sqlite3.connect(database) as connection:
            return present(read(connection, identity))

    @app.post('/api/sessions/{identity}/captures')
    def capture(
        identity: str,
        image: UploadFile = File(...),
        action: str = Form('first_capture'),
        note: str = Form(''),
    ):
        if action not in ('first_capture', 'refocus', 'recenter', 'exposure', 'obstruction', 'routine') or len(note) > 1000:
            raise HTTPException(422, 'Invalid capture action or note')
        raw = image.file.read(20 * 1024 * 1024 + 1)
        if len(raw) > 20 * 1024 * 1024:
            raise HTTPException(413, 'Image exceeds 20 MiB')
        try:
            with Image.open(io.BytesIO(raw)) as source:
                if source.width * source.height > 25_000_000 or min(source.size) < 128:
                    raise HTTPException(422, 'Image must have at least 128 pixels per side and at most 25 million pixels')
                source.load()
                rgb = np.asarray(ImageOps.exif_transpose(source).convert('RGB')).copy()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
            raise HTTPException(422, 'Cannot decode image')
        with sqlite3.connect(database, timeout=60) as connection:
            # Serialize same-session submissions and cap the budget even during concurrent uploads.
            connection.execute('BEGIN IMMEDIATE')
            record = read(connection, identity)
            if record['closed'] or len(record['captures']) >= record.get('max_retakes', 1) + 1:
                raise HTTPException(409, 'Session closed or retake budget exhausted')
            if record['captures'] and action == 'first_capture':
                raise HTTPException(422, 'Select the action used for the retake')
            if not record['captures'] and action != 'first_capture':
                raise HTTPException(422, 'First capture must use first_capture action')
            try:
                result = engine.analyze(rgb)
            except (FileNotFoundError, ValueError) as exc:
                raise HTTPException(503, f'Models unavailable: {exc}')
            capture_id = uuid.uuid4().hex
            path = storage / (capture_id + '.png')
            Image.fromarray(rgb).save(path)
            entry = dict(
                id=capture_id,
                created_at=now(),
                action=action,
                note=note,
                width=rgb.shape[1],
                height=rgb.shape[0],
                image_url=f'/api/sessions/{identity}/images/{capture_id}',
                **result,
            )
            record['captures'].append(entry)
            record['events'].append(
                dict(
                    time=now(),
                    event='capture',
                    capture_id=capture_id,
                    action=action,
                    previous_guidance=record['captures'][-2]['quality']['guidance'] if len(record['captures']) > 1 else [],
                )
            )
            save(connection, record)
        return present(record)

    @app.put('/api/sessions/{identity}/ratings/{capture_id}')
    def rate(identity: str, capture_id: str, rating: Rating):
        with sqlite3.connect(database) as connection:
            connection.execute('BEGIN IMMEDIATE')
            record = read(connection, identity)
            if record['closed']:
                raise HTTPException(409, 'Session closed')
            selected = next((r for r in record['captures'] if r['id'] == capture_id), None)
            if not selected:
                raise HTTPException(404, 'Capture not found')
            requirements = rating.model_dump()
            readability_status(requirements)
            selected['quality']['requirements'] = requirements
            record['events'].append(
                dict(time=now(), event='operator_readability', capture_id=capture_id, ratings=requirements)
            )
            save(connection, record)
        return present(record)

    @app.post('/api/sessions/{identity}/finish')
    def finish(identity: str):
        with sqlite3.connect(database) as connection:
            connection.execute('BEGIN IMMEDIATE')
            record = read(connection, identity)
            if not record['captures']:
                raise HTTPException(409, 'A capture is required')
            if not record['closed']:
                record['closed'] = True
                record['events'].append(dict(time=now(), event='finish'))
                save(connection, record)
        return present(record)

    @app.get('/api/sessions/{identity}/images/{capture_id}')
    def get_image(identity: str, capture_id: str):
        with sqlite3.connect(database) as connection:
            record = read(connection, identity)
        if not any(r['id'] == capture_id for r in record['captures']):
            raise HTTPException(404, 'Capture not found')
        return FileResponse(storage / (capture_id + '.png'), media_type='image/png')

    @app.get('/api/sessions/{identity}/export')
    def export(identity: str):
        with sqlite3.connect(database) as connection:
            record = present(read(connection, identity))
        return JSONResponse(
            record,
            headers={'Content-Disposition': f'attachment; filename="eye-sentinel-{record["id"]}.json"'},
        )

    @app.get('/api/sessions/{identity}/review-packet')
    def review_packet(identity: str):
        with sqlite3.connect(database) as connection:
            record = present(read(connection, identity))
        if not record['captures']:
            raise HTTPException(409, 'A capture is required')
        packet = build_review_packet(record)
        return JSONResponse(
            packet,
            headers={'Content-Disposition': f'attachment; filename="eye-sentinel-review-{record["id"]}.json"'},
        )

    @app.get('/')
    def website():
        return FileResponse(ROOT / 'app/static/landing.html')

    @app.get('/capture')
    def workbench():
        return FileResponse(ROOT / 'app/static/index.html')

    app.mount('/', StaticFiles(directory=ROOT / 'app/static', html=True), name='frontend')
    return app


app = create_app()
