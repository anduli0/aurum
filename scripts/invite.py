"""초대장 관리. 초대받은 사람만 사이트에 들어오게 한다.

사용: python scripts/invite.py new --to "김OO 님" [--note "덧붙이는 한 줄"]   → 초대 링크를 출력한다 (코드는 이때 한 번만 보인다)
      python scripts/invite.py list
      python scripts/invite.py revoke --to "김OO 님"
코드는 SHA-256 해시로만 저장한다. 서한 본문은 company/letter.md 를 고쳐 쓴다.
shortcut: 정적 사이트의 클라이언트 측 관문이라 보안 장치가 아니다. 공개 저장소의 자료는 누구나 볼 수 있다.
          진짜로 막으려면 저장소를 비공개로 돌리고 접근 제어가 있는 호스팅(예: Cloudflare Access)으로 옮긴다.
"""
import argparse
import datetime as dt
import hashlib
import secrets

from common import API, COMPANY, read_json, write_json

PAGES = "https://anduli0.github.io/aurum/"
P = COMPANY / "invites.json"


def h(code):
    return hashlib.sha256(code.encode()).hexdigest()


def export():
    inv = read_json(P, {"invites": []})
    body = (COMPANY / "letter.md").read_text(encoding="utf-8") if (COMPANY / "letter.md").exists() else ""
    import re
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S).strip()
    write_json(API / "invites.json", {"enabled": bool([i for i in inv["invites"] if not i.get("revoked")]),
                                      "keys": [{"h": i["h"], "to": i["to"], "note": i.get("note", ""), "date": i["date"]} for i in inv["invites"] if not i.get("revoked")]})
    write_json(API / "letter.json", {"paragraphs": [p.strip().replace("\n", " ") for p in body.split("\n\n") if p.strip()],
                                     "signer": "Minkyu An", "role": "AURUM 오너", "signature": "img/signature.png"})


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new"); n.add_argument("--to", required=True); n.add_argument("--note", default="")
    sub.add_parser("list")
    r = sub.add_parser("revoke"); r.add_argument("--to", required=True)
    a = ap.parse_args()
    inv = read_json(P, {"invites": []})
    if a.cmd == "new":
        code = secrets.token_urlsafe(9)
        inv["invites"].append({"h": h(code), "to": a.to, "note": a.note, "date": dt.date.today().isoformat()})
        write_json(P, inv)
        export()
        print(f"{a.to} 초대 링크: {PAGES}#/invite?k={code}")
        print("코드는 저장하지 않으므로 지금 복사해 두십시오. 사이트에 반영하려면 커밋·배포가 필요합니다.")
    elif a.cmd == "list":
        for i in inv["invites"]:
            print(i["date"], i["to"], "(취소됨)" if i.get("revoked") else "")
    else:
        for i in inv["invites"]:
            if i["to"] == a.to:
                i["revoked"] = True
        write_json(P, inv)
        export()
        print(f"{a.to} 초대를 취소했습니다.")


if __name__ == "__main__":
    main()
