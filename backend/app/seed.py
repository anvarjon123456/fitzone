"""Demo ma'lumotlar: bo'sh bazaga bir marta yoziladi (SEED_DEMO=true bo'lsa).
Ishlatish:  python -m app.seed --reset   (bazani tozalab qayta to'ldiradi)"""
import datetime as dt
import random
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import Base, SessionLocal, engine
from .deps import now, today
from .models import (
    Audit,
    Booking,
    Checkin,
    Counter,
    Equipment,
    Gift,
    Klass,
    Lead,
    Measure,
    Notification,
    PayRequest,
    Plan,
    Promo,
    Review,
    Sub,
    Ticket,
    Trainer,
    TSession,
    User,
    Weight,
    WLog,
    Workout,
)
from .rules import to_min
from .security import hash_password, new_id

PAYS = ["Naqd (qabulxonada)", "Karta terminali (qabulxonada)", "Bank o‘tkazmasi"]


def seed(db: Session):
    r = random.Random(7)
    t = today()
    D = lambda n: t + dt.timedelta(days=n)
    def user(id, code, name, email, pw, role="member", **kw):
        db.add(User(id=id, code=code, ref="REF" + code[3:], name=name, email=email, role=role, password_hash=hash_password(pw),
                    created=kw.pop("created", t), **kw))
    user("u1", "FZ-1001", "Admin Aliyev", "admin@fit.uz", "admin123", "admin", phone="+998 90 000 00 01", created=D(-200))
    user("u2", "FZ-1002", "Jasur Karimov", "user@fit.uz", "user123", phone="+998 91 111 22 33", created=D(-170), goal=75, height=178, age=27, balance=30000)
    user("u3", "FZ-1003", "Dilnoza Rahimova", "dilnoza@mail.uz", "123456", phone="+998 93 222 33 44", created=D(-120), referred_by="u2")
    user("u4", "FZ-1004", "Sardor Tursunov", "sardor@mail.uz", "123456", phone="+998 94 333 44 55", created=D(-60))
    user("u5", "FZ-1005", "Madina Yusupova", "madina@mail.uz", "123456", phone="+998 95 444 55 66", created=D(-95))
    user("u6", "FZ-1006", "Bekzod Olimov", "bekzod@mail.uz", "123456", phone="+998 97 555 66 77", created=D(-62))
    user("u7", "FZ-1007", "Nilufar Ergasheva", "nilufar@mail.uz", "123456", phone="+998 99 666 77 88", created=D(-80), blocked=True)
    user("u8", "FZ-1008", "Aziz Qodirov", "trainer@fit.uz", "trainer123", "trainer", trainer_id="t1", phone="+998 90 777 88 99", created=D(-190))
    user("u9", "FZ-1009", "Malika Saidova", "malika@fit.uz", "123456", "trainer", trainer_id="t2", phone="+998 90 888 99 00", created=D(-185))
    user("u10", "FZ-1010", "Lola Yusupova", "lola@mail.uz", "123456", phone="+998 95 444 55 67", created=D(-8))

    P = lambda **k: db.add(Plan(**k))
    P(id="p1", name="Kunlik tashrif", category="Trenajyor zali", type="Kunlik", days=1, price=40000, features="Trenajyor zali, Kiyim almashtirish xonasi, Dush", zones=["gym"], freeze_max=0)
    P(id="p2", name="Standart oylik", category="Trenajyor zali", type="Oylik", days=30, price=250000, features="Cheksiz tashrif, Trenajyor zali, Shaxsiy shkafcha, 7 kungacha muzlatish", zones=["gym"], freeze_max=7)
    P(id="p3", name="Fitnes + Yoga", category="Guruh mashg‘ulotlari", type="Oylik", days=30, price=350000, features="Barcha guruh darslari, Yoga va pilates, Trenajyor zali, 14 kungacha muzlatish", zones=["gym", "group"], freeze_max=14)
    P(id="p4", name="Choraklik Premium", category="Premium", type="Choraklik", days=90, price=900000, features="Hamma zallar va basseyn, 4 ta shaxsiy mashg‘ulot, Sauna, 30 kungacha muzlatish", zones=["gym", "group", "pool"], freeze_max=30, pt=4)
    P(id="p5", name="Yillik VIP", category="Premium", type="Yillik", days=365, price=3000000, features="Hamma zallar va basseyn, 24 ta shaxsiy mashg‘ulot, Ovqatlanish rejasi, Sauna va SPA, 60 kungacha muzlatish", zones=["gym", "group", "pool"], freeze_max=60, pt=24)
    P(id="p6", name="Basseyn oylik", category="Basseyn", type="Oylik", days=30, price=300000, features="Basseyn, Aqua aerobika va suzish darslari, Sauna", zones=["pool"], freeze_max=7)
    P(id="p7", name="Talabalar uchun", category="Trenajyor zali", type="Oylik", days=30, price=180000, features="Talaba guvohnomasi bilan, Faqat 08:00–16:00, Trenajyor zali", zones=["gym"], time_from="08:00", time_to="16:00", freeze_max=0)
    P(id="p8", name="Oilaviy oylik", category="Oilaviy", type="Oylik", days=30, price=750000, features="3 kishigacha (o‘zingiz + 2 oila a’zosi), Trenajyor zali, Guruh darslari, Basseyn", zones=["gym", "group", "pool"], freeze_max=14, family=2)

    for k in [dict(id="t1", name="Aziz Qodirov", spec="Bodibilding va kuch", exp=8, emoji="🏋️", bio="Respublika chempionati sovrindori. Mushak massasini oshirish bo‘yicha mutaxassis.", price=120000, salary=3000000, per_class=50000, commission=40),
              dict(id="t2", name="Malika Saidova", spec="Yoga va stretching", exp=6, emoji="🧘", bio="Xalqaro sertifikatlangan yoga instruktori.", price=100000, salary=2800000, per_class=50000, commission=40),
              dict(id="t3", name="Rustam Nazarov", spec="Crossfit va HIIT", exp=5, emoji="🔥", bio="Vazn tashlash va chidamlilik dasturlari muallifi.", price=110000, salary=2600000, per_class=45000, commission=35),
              dict(id="t4", name="Kamola Xasanova", spec="Suzish va aqua", exp=7, emoji="🏊", bio="Sport ustasi, bolalar va kattalar uchun suzish murabbiyi.", price=100000, salary=2700000, per_class=45000, commission=35)]:
        db.add(Trainer(**k))
    C = [("c1", "Ertalabki yoga", "t2", 0, "07:00", 60, 15, "Yoga zali", "group"), ("c2", "Crossfit", "t3", 0, "18:00", 50, 12, "Funksional zal", "group"),
         ("c3", "Kuch mashg‘uloti", "t1", 1, "19:00", 60, 10, "Trenajyor zali", "gym"), ("c4", "Aqua aerobika", "t4", 2, "10:00", 45, 20, "Basseyn", "pool"),
         ("c5", "Stretching", "t2", 2, "20:00", 45, 15, "Yoga zali", "group"), ("c6", "HIIT", "t3", 3, "18:30", 40, 14, "Funksional zal", "group"),
         ("c7", "Pilates", "t2", 4, "09:00", 55, 12, "Yoga zali", "group"), ("c8", "Bodibilding asoslari", "t1", 4, "19:00", 60, 3, "Trenajyor zali", "gym"),
         ("c9", "Suzish darsi", "t4", 5, "11:00", 60, 10, "Basseyn", "pool"), ("c10", "Oilaviy fitnes", "t3", 6, "12:00", 60, 20, "Funksional zal", "group"),
         ("c11", "Erkin kuch zali", "t1", 5, "17:00", 90, 12, "Trenajyor zali", "gym")]
    classes = {}
    for c in C:
        k = Klass(id=c[0], title=c[1], trainer_id=c[2], day=c[3], time=c[4], dur=c[5], cap=c[6], room=c[7], zone=c[8])
        classes[k.id] = k
        db.add(k)
    db.flush()

    plans = {p.id: p for p in db.scalars(select(Plan))}
    rc = [1000]
    def mk(uid, pid, start, **o):
        p = plans[pid]
        rc[0] += 1
        s = Sub(id=new_id(), receipt=o.pop("receipt", f"CHK-{rc[0]}"), user_id=uid, plan_id=pid, start=start, end=start + dt.timedelta(days=p.days - 1),
                price=o.pop("price", p.price), paid=o.pop("paid", p.price), pt_left=o.pop("pt_left", p.pt), pay=o.pop("pay", r.choice(PAYS)),
                created=start, **o)
        db.add(s)
        return s
    mk("u2", "p2", D(-160)); mk("u2", "p3", D(-125), promo="FIT10", price=315000, paid=315000); mk("u2", "p4", D(-20), pt_left=2, pay="Karta terminali (qabulxonada)")
    mk("u3", "p5", D(-100), pt_left=19); mk("u3", "p6", D(-140))
    mk("u4", "p2", D(-26), pay="Bank o‘tkazmasi"); mk("u4", "p1", D(-55)); mk("u4", "p2", D(-150))
    mk("u5", "p6", D(-70)); mk("u5", "p2", D(-110)); fam = mk("u5", "p8", D(-8), pay="Karta terminali (qabulxonada)")
    mk("u10", "p8", fam.start, price=0, paid=0, family_of=fam.id, receipt="—", pay="Oilaviy")
    mk("u6", "p7", D(-10), pay="Naqd (kassada)"); mk("u6", "p1", D(-33))
    mk("u6", "p2", D(-62), status="refunded", refund={"amount": 200000, "date": D(-55).isoformat(), "reason": "Sog‘lig‘i sababli bekor qildi"})
    mk("u7", "p3", D(-70))
    db.add(Counter(name="receipt", value=rc[0] + 100))

    mon = t - dt.timedelta(days=t.weekday())
    seen = set()
    def bk(uid, cid, d, st="band"):
        if (uid, cid, d) in seen:
            for b in db.new:
                if isinstance(b, Booking) and (b.user_id, b.class_id, b.date) == (uid, cid, d):
                    b.status = st
            return
        seen.add((uid, cid, d))
        db.add(Booking(id=new_id(), user_id=uid, class_id=cid, date=d, status=st, created=d - dt.timedelta(days=2)))
    pools = {"group": ["u2", "u3", "u5", "u10"], "gym": ["u2", "u4", "u6", "u3"], "pool": ["u3", "u5", "u10"]}
    for w in (-2, -1):
        for c in classes.values():
            d = mon + dt.timedelta(days=7 * w + c.day)
            for u in pools[c.zone]:
                if r.random() < .55:
                    bk(u, c.id, d, "keldi" if r.random() < .85 else "kelmadi")
    occ = lambda cid, w: mon + dt.timedelta(days=7 * w + classes[cid].day)
    for u, cid, w, st in [("u2", "c1", -1, "keldi"), ("u2", "c6", -1, "keldi"), ("u4", "c2", -1, "keldi"), ("u4", "c3", -1, "keldi"), ("u5", "c4", -1, "keldi"),
                          ("u6", "c3", -2, "kelmadi"), ("u6", "c8", -2, "kelmadi"), ("u6", "c11", -1, "kelmadi"), ("u4", "c3", -2, "kelmadi")]:
        bk(u, cid, occ(cid, w), st)
    def nxt(cid):
        c = classes[cid]
        d = mon + dt.timedelta(days=c.day)
        if d < t or (d == t and to_min(c.time) <= to_min(now().strftime("%H:%M"))):
            d += dt.timedelta(days=7)
        return d
    for u, cid in [("u2", "c1"), ("u2", "c6"), ("u3", "c1"), ("u5", "c4"), ("u10", "c4"), ("u3", "c8"), ("u4", "c8"), ("u2", "c8"), ("u3", "c7"), ("u5", "c5"), ("u4", "c3")]:
        bk(u, cid, nxt(cid))

    for k in [("u2", "t1", 2, "15:00", "Tasdiqlangan", "Ko‘krak va yelka", True), ("u3", "t2", 1, "08:00", "Kutilmoqda", "", True),
              ("u5", "t4", 3, "14:00", "Kutilmoqda", "Suzish texnikasi", False), ("u4", "t1", 1, "16:00", "Kutilmoqda", "Massa yig‘ish dasturi", False),
              ("u2", "t1", -6, "17:00", "Yakunlangan", "Oyoq kuni", True), ("u3", "t2", -9, "08:00", "Yakunlangan", "Stretching", True), ("u4", "t3", -4, "15:00", "Yakunlangan", "", False)]:
        db.add(TSession(id=new_id(), user_id=k[0], trainer_id=k[1], date=D(k[2]), time=k[3], status=k[4], note=k[5], from_package=k[6]))
    for to, frm, typ, title, text, d in [(None, "u1", "📢", "FitZone’ga xush kelibsiz!", "Darslar endi aniq sana bo‘yicha band qilinadi. “Dars jadvali” bo‘limiga o‘ting.", -3),
                                         (None, "u1", "🎁", "Aksiya: FIT10", "Barcha abonementlarga 10% chegirma! Promokod: FIT10 (har kim uchun 1 marta)", -1),
                                         ("u2", "u8", "✅", "Shaxsiy mashg‘ulot tasdiqlandi", "Aziz Qodirov bilan mashg‘ulotingiz tasdiqlandi.", 0),
                                         ("admins", "u3", "🕒", "Yangi band qilish so‘rovi", "Dilnoza Rahimova Malika Saidova bilan mashg‘ulot so‘radi.", 0),
                                         ("u8", "u4", "🕒", "Yangi so‘rov", "Sardor Tursunov sizdan shaxsiy mashg‘ulot so‘radi.", 0),
                                         ("u6", "u1", "⚠️", "Band qilishda cheklov", "Oxirgi 30 kunda 3 marta darsga kelmadingiz — 7 kun davomida guruh darslariga yozila olmaysiz.", -1)]:
        db.add(Notification(id=new_id(), to_target=to, from_user=frm, type=typ, title=title, text=text, created=D(d), read_by=[frm] if to is None else []))
    for u, tr, rt, tx, d, rep in [("u2", "t1", 5, "Juda professional murabbiy, 3 oyda natija ko‘rdim!", -5, "Rahmat, Jasur! Davom etamiz 💪"),
                                  ("u3", "t2", 5, "Yoga darslari ajoyib, juda tinchlantiradi.", -8, None), ("u4", "t3", 4, "Mashg‘ulotlar qiyin, lekin samarali.", -3, None),
                                  ("u5", "t4", 5, "Suzishni noldan o‘rgandim, rahmat!", -4, None), ("u4", "t1", 5, "Har bir mashqni tushuntirib beradi.", -6, None)]:
        db.add(Review(id=new_id(), user_id=u, trainer_id=tr, rating=rt, text=tx, created=D(d), reply=rep))
    hrs = [7, 7, 8, 9, 12, 17, 18, 18, 19, 19, 20, 21]
    seenc = set()
    for i in range(1, 75):
        for u in ["u2", "u3", "u4", "u5", "u6", "u10"]:
            if u == "u10" and i > 8:
                continue
            if r.random() < .4:
                h = r.choice([9, 11, 13, 15]) if u == "u6" else r.choice(hrs)
                seenc.add((u, D(-i)))
                db.add(Checkin(id=new_id(), user_id=u, date=D(-i), time=f"{h:02d}:{r.randint(0, 59):02d}", by="u1"))
    for i in (1, 2, 3):
        if ("u2", D(-i)) not in seenc:
            db.add(Checkin(id=new_id(), user_id="u2", date=D(-i), time="18:10", by="u1"))
    for i, w in enumerate([84, 83.2, 82.5, 82.8, 81.6, 80.9, 80.1, 79.4]):
        db.add(Weight(id=new_id(), user_id="u2", date=D(-(7 - i) * 10), weight=w))
    for i, (wa, ch, hi, ar, fa) in enumerate([(96, 104, 100, 36, 22), (94, 104, 99, 36.5, 21), (92, 105, 98, 37, 19.5), (90, 106, 98, 37.5, 18)]):
        db.add(Measure(id=new_id(), user_id="u2", date=D(-(3 - i) * 20), waist=wa, chest=ch, hips=hi, arm=ar, fat=fa))
    for ex, day, sets, reps, w in [("e1", 0, 4, "8", 60), ("e4", 0, 4, "8", 70), ("e14", 0, 3, "60 son", 0), ("e7", 2, 4, "8", 0), ("e10", 2, 3, "10", 14),
                                   ("e12", 2, 3, "12", 12), ("e16", 4, 1, "20 daq", 0), ("e2", 4, 3, "12", 120)]:
        db.add(Workout(id=new_id(), user_id="u2", ex_id=ex, day=day, sets=sets, reps=reps, weight=w))
    for i in range(6):
        db.add(WLog(id=new_id(), user_id="u2", date=D(-(6 - i) * 7 - 1), items=[{"exId": "e1", "sets": 4, "reps": "8", "weight": 50 + i * 4},
                                                                                {"exId": "e4", "sets": 4, "reps": "8", "weight": 55 + i * 3},
                                                                                {"exId": "e14", "sets": 3, "reps": "60 son", "weight": 0}]))
    for c, pc, act, lim, uses, until in [("FIT10", 10, True, 100, 14, D(40)), ("TALABA15", 15, True, 0, 6, None), ("YANGI20", 20, True, 50, 9, D(90)), ("YOZ25", 25, False, 30, 30, D(-60))]:
        db.add(Promo(id=new_id(), code=c, percent=pc, active=act, limit=lim, per_user=1, uses=uses, until=until))
    db.add(Gift(id=new_id(), code="GIFT-7K2M-QX", amount=200000, buyer_id="u2", created=D(-12), pay="Naqd (qabulxonada)", receipt="CHK-1090"))
    # To'lovi kutilayotgan so'rovlar (admin "To'lovlar → Tasdiqlash kutilmoqda" bo'limida ko'radi)
    ts = now().replace(tzinfo=None)
    db.add(PayRequest(id=new_id(), kind="sub", user_id="u4", plan_id="p2", start=D(4), price=250000, amount=250000, method="Naqd (qabulxonada)",
                      note="Ertaga kechqurun kelib to‘layman", status="pending", created=ts - dt.timedelta(hours=5), due=D(2)))
    db.add(PayRequest(id=new_id(), kind="sub", user_id="u6", plan_id="p3", start=D(0), price=350000, amount=350000, method="Bank o‘tkazmasi",
                      note="Bank ilovasi orqali o‘tkazdim", status="pending", created=ts - dt.timedelta(hours=1), due=D(3)))
    db.add(Gift(id=new_id(), code="GIFT-A9P4-ZD", amount=100000, buyer_id="u1", redeemed_by="u3", created=D(-30), redeemed_at=D(-28), pay="Admin"))
    for n, cat, q, st, sv in [("Yugurish yo‘lakchasi", "Kardio", 8, "Ishlaydi", -30), ("Velotrenajyor", "Kardio", 6, "Ishlaydi", -45), ("Elliptik trenajyor", "Kardio", 4, "Ta’mirda", -2),
                              ("Smit mashinasi", "Kuch", 2, "Ishlaydi", -60), ("Gantellar to‘plami (2–40 kg)", "Erkin og‘irlik", 1, "Ishlaydi", -100),
                              ("Leg press", "Kuch", 2, "Nosoz", -120), ("Krossover", "Kuch", 1, "Ishlaydi", -20), ("Yoga gilamchalari", "Aksessuar", 30, "Ishlaydi", -10)]:
        db.add(Equipment(id=new_id(), name=n, category=cat, qty=q, status=st, service=D(sv)))
    db.add(Ticket(id=new_id(), user_id="u2", subject="Shkafcha kaliti", status="Javob berildi", created=D(-2), messages=[
        {"from": "u2", "text": "Assalomu alaykum, 24-shkafcha kalitini yo‘qotib qo‘ydim. Nima qilsam bo‘ladi?", "at": D(-2).isoformat()},
        {"from": "u1", "text": "Va alaykum assalom! Qabulxonaga kelsangiz, zaxira kalit beramiz.", "at": D(-2).isoformat()}]))
    db.add(Ticket(id=new_id(), user_id="u5", subject="Basseyn ish vaqti", status="Ochiq", created=D(-1), messages=[
        {"from": "u5", "text": "Basseyn yakshanba kunlari ishlaydimi?", "at": D(-1).isoformat()}]))
    db.add(Lead(id=new_id(), name="Otabek", phone="+998 90 123 45 67", msg="Oilaviy abonement bormi?", created=D(-1)))
    db.add(Audit(id=new_id(), at=now().replace(tzinfo=None), user_id="u1", action="Tizim ishga tushirildi (demo ma’lumotlar)"))
    db.commit()


def ensure_seed():
    """Ilova ishga tushganda: bazada foydalanuvchi bo'lmasa — demo ma'lumot yoziladi."""
    with SessionLocal() as db:
        if not db.scalar(select(User).limit(1)):
            seed(db)


def reset():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)


if __name__ == "__main__":
    if "--reset" in sys.argv:
        reset()
        print("Baza tozalandi va demo ma'lumotlar yozildi.")
    else:
        Base.metadata.create_all(engine)
        ensure_seed()
        print("Tayyor.")
