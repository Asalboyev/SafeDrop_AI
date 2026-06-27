import os
import uuid
import base64
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.services.camera_ai import generate_camera_frames, get_camera_status
from app.services.telegram_service import send_location, send_message, send_photo
from app.services.face_match_service import match_face_against_database


load_dotenv()

app = FastAPI(
    title="Safe Drop AI Backend",
    description="AI asosidagi operator monitoring va investigation platforma.",
    version="0.5.0",
)

# =========================
# LOCAL DATA DIRECTORIES
# =========================

EVIDENCE_DIR = Path("app/data/evidence")
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

FACEID_DIR = Path("app/data/faceid")
FACEID_FACES_DIR = FACEID_DIR / "faces"
FACEID_FILE = FACEID_DIR / "faceid_records.json"

FACEID_FACES_DIR.mkdir(parents=True, exist_ok=True)

if not FACEID_FILE.exists():
    FACEID_FILE.write_text("[]", encoding="utf-8")

app.mount(
    "/evidence",
    StaticFiles(directory=str(EVIDENCE_DIR)),
    name="evidence",
)

app.mount(
    "/faceid-files",
    StaticFiles(directory=str(FACEID_DIR)),
    name="faceid-files",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================
# AI CAMERA ALERT MODELS
# =========================

class AlertCreate(BaseModel):
    camera_name: str = Field(default="Guliston Test Kamerasi 01")
    latitude: float = Field(default=40.4897)
    longitude: float = Field(default=68.7842)

    person_id: str = Field(default="P-001")
    face_match_name: Optional[str] = Field(default="Demo Shaxs")
    face_match_score: Optional[float] = Field(default=76.0)

    confidence: float = Field(default=82.0)
    action: str = Field(default="AI kamera shubhali harakat patternini aniqladi.")
    status: str = Field(default="operator_tekshiruvi_talab_qilinadi")

    evidence_image_path: Optional[str] = Field(default=None)
    evidence_image_url: Optional[str] = Field(default=None)

    event_type: Optional[str] = Field(default=None)
    risk_reasons: List[str] = Field(default_factory=list)

    zoom_image_path: Optional[str] = Field(default=None)
    zoom_image_url: Optional[str] = Field(default=None)

    face_image_path: Optional[str] = Field(default=None)
    face_image_url: Optional[str] = Field(default=None)

    evidence_gallery_paths: List[str] = Field(default_factory=list)
    evidence_gallery_urls: List[str] = Field(default_factory=list)


class Alert(BaseModel):
    id: str
    created_at: str

    camera_name: str
    latitude: float
    longitude: float

    person_id: str
    face_match_name: Optional[str]
    face_match_score: Optional[float]

    confidence: float
    action: str
    status: str

    evidence_image_path: Optional[str]
    evidence_image_url: Optional[str]

    reviewed_by: Optional[str] = None
    reviewed_at: Optional[str] = None
    review_note: Optional[str] = None

    event_type: Optional[str] = None
    risk_reasons: List[str] = Field(default_factory=list)

    zoom_image_path: Optional[str] = None
    zoom_image_url: Optional[str] = None

    face_image_path: Optional[str] = None
    face_image_url: Optional[str] = None

    evidence_gallery_paths: List[str] = Field(default_factory=list)
    evidence_gallery_urls: List[str] = Field(default_factory=list)


class AlertStatusUpdate(BaseModel):
    status: str = Field(default="operator_tekshiruvi_talab_qilinadi")
    reviewed_by: str = Field(default="operator")
    review_note: Optional[str] = Field(default=None)


# =========================
# OPERATOR AUTH MODELS
# =========================

class OperatorLoginRequest(BaseModel):
    username: str
    password: str


# =========================
# DEMO FACEID MODELS
# =========================

class DemoFaceProfile(BaseModel):
    id: str
    full_name: str
    match_score: float
    risk_level: str
    status: str
    camera_name: str
    last_seen: str
    note: str


# =========================
# FACE ID DATABASE MODELS
# =========================

class FaceIdRecordCreate(BaseModel):
    full_name: str
    phone: Optional[str] = Field(default=None)
    risk_level: str = Field(default="unknown")
    source: str = Field(default="manual")  # manual / watchlist / demo
    note: Optional[str] = Field(default=None)
    face_image: str


# =========================
# IN-MEMORY STORAGE
# =========================

alerts: List[Alert] = []

demo_face_profiles: List[DemoFaceProfile] = [
    DemoFaceProfile(
        id="FACE-001",
        full_name="Demo Foydalanuvchi 01",
        match_score=78.4,
        risk_level="medium",
        status="Kuzatuvda",
        camera_name="Guliston Test Kamerasi 01",
        last_seen="Live camera stream",
        note="Hackathon uchun demo profil. Real davlat bazasi bilan ulanmagan.",
    ),
    DemoFaceProfile(
        id="FACE-002",
        full_name="Demo Foydalanuvchi 02",
        match_score=64.2,
        risk_level="low",
        status="Arxiv",
        camera_name="Guliston Test Kamerasi 01",
        last_seen="Oldingi test holati",
        note="Demo FaceID bazasidagi test profil.",
    ),
    DemoFaceProfile(
        id="FACE-003",
        full_name="Noma’lum shaxs",
        match_score=41.8,
        risk_level="unknown",
        status="Aniqlanmagan",
        camera_name="Guliston Test Kamerasi 01",
        last_seen="Moslik past",
        note="FaceID mosligi yetarli emas. Operator tekshiruvi talab qilinadi.",
    ),
]


# =========================
# HELPERS
# =========================

def format_status(status: str) -> str:
    statuses = {
        "operator_tekshiruvi_talab_qilinadi": "Operator tekshiruvi talab qilinadi",
        "tasdiqlandi": "Tasdiqlandi",
        "rad_etildi": "Rad etildi",
    }

    return statuses.get(status, status)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def load_faceid_records() -> List[dict]:
    try:
        return json.loads(FACEID_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def save_faceid_records(records: List[dict]):
    FACEID_FILE.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def save_faceid_base64_image(face_image: str, prefix: str) -> str:
    if "," in face_image:
        face_image = face_image.split(",", 1)[1]

    try:
        image_bytes = base64.b64decode(face_image)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="FaceID rasmi noto‘g‘ri formatda",
        )

    filename = f"{prefix}_{uuid.uuid4().hex[:10]}.jpg"
    path = FACEID_FACES_DIR / filename
    path.write_bytes(image_bytes)

    return f"/faceid-files/faces/{filename}"


# =========================
# ROOT / HEALTH
# =========================

@app.get("/")
def root():
    return {
        "name": "Safe Drop AI",
        "status": "ishlayapti",
        "message": "Backend ishlayapti. /docs sahifasiga kiring.",
    }


@app.get("/health")
def health():
    return {
        "ok": True,
        "service": "Safe Drop AI Backend",
        "time": now_iso(),
    }


# =========================
# OPERATOR AUTH
# =========================

@app.post("/auth/operator-login")
def operator_login(payload: OperatorLoginRequest):
    demo_users = {
        "admin": "safedrop123",
        "operator": "operator123",
    }

    if payload.username not in demo_users:
        raise HTTPException(
            status_code=401,
            detail="Username yoki password noto‘g‘ri",
        )

    if demo_users[payload.username] != payload.password:
        raise HTTPException(
            status_code=401,
            detail="Username yoki password noto‘g‘ri",
        )

    return {
        "ok": True,
        "role": "operator",
        "username": payload.username,
        "message": "Operator muvaffaqiyatli kirdi",
    }


# =========================
# AI CAMERA ALERTS
# =========================

@app.get("/alerts")
def get_alerts():
    return {
        "count": len(alerts),
        "alerts": list(reversed(alerts)),
    }


@app.patch("/alerts/{alert_id}/status")
def update_alert_status(alert_id: str, payload: AlertStatusUpdate):
    allowed_statuses = {
        "operator_tekshiruvi_talab_qilinadi",
        "tasdiqlandi",
        "rad_etildi",
    }

    if payload.status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Noto‘g‘ri status qiymati",
        )

    for alert in alerts:
        if alert.id == alert_id:
            alert.status = payload.status
            alert.reviewed_by = payload.reviewed_by
            alert.reviewed_at = now_iso()
            alert.review_note = payload.review_note

            if payload.status == "tasdiqlandi":
                message = f"""
✅ <b>Safe Drop AI alert tasdiqlandi</b>

<b>Kamera:</b> {alert.camera_name}
<b>Shaxs ID:</b> {alert.person_id}
<b>Vaqt:</b> {alert.created_at}
<b>Ko‘rib chiqqan operator:</b> {alert.reviewed_by}
<b>Review vaqti:</b> {alert.reviewed_at}

<b>Event turi:</b> {alert.event_type or "-"}
<b>Holat:</b> {format_status(alert.status)}
<b>Izoh:</b> {alert.review_note or "-"}
""".strip()

                send_message(message)

            return {
                "ok": True,
                "alert": alert,
            }

    raise HTTPException(
        status_code=404,
        detail="Alert topilmadi",
    )


@app.post("/alerts")
def create_alert(payload: AlertCreate):
    alert = Alert(
        id=str(uuid.uuid4()),
        created_at=now_iso(),
        **payload.model_dump(),
    )

    alerts.append(alert)

    risk_reason_text = "-"

    if alert.risk_reasons:
        risk_reason_text = "\n".join([f"• {reason}" for reason in alert.risk_reasons])

    gallery_count = len(alert.evidence_gallery_urls)

    message = f"""
🚨 <b>Safe Drop AI ogohlantirishi</b>

<b>Manba:</b> AI kamera
<b>Kamera:</b> {alert.camera_name}
<b>Vaqt:</b> {alert.created_at}
<b>Joylashuv:</b> {alert.latitude}, {alert.longitude}

<b>Aniqlangan shubhali pattern:</b>
{alert.action}

<b>Event turi:</b> {alert.event_type or "-"}

<b>Risk sabablari:</b>
{risk_reason_text}

<b>Shaxs ID:</b> {alert.person_id}
<b>Demo FaceID mosligi:</b> {alert.face_match_name} — {alert.face_match_score}%

<b>Ishonchlilik darajasi:</b> {alert.confidence}%
<b>Photo evidence:</b> {gallery_count} ta qo‘shimcha frame
<b>Holat:</b> {format_status(alert.status)}
""".strip()

    if alert.evidence_image_path:
        telegram_message_result = send_photo(alert.evidence_image_path, message)
    else:
        telegram_message_result = send_message(message)

    telegram_location_result = send_location(alert.latitude, alert.longitude)

    return {
        "ok": True,
        "alert": alert,
        "telegram_message": telegram_message_result,
        "telegram_location": telegram_location_result,
    }


@app.post("/alerts/demo")
def create_demo_alert():
    camera_name = os.getenv("CAMERA_NAME", "Guliston Test Kamerasi 01")
    latitude = float(os.getenv("CAMERA_LAT", "40.4897"))
    longitude = float(os.getenv("CAMERA_LON", "68.7842"))

    payload = AlertCreate(
        camera_name=camera_name,
        latitude=latitude,
        longitude=longitude,
        person_id="P-DEMO-001",
        face_match_name="Demo Foydalanuvchi 01",
        face_match_score=78.4,
        confidence=84.7,
        action=(
            "AI kamera operator tekshiruvi talab qiladigan shubhali patternni aniqladi. "
            "Holat yakuniy hukm emas, faqat review uchun signal sifatida beriladi."
        ),
        status="operator_tekshiruvi_talab_qilinadi",
        event_type="operator_review_pattern",
        risk_reasons=[
            "Operator tekshiruvi talab qilinadi",
            "Evidence gallery saqlandi",
        ],
    )

    return create_alert(payload)


# =========================
# FACE ID DATABASE
# =========================

@app.get("/faceid/records")
def get_faceid_records(source: str = "all"):
    records = load_faceid_records()

    if source != "all":
        records = [record for record in records if record.get("source") == source]

    return {
        "count": len(records),
        "records": list(reversed(records)),
    }


@app.post("/faceid/records")
def create_faceid_record(payload: FaceIdRecordCreate):
    full_name = payload.full_name.strip()

    if not full_name:
        raise HTTPException(
            status_code=400,
            detail="Ism familiya kiritilishi kerak",
        )

    allowed_sources = {"manual", "watchlist", "demo"}

    if payload.source not in allowed_sources:
        raise HTTPException(
            status_code=400,
            detail="source faqat manual, watchlist yoki demo bo‘lishi mumkin",
        )

    face_id = f"FACE-{uuid.uuid4().hex[:8].upper()}"
    face_image_url = save_faceid_base64_image(payload.face_image, payload.source)

    record = {
        "id": face_id,
        "full_name": full_name,
        "phone": payload.phone,
        "source": payload.source,
        "risk_level": payload.risk_level,
        "face_image_url": face_image_url,
        "linked_citizen_id": None,
        "created_at": now_iso(),
        "note": payload.note,
    }

    records = load_faceid_records()
    records.append(record)
    save_faceid_records(records)

    return {
        "ok": True,
        "record": record,
    }


# =========================
# AI FACE MATCHMAKING
# =========================

@app.get("/face-match/alerts/{alert_id}")
def get_face_match_for_alert(alert_id: str):
    for alert in alerts:
        if alert.id == alert_id:
            if not alert.face_image_url and not alert.face_image_path:
                raise HTTPException(
                    status_code=404,
                    detail="Bu alertda yuz rasmi topilmadi",
                )

            result = match_face_against_database(
                target_face_image_url=alert.face_image_url,
                target_face_image_path=alert.face_image_path,
                limit=10,
            )

            return {
                "ok": result.get("ok", False),
                "alert_id": alert.id,
                "created_at": alert.created_at,
                "camera_name": alert.camera_name,
                "event_type": alert.event_type,
                "confidence": alert.confidence,
                "target_face_image_url": alert.face_image_url,
                "result": result,
            }

    raise HTTPException(
        status_code=404,
        detail="Alert topilmadi",
    )


@app.get("/face-match/latest")
def get_latest_face_match():
    for alert in reversed(alerts):
        if alert.face_image_url or alert.face_image_path:
            result = match_face_against_database(
                target_face_image_url=alert.face_image_url,
                target_face_image_path=alert.face_image_path,
                limit=10,
            )

            return {
                "ok": result.get("ok", False),
                "alert_id": alert.id,
                "created_at": alert.created_at,
                "camera_name": alert.camera_name,
                "event_type": alert.event_type,
                "confidence": alert.confidence,
                "target_face_image_url": alert.face_image_url,
                "result": result,
            }

    return {
        "ok": False,
        "error": "Yuz rasmi bor alert hali mavjud emas",
        "result": None,
    }


# =========================
# FACEID DEMO
# =========================

@app.get("/faceid/demo")
def get_demo_face_profiles():
    return {
        "count": len(demo_face_profiles),
        "profiles": demo_face_profiles,
    }


# =========================
# CAMERA STREAM
# =========================

@app.get("/camera/status")
def camera_status():
    return get_camera_status()


@app.get("/camera/stream")
def camera_stream():
    return StreamingResponse(
        generate_camera_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )