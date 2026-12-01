"""Seed script for local development: generates synthetic Urdu dataset CSV (1,200 rows) and seeds MongoDB demo users, services, bookings, and sample prediction/call logs."""

import argparse
import asyncio
import csv
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.auth import hash_password
from app.database import close_mongo, connect_to_mongo, get_database
from app.pipeline.gather import DATASET_SOURCE, DEFAULT_RAW_CSV
from app.services.booking_service import SERVICE_CATALOG

SERVICES = ["cleaning", "haircut", "facial", "dental_checkup", "consultation"]
SERVICE_URDU = {
    "cleaning": "صفائی",
    "haircut": "بال کٹوانے",
    "facial": "فیشل",
    "dental_checkup": "دانتوں کا چیک اپ",
    "consultation": "مشورہ",
}
SERVICE_ROMAN = {
    "cleaning": "cleaning",
    "haircut": "haircut",
    "facial": "facial",
    "dental_checkup": "dental checkup",
    "consultation": "consultation",
}
NAMES = [
    "Ayesha", "Bilal", "Fatima", "Hamza", "Zainab",
    "Usman", "Sana", "Ali", "Hira", "Saad",
    "Mahnoor", "Omar", "Iqra", "Hassan", "Nadia",
]
NAMES_UR = [
    "عائشہ", "بلال", "فاطمہ", "حمزہ", "زینب",
    "عثمان", "ثناء", "علی", "حرا", "سعد",
]
DAYS_ROMAN = ["aaj", "kal", "parso", "Monday", "Tuesday", "Friday", "Saturday"]
DAYS_UR = ["آج", "کل", "پرسوں", "پیر", "جمعہ", "ہفتہ"]
TIMES = ["10:00", "11:30", "13:00", "15:00", "16:30", "18:00", "19:30"]


def _build_templates() -> dict[str, dict[str, list[str]]]:
    return {
        "book": {
            "ur": [
                "مجھے {day_ur} {time} بجے {svc_ur} کی اپائنٹمنٹ بک کرنی ہے، میرا نام {name_ur} ہے۔",
                "براہ کرم {name_ur} کے لیے {day_ur} کو {time} بجے {svc_ur} کا ٹائم فکس کر دیں۔",
                "کیا {day_ur} {time} بجے {svc_ur} کے لیے سلاٹ خالی ہے؟ میں بک کروانا چاہتا ہوں۔",
                "اسلام علیکم، مجھے {svc_ur} کروانا ہے {day_ur} شام {time} پر بک کر لیں۔",
            ],
            "roman_ur": [
                "Mujhe {day_ro} {time} baje {svc_ro} ki booking karni hai, mera naam {name_ro} hai.",
                "Salam, {name_ro} ke liye {day_ro} {time} par {svc_ro} ka slot book kar dein.",
                "Kya {day_ro} {time} baje {svc_ro} mil sakta hai? Book karna hai.",
                "Bhai {day_ro} ko {time} baje {svc_ro} ke liye time rakh dein please.",
            ],
            "mixed_ur_en": [
                "Please {day_ro} {time} ke liye {svc_ro} appointment book kar dein for {name_ro}.",
                "Mujhe {day_ro} ko {svc_ro} ka slot chahiye at {time}, book kar lein.",
                "Hi, {name_ro} bol rahi hoon, {day_ro} {time} ko {svc_ro} book karna tha.",
                "Can I book {svc_ro} appointment {day_ro} {time} baje?",
            ],
        },
        "cancel": {
            "ur": [
                "میری {day_ur} {time} بجے والی {svc_ur} کی اپائنٹمنٹ کینسل کر دیں، نام {name_ur}۔",
                "معذرت، {name_ur} نہیں آ سکے گا، براہ کرم {day_ur} کی {svc_ur} بکنگ ختم کر دیں۔",
                "مجھے {day_ur} کو {svc_ur} کی بکنگ منسوخ کروانی ہے، ٹائم {time} تھا۔",
                "پلیز میری {time} بجے والی {svc_ur} کی اپائنٹمنٹ کینسل کر دیں۔",
            ],
            "roman_ur": [
                "Meri {day_ro} {time} baje wali {svc_ro} ki booking cancel kar dein, naam {name_ro}.",
                "Salam, {name_ro} ki {day_ro} ko {svc_ro} appointment cancel karni hai.",
                "Mujhe apni {day_ro} {time} wali {svc_ro} booking khatam karwani hai.",
                "Bhai {day_ro} ko nahi aa sakoon ga, {svc_ro} cancel kar dein.",
            ],
            "mixed_ur_en": [
                "Please meri {day_ro} {time} ki {svc_ro} appointment cancel kar dein, {name_ro}.",
                "Cancel my {svc_ro} booking for {day_ro} at {time}, main {name_ro} hoon.",
                "Mujhe {day_ro} wala {svc_ro} slot cancel karwana hai due to work.",
                "{name_ro} ki {svc_ro} appointment {day_ro} {time} wali cancel kar dein.",
            ],
        },
        "reschedule": {
            "ur": [
                "کیا میری {svc_ur} کی اپائنٹمنٹ {day_ur} {time} بجے پر شفٹ ہو سکتی ہے؟ نام {name_ur}۔",
                "مجھے {svc_ur} کا ٹائم تبدیل کروانا ہے، براہ کرم {day_ur} {time} بجے کر دیں۔",
                "{name_ur} بول رہی ہوں، میری {svc_ur} کی بکنگ {day_ur} کو {time} پر ری شیڈول کر دیں۔",
                "براہ کرم آج کے بجائے {day_ur} {time} بجے {svc_ur} کا وقت رکھ دیں۔",
            ],
            "roman_ur": [
                "Meri {svc_ro} appointment {day_ro} {time} baje par shift kar dein, {name_ro}.",
                "Bhai {svc_ro} ka time change karna hai, {day_ro} {time} par kar dein.",
                "{name_ro} ki {svc_ro} booking {day_ro} {time} ko reschedule karni hai.",
                "Aaj nahi aa sakta, kya {day_ro} {time} baje {svc_ro} ho sakta hai?",
            ],
            "mixed_ur_en": [
                "Please meri {svc_ro} booking {day_ro} {time} pe reschedule kar dein, {name_ro}.",
                "Can you move my {svc_ro} appointment to {day_ro} at {time}? Naam {name_ro}.",
                "Mujhe {svc_ro} ka slot {day_ro} {time} baje shift karwana hai.",
                "{name_ro} ki {svc_ro} appointment ka time change karke {day_ro} {time} kar dein.",
            ],
        },
        "faq": {
            "ur": [
                "کیا آپ کے کلینک میں {svc_ur} کے لیے خواتین اسٹاف دستیاب ہے؟ ({name_ur})",
                "کیا {svc_ur} کے لیے پہلے سے بکنگ ضروری ہے یا واک ان بھی آ سکتے ہیں؟ ({day_ur})",
                "آپ کے ہاں پارکنگ کی سہولت موجود ہے اور {svc_ur} میں کتنا وقت لگتا ہے؟",
                "کیا {svc_ur} سے پہلے کوئی خاص تیاری کرنی ہوتی ہے؟ میں {name_ur} ہوں۔",
            ],
            "roman_ur": [
                "Kya aap ke clinic mein {svc_ro} ke liye female staff hota hai? ({name_ro})",
                "Walk-in aa sakte hain {day_ro} ko ya {svc_ro} ki pehle booking zaroori hai?",
                "{svc_ro} mein kitna time lagta hai aur kya parking available hai?",
                "Salam, {svc_ro} ke liye doctor kis din hotay hain? {day_ro} ko mil jayein ge?",
            ],
            "mixed_ur_en": [
                "Is female specialist available for {svc_ro} on {day_ro}? ({name_ro})",
                "Walk-in allowed hai {svc_ro} ke liye ya prior appointment zaroori hai?",
                "{svc_ro} session kitni der ka hota hai and card payment chalti hai?",
                "Kya aap ke clinic mein {svc_ro} ke instruments sterilized hotay hain?",
            ],
        },
        "price": {
            "ur": [
                "آپ کے کلینک میں {svc_ur} کی فیس کتنی ہے؟ ({day_ur} کے لیے پوچھنا تھا)",
                "براہ کرم بتائیں {svc_ur} کے چارجز کیا ہیں اور کوئی ڈسکاؤنٹ ہے؟ ({name_ur})",
                "{svc_ur} کا پیکج کتنے پیسوں میں ہوتا ہے؟",
                "اگر {day_ur} {time} بجے {svc_ur} کرواؤں تو کل کتنے روپے لگیں گے؟",
            ],
            "roman_ur": [
                "{svc_ro} ki fees kitni hai aap ke clinic mein? ({name_ro})",
                "Salam, {svc_ro} ke charges kya hain aur koi package milta hai?",
                "Bata dein {day_ro} ko {svc_ro} karwane ke kitne paise lagain ge?",
                "{svc_ro} ka rate kya chal raha hai aaj kal?",
            ],
            "mixed_ur_en": [
                "{svc_ro} ki price aur charges kya hain? Please bata dein ({name_ro}).",
                "How much does {svc_ro} cost at your salon/clinic on {day_ro}?",
                "Mujhe {svc_ro} ke rates aur discount packages ki detail chahiye.",
                "Kya {svc_ro} ki fee mein consultation shamil hai ya alag charges hain?",
            ],
        },
        "hours": {
            "ur": [
                "آپ کا کلینک {day_ur} کو کس وقت کھلتا اور بند ہوتا ہے؟ ({svc_ur})",
                "کیا اتوار یا {day_ur} کو {time} بجے کلینک کھلا ہوتا ہے؟ ({name_ur})",
                "رمضان یا عام دنوں میں {svc_ur} کے لیے آپ کے اوقات کار کیا ہیں؟",
                "شام کو کتنے بجے تک {svc_ur} کے لیے آ سکتے ہیں؟",
            ],
            "roman_ur": [
                "Aap ka clinic {day_ro} ko kis waqt khulta aur band hota hai? ({svc_ro})",
                "Kya {day_ro} ko {time} baje aap open hotay hain? ({name_ro})",
                "Salon ki timings kya hain aur lunch break kab hota hai?",
                "Raat kitne baje tak {svc_ro} ki service mil sakti hai?",
            ],
            "mixed_ur_en": [
                "What are your clinic timings on {day_ro} for {svc_ro}? ({name_ro})",
                "Kya {day_ro} {time} baje clinic open hota hai ya closed?",
                "Opening and closing hours kya hain weekend par for {svc_ro}?",
                "Morning mein kitne baje open hotay hain for {svc_ro}?",
            ],
        },
    }


def generate_synthetic_csv(csv_path: Path = DEFAULT_RAW_CSV, rows_per_intent: int = 200) -> int:
    """Generate 1,200 unique synthetic Urdu/Roman-Urdu/mixed booking utterances."""
    rng = random.Random(42)
    templates = _build_templates()
    languages = ["ur", "roman_ur", "mixed_ur_en"]
    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()

    for intent, lang_map in templates.items():
        created = 0
        attempt = 0
        while created < rows_per_intent:
            attempt += 1
            lang = languages[created % len(languages)]
            tpl_list = lang_map[lang]
            tpl = tpl_list[(created // len(languages) + attempt) % len(tpl_list)]
            svc = SERVICES[(created + attempt) % len(SERVICES)]
            name_ro = NAMES[(created * 3 + attempt) % len(NAMES)]
            name_ur = NAMES_UR[(created * 3 + attempt) % len(NAMES_UR)]
            day_ro = DAYS_ROMAN[(created + attempt * 2) % len(DAYS_ROMAN)]
            day_ur = DAYS_UR[(created + attempt * 2) % len(DAYS_UR)]
            time_str = TIMES[(created + attempt) % len(TIMES)]

            utterance = tpl.format(
                svc_ur=SERVICE_URDU[svc],
                svc_ro=SERVICE_ROMAN[svc],
                name_ro=name_ro,
                name_ur=name_ur,
                day_ro=day_ro,
                day_ur=day_ur,
                time=time_str,
            )
            # Ensure high uniqueness across 200 variants per intent
            if (utterance, intent) in seen:
                suffix = f" ({attempt})" if lang != "ur" else f" (نمبر {attempt})"
                utterance = f"{utterance}{suffix}"

            seen.add((utterance, intent))
            hour = rng.randint(9, 20)
            rows.append(
                {
                    "utterance": utterance,
                    "intent": intent,
                    "service": svc,
                    "language": lang,
                    "hour_of_day": hour,
                    "utterance_length_chars": len(utterance),
                }
            )
            created += 1

    rng.shuffle(rows)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "utterance",
                "intent",
                "service",
                "language",
                "hour_of_day",
                "utterance_length_chars",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} synthetic rows at {csv_path}")
    print(f"Source note: {DATASET_SOURCE}")
    return len(rows)


async def seed_database() -> None:
    """Seed MongoDB with demo users, service catalog, sample bookings, and sample logs."""
    await connect_to_mongo()
    try:
        db = get_database()
        now = datetime.now(timezone.utc)
        tomorrow = (now + timedelta(days=1)).strftime("%Y-%m-%d")
        today = now.strftime("%Y-%m-%d")

        # 1. Demo users (1 admin + 1 regular user)
        demo_users = [
            {
                "name": "Muhammad Saif ur Rehman",
                "email": "admin@clinic.pk",
                "hashed_password": hash_password("Admin1234"),
                "role": "admin",
                "created_at": now,
            },
            {
                "name": "Ayesha Khan",
                "email": "user@clinic.pk",
                "hashed_password": hash_password("User1234"),
                "role": "user",
                "created_at": now,
            },
        ]

        user_ids: dict[str, str] = {}
        for u in demo_users:
            existing = await db["users"].find_one({"email": u["email"]})
            if existing:
                user_ids[u["email"]] = str(existing["_id"])
            else:
                res = await db["users"].insert_one(u)
                user_ids[u["email"]] = str(res.inserted_id)

        # 2. Services catalog & time slots
        await db["services_catalog"].delete_many({})
        await db["services_catalog"].insert_many(
            [
                {
                    "key": k,
                    "label": v["label"],
                    "price_pkr": v["price_pkr"],
                    "slots": TIMES,
                }
                for k, v in SERVICE_CATALOG.items()
            ]
        )

        # 3. Sample bookings (if empty)
        if await db["bookings"].count_documents({}) == 0:
            sample_user_id = user_ids["user@clinic.pk"]
            admin_user_id = user_ids["admin@clinic.pk"]
            await db["bookings"].insert_many(
                [
                    {
                        "user_id": sample_user_id,
                        "customer_name": "Ayesha Khan",
                        "phone": "0300-1234567",
                        "service": "facial",
                        "date": today,
                        "time": "15:00",
                        "status": "confirmed",
                        "notes": "Seeded Urdu voice appointment",
                        "created_at": now,
                        "updated_at": now,
                    },
                    {
                        "user_id": sample_user_id,
                        "customer_name": "Bilal Ahmed",
                        "phone": "0321-7654321",
                        "service": "dental_checkup",
                        "date": tomorrow,
                        "time": "11:30",
                        "status": "confirmed",
                        "notes": "Seeded checkup booking",
                        "created_at": now,
                        "updated_at": now,
                    },
                    {
                        "user_id": admin_user_id,
                        "customer_name": "Sana Tariq",
                        "phone": "0333-9876543",
                        "service": "haircut",
                        "date": tomorrow,
                        "time": "16:30",
                        "status": "rescheduled",
                        "notes": "Moved from morning to evening",
                        "created_at": now,
                        "updated_at": now,
                    },
                ]
            )

        # 4. Sample prediction & call logs (if empty; NEVER seeds fake metrics!)
        if await db["prediction_logs"].count_documents({}) == 0:
            await db["prediction_logs"].insert_one(
                {
                    "user_id": user_ids["user@clinic.pk"],
                    "input_text": "Mujhe kal 3 baje facial ki appointment book karni hai",
                    "language": "roman_ur",
                    "intent": "book",
                    "confidence": 0.85,
                    "confidence_source": "seeded_sample",
                    "slots": {"service": "facial", "time": "15:00"},
                    "model_version": "seeded-demo",
                    "created_at": now,
                }
            )

        if await db["call_logs"].count_documents({}) == 0:
            await db["call_logs"].insert_one(
                {
                    "user_id": user_ids["user@clinic.pk"],
                    "channel": "voice",
                    "transcript": "مجھے کل دوپہر تین بجے فیشل کی اپائنٹمنٹ بک کروانی ہے۔",
                    "language": "ur",
                    "intent": "book",
                    "confidence": 0.88,
                    "slots": {"service": "facial", "date": tomorrow, "time": "15:00"},
                    "reply_text": "جی بالکل، آپ کی فیشل اپائنٹمنٹ کل سہ پہر تین بجے بک کر دی گئی ہے۔",
                    "summary": "Caller requested a facial appointment for tomorrow at 15:00.",
                    "booking_id": None,
                    "audio_id": None,
                    "created_at": now,
                }
            )

        print("Database seeded successfully (users, services, bookings, sample logs).")
    finally:
        await close_mongo()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Urdu dataset CSV and seed MongoDB.")
    parser.add_argument("--csv-only", action="store_true", help="Only generate CSV file.")
    parser.add_argument("--regen-csv", action="store_true", help="Regenerate CSV before seeding.")
    args = parser.parse_args()

    if args.regen_csv or not DEFAULT_RAW_CSV.exists():
        generate_synthetic_csv(DEFAULT_RAW_CSV)

    if not args.csv_only:
        asyncio.run(seed_database())


if __name__ == "__main__":
    main()
