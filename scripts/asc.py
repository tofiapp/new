#!/usr/bin/env python3
"""Pomocník pro App Store Connect API (běží v GitHub Actions).

  asc.py bundle   – zaregistruje Bundle ID (když ještě není) a vypíše Team ID
  asc.py app      – ověří, že v App Store Connect existuje aplikace s tímhle Bundle ID
  asc.py testers  – založí interní skupinu TestFlightu a přidá do ní všechny členy týmu
"""
import json, os, sys, time, urllib.request, urllib.error
import jwt  # PyJWT

BUNDLE = os.environ.get("BUNDLE_ID", "cz.tofiapp.betonhry")
API = "https://api.appstoreconnect.apple.com/v1"


def token():
    key = open(os.path.expanduser(os.environ["ASC_KEY_PATH"])).read()
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1000,
                       "aud": "appstoreconnect-v1"}, key, algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + token(),
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw.decode(errors="replace")}


def die(msg):
    print("::error::" + msg)
    sys.exit(1)


def bundle():
    st, r = call("GET", "/bundleIds?filter[identifier]=" + BUNDLE)
    if st == 401:
        die("Apple odmítl klíč (401). Zkontroluj secrets ASC_KEY_ID, ASC_ISSUER_ID a ASC_KEY.")
    if st == 403:
        die("Klíč nemá dost práv (403). Vytvoř TÝMOVÝ klíč (Team Key) s rolí Admin.")
    items = [i for i in r.get("data", []) if i["attributes"]["identifier"] == BUNDLE]
    if not items:
        st, r = call("POST", "/bundleIds", {"data": {"type": "bundleIds", "attributes": {
            "identifier": BUNDLE, "name": "Beton hry", "platform": "IOS"}}})
        if st not in (200, 201):
            die("Nepodařilo se zaregistrovat Bundle ID: %s %s" % (st, json.dumps(r)[:600]))
        items = [r["data"]]
        print("Bundle ID %s zaregistrováno." % BUNDLE)
    team = os.environ.get("APPLE_TEAM_ID") or items[0]["attributes"].get("seedId", "")
    if not team:
        die("Nepodařilo se zjistit Team ID. Přidej secret APPLE_TEAM_ID.")
    print("Team ID: " + team)
    with open(os.environ.get("GITHUB_ENV", "/dev/null"), "a") as f:
        f.write("TEAM_ID=%s\n" % team)


def app_id():
    st, r = call("GET", "/apps?filter[bundleId]=" + BUNDLE)
    d = r.get("data", [])
    return d[0]["id"] if d else None


def app():
    aid = app_id()
    if not aid:
        die("V App Store Connect zatím není aplikace s Bundle ID %s. Založ ji: appstoreconnect.apple.com "
            "→ Aplikace → + → Nová aplikace (iOS, název Beton hry, Bundle ID %s, SKU betonhry) "
            "a pusť tenhle workflow znovu." % (BUNDLE, BUNDLE))
    print("Aplikace existuje, id " + aid)


def testers():
    aid = app_id()
    if not aid:
        return print("Aplikace nenalezena, přeskakuji testery.")
    st, r = call("GET", "/apps/%s/betaGroups?limit=50" % aid)
    grp = next((g for g in r.get("data", []) if g["attributes"].get("isInternalGroup")), None)
    if not grp:
        st, r = call("POST", "/betaGroups", {"data": {"type": "betaGroups",
            "attributes": {"name": "Já", "isInternalGroup": True, "hasAccessToAllBuilds": True},
            "relationships": {"app": {"data": {"type": "apps", "id": aid}}}}})
        if st not in (200, 201):
            return print("Interní skupinu se nepodařilo založit (%s): %s" % (st, json.dumps(r)[:400]))
        grp = r["data"]
        print("Založena interní skupina TestFlightu „Já“.")
    gid = grp["id"]
    st, r = call("GET", "/users?limit=50")
    for u in r.get("data", []):
        a = u["attributes"]
        email = a.get("username") or a.get("email")
        if not email:
            continue
        st2, r2 = call("POST", "/betaTesters", {"data": {"type": "betaTesters",
            "attributes": {"email": email, "firstName": a.get("firstName") or "", "lastName": a.get("lastName") or ""},
            "relationships": {"betaGroups": {"data": [{"type": "betaGroups", "id": gid}]}}}})
        if st2 in (200, 201):
            print("Tester přidán: " + email)
            continue
        # tester už existuje -> jen ho přidej do skupiny
        st3, r3 = call("GET", "/betaTesters?filter[email]=" + email)
        for t in r3.get("data", []):
            call("POST", "/betaGroups/%s/relationships/betaTesters" % gid,
                 {"data": [{"type": "betaTesters", "id": t["id"]}]})
            print("Tester ve skupině: " + email)


if __name__ == "__main__":
    {"bundle": bundle, "app": app, "testers": testers}[sys.argv[1]]()
