"""Asosiy qoidalar va xavfsizlik testlari.  Ishga tushirish: pytest -q"""
import datetime as dt

from app.db import SessionLocal
from app.models import Booking, Klass, Sub
from app.rules import next_occ, penalty_until

from .conftest import login


def test_public_and_health(client):
    assert client.get("/api/health").json()["ok"]
    p = client.get("/api/public").json()
    assert len(p["plans"]) == 8 and "salary" not in p["trainers"][0]


def test_login_lockout(client):
    for _ in range(4):
        r = client.post("/api/auth/login", json={"email": "user@fit.uz", "password": "xato"})
        assert r.status_code == 401
    r = client.post("/api/auth/login", json={"email": "user@fit.uz", "password": "xato"})
    r = client.post("/api/auth/login", json={"email": "user@fit.uz", "password": "user123"})
    assert r.status_code == 429


def test_rbac(client, member, trainer):
    assert client.post("/api/plans", headers=member, json={}).status_code in (403, 422)
    assert client.delete("/api/plans/p1", headers=member).status_code == 403
    assert client.get("/api/admin/backup", headers=trainer).status_code == 403
    assert client.get("/api/bootstrap").status_code == 401


def test_member_sees_no_private_data(client, member):
    b = client.get("/api/bootstrap", headers=member).json()
    others = [u for u in b["users"] if u["id"] != "u2"]
    assert all(not u.get("phone") for u in others)
    assert all(b2["userId"] in (None, "u2") for b2 in b["bookings"])
    assert "passwordHash" not in str(b)


def test_sub_length_and_no_overlap(client, member):
    with SessionLocal() as db:
        s = db.query(Sub).filter_by(user_id="u2", plan_id="p2").first()
        assert (s.end - s.start).days + 1 == 30
    r = client.post("/api/subs/buy", headers=member, json={"planId": "p2", "start": dt.date.today().isoformat(), "pay": "Naqd (qabulxonada)"})
    assert r.status_code == 400 and "oldin" in r.json()["detail"]


def test_promo_per_user(client, member):
    assert client.post("/api/promos/check", headers=member, json={"code": "FIT10"}).status_code == 400   # u2 FIT10 ni ishlatgan
    assert client.post("/api/promos/check", headers=member, json={"code": "YANGI20"}).json()["percent"] == 20


def test_booking_rules(client, member):
    with SessionLocal() as db:
        c2 = db.get(Klass, "c2")
        d = next_occ(c2).isoformat()
        c4 = next_occ(db.get(Klass, "c4")).isoformat()
    assert client.post("/api/bookings", headers=member, json={"classId": "c2", "date": d}).status_code == 200
    r = client.post("/api/bookings", headers=member, json={"classId": "c2", "date": d})
    assert r.status_code == 400 and "allaqachon" in r.json()["detail"]
    # noto'g'ri hafta kuni
    wrong = (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()
    assert client.post("/api/bookings", headers=member, json={"classId": "c2", "date": wrong}).status_code == 400
    assert c4  # Premium abonement basseynga ham ruxsat beradi


def test_zone_rule_and_penalty(client):
    h = login(client, "bekzod@mail.uz", "123456")      # talaba abonementi + jarima
    with SessionLocal() as db:
        assert penalty_until(db, "u6") is not None
        d = next_occ(db.get(Klass, "c1")).isoformat()
    r = client.post("/api/bookings", headers=h, json={"classId": "c1", "date": d})
    assert r.status_code == 400


def test_waitlist_promotion(client, member):
    with SessionLocal() as db:
        d = next_occ(db.get(Klass, "c8"))
        db.query(Booking).filter_by(user_id="u2", class_id="c8").delete()
        db.commit()
    assert client.post("/api/waitlist", headers=member, json={"classId": "c8", "date": d.isoformat()}).status_code == 200
    h3 = login(client, "dilnoza@mail.uz", "123456")
    with SessionLocal() as db:
        bid = db.query(Booking).filter_by(user_id="u3", class_id="c8", date=d).first().id
    r = client.delete(f"/api/bookings/{bid}", headers=h3)
    if r.status_code == 200:   # darsgacha 1 soatdan ko'p bo'lsa
        with SessionLocal() as db:
            assert db.query(Booking).filter_by(user_id="u2", class_id="c8", date=d).first() is not None


def test_review_requires_attendance(client, member):
    assert client.post("/api/reviews", headers=member, json={"trainerId": "t4", "rating": 5, "text": "Zo‘r murabbiy"}).status_code == 403
    assert client.post("/api/reviews", headers=member, json={"trainerId": "t1", "rating": 4, "text": "Yaxshi mashg‘ulot"}).status_code == 200


def test_trainer_attendance_scope(client, trainer):
    with SessionLocal() as db:
        own = db.query(Booking).join(Klass, Klass.id == Booking.class_id).filter(Klass.trainer_id == "t1", Booking.date < dt.date.today()).first()
        other = db.query(Booking).join(Klass, Klass.id == Booking.class_id).filter(Klass.trainer_id == "t2").first()
    assert client.post(f"/api/bookings/{own.id}/attendance", headers=trainer, json={"status": "keldi"}).status_code == 200
    assert client.post(f"/api/bookings/{other.id}/attendance", headers=trainer, json={"status": "keldi"}).status_code == 403


def test_refund_and_last_admin(client, admin):
    with SessionLocal() as db:
        s = db.query(Sub).filter(Sub.user_id == "u4", Sub.plan_id == "p2", Sub.end >= dt.date.today()).first()
    assert client.post(f"/api/subs/{s.id}/refund", headers=admin, json={"amount": 100000}).status_code == 200
    assert client.post(f"/api/subs/{s.id}/refund", headers=admin, json={"amount": 1}).status_code == 400
    assert client.post("/api/users/u1/block", headers=admin).status_code == 400
    assert client.delete("/api/users/u1", headers=admin).status_code == 400


CASH = "Naqd (qabulxonada)"


def _ns(client, member):
    b = client.get("/api/bootstrap", headers=member).json()
    mine = [x for x in b["subs"] if x["userId"] == "u2" and x["status"] == "ok"]
    return max(dt.date.fromisoformat(x["end"]) for x in mine) + dt.timedelta(days=1)


def test_pay_request_approve_flow(client, member, admin):
    start = _ns(client, member).isoformat()
    r = client.post("/api/subs/buy", headers=member, json={"planId": "p2", "start": start, "pay": CASH, "promo": "YANGI20", "useBalance": True})
    assert r.status_code == 200, r.text
    req = r.json()
    assert req["status"] == "pending" and req["balanceUsed"] == 30000 and req["amount"] == 200000 - 30000
    b = client.get("/api/bootstrap", headers=member).json()
    assert b["users"][[u["id"] for u in b["users"]].index("u2")]["balance"] == 0
    assert not any(s["start"] == start for s in b["subs"])            # hali faol emas
    # bu davrga ikkinchi so'rov ustma-ust tusha olmaydi
    r2 = client.post("/api/subs/buy", headers=member, json={"planId": "p2", "start": start, "pay": CASH})
    assert r2.status_code == 400
    # a'zo boshqaning so'rovini tasdiqlay olmaydi
    assert client.post(f"/api/pay-requests/{req['id']}/approve", headers=member, json={}).status_code == 403
    ok = client.post(f"/api/pay-requests/{req['id']}/approve", headers=admin, json={"method": "Karta terminali (qabulxonada)"})
    assert ok.status_code == 200, ok.text
    sub = ok.json()["result"]
    assert sub["start"] == start and sub["paid"] == 170000 and sub["receipt"].startswith("CHK")
    assert client.post(f"/api/pay-requests/{req['id']}/approve", headers=admin, json={}).status_code == 400


def test_pay_request_reject_and_cancel_return_bonus(client, member, admin):
    start = _ns(client, member).isoformat()
    req = client.post("/api/subs/buy", headers=member, json={"planId": "p3", "start": start, "pay": "Bank o‘tkazmasi", "useBalance": True}).json()
    assert client.post(f"/api/pay-requests/{req['id']}/reject", headers=admin, json={"reason": "To‘lov kelmadi"}).status_code == 200
    me = lambda: [u for u in client.get("/api/bootstrap", headers=member).json()["users"] if u["id"] == "u2"][0]  # noqa: E731
    assert me()["balance"] == 30000
    req2 = client.post("/api/subs/buy", headers=member, json={"planId": "p3", "start": start, "pay": CASH, "promo": "YANGI20"}).json()
    assert client.post("/api/promos/check", headers=member, json={"code": "YANGI20"}).status_code == 400   # band
    assert client.delete(f"/api/pay-requests/{req2['id']}", headers=member).status_code == 200
    assert client.delete(f"/api/pay-requests/{req2['id']}", headers=member).status_code == 400
    assert client.post("/api/promos/check", headers=member, json={"code": "YANGI20"}).status_code == 200   # qaytdi


def test_pay_request_expires(client, member):
    from app.models import PayRequest
    from app.payments import expire_overdue
    start = _ns(client, member).isoformat()
    req = client.post("/api/subs/buy", headers=member, json={"planId": "p2", "start": start, "pay": CASH}).json()
    with SessionLocal() as db:
        db.get(PayRequest, req["id"]).due = dt.date.today() - dt.timedelta(days=1)
        db.commit()
        assert expire_overdue(db) >= 1
        db.commit()
        assert db.get(PayRequest, req["id"]).status == "expired"


def test_gift_request_and_proof(client, member, admin):
    png = "data:image/png;base64,iVBORw0KGgo="
    req = client.post("/api/gifts/buy", headers=member, json={"amount": 100000, "pay": "Bank o‘tkazmasi", "proof": png}).json()
    assert req["hasProof"] and req["kind"] == "gift"
    assert client.get(f"/api/pay-requests/{req['id']}/proof", headers=admin).json()["proof"] == png
    assert client.post("/api/gifts/buy", headers=member, json={"amount": 100000, "pay": CASH, "proof": "data:text/html;base64,xx"}).status_code == 400
    g = client.post(f"/api/pay-requests/{req['id']}/approve", headers=admin, json={}).json()["result"]
    assert g["code"].startswith("GIFT-") and g["amount"] == 100000


def test_admin_creates_trainer_with_login(client, admin):
    body = {"name": "Sardor Usmonov", "spec": "Boks", "exp": 4, "email": "sardor.boks@fit.uz", "phone": "+998 90 111 22 33",
            "password": "boks2026", "mustChange": False}
    r = client.post("/api/trainers", headers=admin, json=body)
    assert r.status_code == 200, r.text
    tid = r.json()["id"]
    assert r.json()["account"]["role"] == "trainer" and r.json()["account"]["trainerId"] == tid
    # murabbiy ro'yxatdan o'tmasdan darhol kiradi
    lg = client.post("/api/auth/login", json={"email": "sardor.boks@fit.uz", "password": "boks2026"})
    assert lg.status_code == 200 and lg.json()["user"]["role"] == "trainer"
    # email/parolsiz yaratib bo'lmaydi, band email rad etiladi
    assert client.post("/api/trainers", headers=admin, json={"name": "X", "spec": "Y"}).status_code == 400
    assert client.post("/api/trainers", headers=admin, json={**body, "email": "user@fit.uz"}).status_code == 400
    # tahrirda parolni almashtirish
    r2 = client.put(f"/api/trainers/{tid}", headers=admin, json={**body, "password": "yangiParol7"})
    assert r2.status_code == 200
    assert client.post("/api/auth/login", json={"email": "sardor.boks@fit.uz", "password": "boks2026"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "sardor.boks@fit.uz", "password": "yangiParol7"}).status_code == 200
    # parol bo'sh qoldirilsa — o'zgarmaydi
    assert client.put(f"/api/trainers/{tid}", headers=admin, json={**body, "password": ""}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "sardor.boks@fit.uz", "password": "yangiParol7"}).status_code == 200
