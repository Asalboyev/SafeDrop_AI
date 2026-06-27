# Safe Drop AI

Safe Drop AI — hackathon uchun tayyorlangan AI monitoring va investigation MVP platforma. Platforma qonuniy o‘rnatilgan kamera oqimini kuzatadi, AI orqali person / phone / object detection qiladi, shubhali patternlar bo‘yicha alert yaratadi, evidence rasmlarni saqlaydi, operator panelida ko‘rsatadi, Telegram orqali ogohlantirish yuboradi va camera’dan olingan yuzni local Face ID baza bilan solishtiradi.

> Muhim: Safe Drop AI yakuniy hukm chiqarmaydi. AI alert va Face Matchmaking natijalari faqat operator tekshiruvi uchun yordamchi signal hisoblanadi.

---

## 1. Project maqsadi

Safe Drop AI “Xavfsiz shahar” va monitoring tizimlari uchun MVP sifatida ishlab chiqilgan.

Asosiy g‘oya:

- kamera orqali shaxs, telefon va obyektlarni aniqlash;
- shubhali patternlar bo‘yicha alert yaratish;
- alert paytida evidence image, face crop, zoom crop va gallery frame saqlash;
- Face ID bazadagi rasmlar bilan camera’dan olingan yuzni solishtirish;
- operatorga qaror qabul qilish uchun kontekst berish.

Version 2 konsepti bo‘yicha loyiha oddiy “action detection” emas, balki **investigation intelligence platform** sifatida rivojlantiriladi: shaxs timeline’i, takroriy tashriflar, co-appearance analysis va post-incident search.

---

## 2. Hozirgi MVP’da nimalar bor

- Operator login.
- Live camera monitoring.
- Laptop camera support.
- RTSP / Hikvision camera ulash imkoniyati.
- AI person / phone / object detection.
- 5 soniya bir joyda turib qolishni alert qilish.
- Oddiy yurib o‘tishni alert qilmaslik uchun movement filter.
- Egilish / bukilish / pastki zona harakatini baholash.
- Alert yaratish.
- Evidence image saqlash.
- Face crop saqlash.
- Zoom crop saqlash.
- Bir nechta evidence gallery frame saqlash.
- Telegram bot orqali alert yuborish.
- Operator dashboard.
- Alertni tasdiqlash / rad etish.
- Operator izohi yozish.
- Face ID baza.
- Operator tomonidan Face ID bazaga odam qo‘shish.
- AI Face Matchmaking.
- Light mode / dark mode.
- Responsive web interface.

---

## 3. Texnologiyalar va modullar nima qiladi

### Backend

#### Python

Python backendning asosiy dasturlash tili sifatida ishlatiladi.

Python orqali bajariladigan ishlar:

- camera frame olish;
- AI modelni ishga tushirish;
- object detection natijalarini qayta ishlash;
- behavior logic hisoblash;
- evidence image saqlash;
- face crop / zoom crop saqlash;
- Telegram botga xabar yuborish;
- Face Matchmaking logicini bajarish;
- local JSON data bilan ishlash.

#### FastAPI

FastAPI backend API server sifatida ishlaydi. Frontend barcha ma’lumotlarni FastAPI endpointlari orqali oladi yoki yuboradi.

FastAPI orqali bajariladigan ishlar:

- operator login;
- health check;
- alertlarni olish;
- alert yaratish;
- alert statusini yangilash;
- Face ID records olish;
- Face ID record yaratish;
- Face Matchmaking natijasini olish;
- camera status olish;
- camera streamni frontendga berish.

Asosiy fayl:

```text
backend/app/main.py
```

#### OpenCV

OpenCV camera va image processing uchun ishlatiladi.

OpenCV vazifalari:

- laptop camera yoki RTSP IP camera’dan frame olish;
- frame’larni MJPEG streamga aylantirish;
- live streamni backend orqali frontendga uzatish;
- evidence image ustiga label / box / text chizish;
- pastki zonadagi motionni frame difference orqali baholash;
- face crop va zoom crop yaratish;
- gallery frame’larni jpg formatda saqlash;
- fallback image similarity uchun histogram comparison qilish.

Asosiy fayl:

```text
backend/app/services/camera_ai.py
```

#### Ultralytics YOLO

Ultralytics YOLO object detection modeli sifatida ishlatiladi. YOLO camera frame ichidan obyektlarni topadi va ularni bounding box, class label va confidence bilan qaytaradi.

MVP’da YOLO orqali aniqlanadigan obyektlar:

- `person`;
- `cell phone`;
- `object` — sumka, bottle, handbag, cup va boshqa kichik obyektlar.

Ishlatilgan model variantlari:

```text
yolov8n.pt
yolo11s.pt
```

Model `.env` orqali tanlanadi:

```env
YOLO_MODEL=yolo11s.pt
```

Yoki yengilroq variant:

```env
YOLO_MODEL=yolov8n.pt
```

Farqi:

- `yolov8n.pt` — tezroq, lekin aniqligi pastroq bo‘lishi mumkin;
- `yolo11s.pt` — kuchliroq, lekin ko‘proq CPU/GPU resurs ishlatadi.

#### Pydantic

Pydantic request va response data strukturasini tekshirish uchun ishlatiladi.

Masalan:

- alert yaratish modeli;
- alert status update modeli;
- operator login modeli;
- Face ID record yaratish modeli.

Pydantic kelayotgan ma’lumotlar formatini tekshiradi va backend kodni tartibli qiladi.

#### Telegram Bot API

Telegram Bot API alertlarni tezkor yuborish uchun ishlatiladi.

Telegram orqali yuboriladigan ma’lumotlar:

- AI alert xabari;
- camera nomi;
- vaqt;
- joylashuv;
- confidence;
- risk reasons;
- evidence image;
- alert tasdiqlanganda operator qarori.

Telegram logic fayli:

```text
backend/app/services/telegram_service.py
```

`.env` ichida token va chat ID yoziladi:

```env
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```

Agar bu qiymatlar bo‘sh bo‘lsa, backend ishlashi mumkin, lekin Telegram xabar yuborilmaydi.

#### Local JSON Storage

MVP’da database o‘rniga local JSON storage ishlatiladi.

Local saqlanadigan data:

- Face ID baza recordlari;
- alert evidence rasmlari;
- face crop rasmlari;
- zoom crop rasmlari;
- gallery frame rasmlari.

Data papka:

```text
backend/app/data/
```

Ichki struktura:

```text
backend/app/data/evidence/
backend/app/data/evidence/faces/
backend/app/data/evidence/zoom/
backend/app/data/faceid/
backend/app/data/faceid/faces/
```

Muhim: bu papkalar GitHubga push qilinmasligi kerak, chunki ichida local data va rasmlar bo‘ladi.

#### Face Matching Service

Face matching moduli camera’dan olingan face cropni Face ID bazadagi rasmlar bilan solishtiradi.

Ishlatilgan AI pipeline:

```text
facenet-pytorch
MTCNN
InceptionResnetV1
Cosine similarity
OpenCV fallback
```

Modul qanday ishlaydi:

1. Alert ichidagi `face_image_url` yoki `face_image_path` olinadi.
2. Face ID bazadagi rasmlar o‘qiladi.
3. MTCNN rasm ichidan yuzni topadi.
4. InceptionResnetV1 yuzni embedding vektorga aylantiradi.
5. Cosine similarity target yuz va bazadagi yuzlar o‘rtasidagi o‘xshashlikni hisoblaydi.
6. Natija foiz ko‘rinishida qaytariladi.
7. Agar FaceNet ishlamasa, OpenCV fallback similarity ishlaydi.

Face matching fayli:

```text
backend/app/services/face_match_service.py
```

Endpointlar:

```text
GET /face-match/latest
GET /face-match/alerts/{alert_id}
```

Match natijasi yakuniy shaxs tasdiqlovi emas. Bu operator tekshiruvi uchun yordamchi signal.

---

### Frontend

#### React

React frontend UI uchun ishlatiladi.

React orqali qilingan asosiy qismlar:

- operator login;
- monitoring dashboard;
- AI alerts tab;
- live cameras tab;
- Face ID baza tab;
- AI Face Matchmaking tab;
- detail drawer;
- image modal;
- review modal;
- light mode / dark mode.

Asosiy fayllar:

```text
frontend/src/App.jsx
frontend/src/pages/OperatorLogin.jsx
frontend/src/pages/OperatorDashboard.jsx
```

#### Vite

Vite frontend development server va build tool sifatida ishlatiladi.

Frontendni ishga tushirish:

```bash
npm run dev
```

Odatda frontend shu manzilda ochiladi:

```text
http://localhost:5173
```

#### CSS

CSS platformaning UI dizayni uchun ishlatiladi.

CSS orqali qilingan qismlar:

- light / dark mode;
- responsive layout;
- dashboard layout;
- sidebar;
- card UI;
- alert grid;
- camera grid;
- Face ID card;
- Face Matchmaking layout;
- modal / drawer;
- status badge ranglari;
- operator review buttonlari.

Asosiy CSS fayl:

```text
frontend/src/App.css
```

#### LocalStorage

LocalStorage browser ichida vaqtinchalik data saqlash uchun ishlatiladi.

MVP’da LocalStorage orqali saqlanadigan narsalar:

- theme: light / dark;
- operator login holati;
- frontend camera list.

Bu production database emas. Demo uchun local browser storage hisoblanadi.

#### Fetch API

Fetch API frontend va backend o‘rtasida HTTP so‘rov yuborish uchun ishlatiladi.

Frontend Fetch API orqali quyidagilarni qiladi:

- backend health check;
- operator login;
- alertlarni olish;
- demo alert yaratish;
- alert statusini yangilash;
- Face ID records olish;
- Face ID record yaratish;
- Face Matchmaking natijasini olish.

API helper fayl:

```text
frontend/src/api.js
```

---

## 4. AI logic qisqacha

Tizim quyidagi signallarni tekshiradi:

```text
person detected
phone detected
object detected
stationary time
crouch / bending
lower zone motion
object near lower zone
face crop
zoom crop
photo evidence gallery
```

Alert logic:

```text
Oddiy yurib o‘tish → alert yo‘q
5 soniya bir joyda turish → alert
Egilish + pastki zona harakati → alert
Telefon rasm olish pozasi + to‘xtash/egilish → alert
Pastki zona motion yolg‘iz bo‘lsa → alert yo‘q
```

---

## 5. Project structure

```text
mayiz_qani/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   │
│   │   ├── services/
│   │   │   ├── camera_ai.py
│   │   │   ├── telegram_service.py
│   │   │   └── face_match_service.py
│   │   │
│   │   └── data/
│   │       ├── evidence/
│   │       │   ├── faces/
│   │       │   └── zoom/
│   │       │
│   │       └── faceid/
│   │           ├── faces/
│   │           └── faceid_records.json
│   │
│   ├── .env
│   ├── .env.example
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── api.js
│   │   │
│   │   └── pages/
│   │       ├── OperatorLogin.jsx
│   │       └── OperatorDashboard.jsx
│   │
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

---

## 6. Requirements

`backend/requirements.txt`:

```txt
fastapi
uvicorn[standard]
python-dotenv
requests
opencv-python
ultralytics
numpy
python-multipart
facenet-pytorch
pillow
```

---

## 7. Backend run qilish

### 7.1 Backend papkaga kirish

```bash
cd backend
```

### 7.2 Virtual environment yaratish

```bash
python -m venv .venv
```

### 7.3 Virtual environment activate qilish

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Windows CMD:

```cmd
.venv\Scripts\activate
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 7.4 Paketlarni o‘rnatish

```bash
pip install -r requirements.txt
```

Agar `facenet-pytorch` yoki `torch` bilan xato chiqsa:

```bash
pip install torch torchvision
pip install facenet-pytorch pillow
```

Keyin yana:

```bash
pip install -r requirements.txt
```

### 7.5 `.env` file yaratish

`backend/.env` file yarating va quyidagilarni qo‘ying:

```env
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

CAMERA_NAME=Guliston Test Kamerasi 01
CAMERA_LAT=40.4897
CAMERA_LON=68.7842

CAMERA_SOURCE=
CAMERA_INDEX=0

YOLO_MODEL=yolo11s.pt
YOLO_IMGSZ=960
YOLO_CONFIDENCE=0.22

SMART_ZOOM_ENABLED=true
SMART_ZOOM_PADDING=0.55
SMART_ZOOM_ON_PERSON=true

ALERT_ENDPOINT=http://127.0.0.1:8000/alerts

STATIONARY_SECONDS_TO_ALERT=5
INSTANT_ALERT_ENABLED=false

PHOTO_POSE_SECONDS_TO_ALERT=0.7
CROUCH_SECONDS_TO_ALERT=0.8
LOWER_MOTION_THRESHOLD=12

PROCESS_EVERY_N_FRAMES=3
ALERT_COOLDOWN_SECONDS=10

EVIDENCE_BURST_COUNT=6
FRAME_BUFFER_SIZE=120
PHOTO_EVENT_PRE_SECONDS=1.5
PHOTO_EVENT_CAPTURE_SECONDS=2.5

PERSON_MIN_CONFIDENCE=0.45
PERSON_MIN_AREA_RATIO=0.025
PERSON_MAX_AREA_RATIO=0.70
PERSON_MIN_HEIGHT=120
```

### 7.6 Backendni ishga tushirish

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend docs:

```text
http://127.0.0.1:8000/docs
```

Health check:

```text
http://127.0.0.1:8000/health
```

Camera stream:

```text
http://127.0.0.1:8000/camera/stream
```

---

## 8. Frontend run qilish

Yangi terminal oching.

### 8.1 Frontend papkaga kirish

```bash
cd frontend
```

### 8.2 Paketlarni o‘rnatish

```bash
npm install
```

### 8.3 Frontendni ishga tushirish

```bash
npm run dev
```

Frontend odatda shu manzilda ochiladi:

```text
http://localhost:5173
```

---

## 9. Operator login

Demo loginlar:

```text
Username: admin
Password: safedrop123
```

yoki:

```text
Username: operator
Password: operator123
```

---

## 10. Camera sozlash

### Laptop camera

Laptop camera uchun `.env`:

```env
CAMERA_SOURCE=
CAMERA_INDEX=0
```

Agar camera chiqmasa:

```env
CAMERA_INDEX=1
```

yoki:

```env
CAMERA_INDEX=2
```

Har safar `.env` o‘zgarsa backend restart qilish kerak:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Hikvision / IP camera

IP camera uchun RTSP ishlatiladi:

```env
CAMERA_SOURCE=rtsp://admin:password@camera_ip:554/Streaming/Channels/101
```

Sub stream uchun:

```env
CAMERA_SOURCE=rtsp://admin:password@camera_ip:554/Streaming/Channels/102
```

Agar parolda `@` belgisi bo‘lsa, RTSP URL ichida `%40` yoziladi.

Masalan:

```text
Admin@123 → Admin%40123
```

Frontendga RTSP yozilmaydi. Frontend doim backend streamni ko‘radi:

```text
http://127.0.0.1:8000/camera/stream
```

---

## 11. YOLO model sozlash

Model `.env` orqali tanlanadi:

```env
YOLO_MODEL=yolo11s.pt
```

Agar kompyuter sekin ishlasa:

```env
YOLO_MODEL=yolov8n.pt
```

Agar `yolo11s.pt` og‘irlik qilsa, image size kamaytirish mumkin:

```env
YOLO_IMGSZ=768
```

Model almashtirilgandan keyin backend restart qilinadi.

---

## 12. Asosiy backend endpointlar

```text
GET  /health
GET  /alerts
POST /alerts
POST /alerts/demo
PATCH /alerts/{alert_id}/status

GET  /camera/status
GET  /camera/stream

POST /auth/operator-login

GET  /faceid/records
POST /faceid/records

GET  /face-match/latest
GET  /face-match/alerts/{alert_id}
```

---

## 13. Demo flow

1. Backend ishga tushiriladi.
2. Frontend ishga tushiriladi.
3. Operator login qiladi.
4. Live cameras tab ochiladi.
5. Kamera oldida oddiy yurib o‘tiladi — alert chiqmasligi kerak.
6. Shaxs 5 soniya bir joyda tursa — alert chiqadi.
7. Shaxs egilib, pastki zonada shubhali harakat qilsa — alert chiqadi.
8. Alert detail ichida evidence image, face crop, zoom crop va gallery frame ko‘rinadi.
9. Operator alertni tasdiqlaydi yoki rad etadi.
10. Face ID baza ichiga odam qo‘shiladi.
11. AI Face Matchmaking tab orqali camera’dan olingan yuz Face ID baza bilan solishtiriladi.
12. Telegram botga alert yuboriladi.

---

## 14. GitHubga push qilishdan oldin

Quyidagilar GitHubga chiqmasligi kerak:

```text
.env
.venv/
node_modules/
backend/app/data/evidence/
backend/app/data/faceid/
*.pt
__pycache__/
```

`.env.example` GitHubga chiqishi mumkin, lekin ichida token, parol yoki maxfiy ma’lumotlar bo‘lmasligi kerak.

---

## 15. Muhim eslatma

Safe Drop AI hackathon MVP hisoblanadi.

- AI alert yakuniy hukm emas.
- Face Matchmaking yakuniy shaxs tasdiqlovi emas.
- Har bir alert operator tomonidan tekshirilishi kerak.
- Platforma faqat qonuniy o‘rnatilgan kameralar bilan ishlashi kerak.
- Yashirin kuzatuv uchun mo‘ljallanmagan.
- Production uchun real database, role-based access, audit log, data retention policy va privacy policy kerak bo‘ladi.
# SafeDrop_AI
# SafeDrop_AI
