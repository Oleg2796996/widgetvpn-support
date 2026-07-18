#!/usr/bin/env python3
import argparse
import csv
import os
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urlencode
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests

COURTS = {
    "central": {
        "name": "Центральный районный суд г. Сочи",
        "base": "https://sochi-centralny--krd.sudrf.ru",
        "supported": False,
    },
    "xostinsky": {
        "name": "Хостинский районный суд г. Сочи",
        "base": "https://sochi-xostinsky--krd.sudrf.ru",
        "supported": True,
    },
    "kraevoi": {
        "name": "Краснодарский краевой суд",
        "base": "https://kraevoi--krd.sudrf.ru",
        "supported": True,
    },
    "4kas": {
        "name": "Четвертый кассационный суд общей юрисдикции",
        "base": "https://4kas.sudrf.ru",
        "supported": True,
    },
}

SEARCH_URL = "/modules.php?name=sud_delo&name_op=sf&delo_id=1540005&new=5&srv_num=1"

S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (OpenClaw court parser)"})
requests.packages.urllib3.disable_warnings()  # type: ignore[attr-defined]


@dataclass
class Result:
    court: str
    case_number: str = ""
    date: str = ""
    participants: str = ""
    judge: str = ""
    result: str = ""
    link: str = ""
    note: str = ""


class FormParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self.cur = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.cur = {"attrs": attrs, "inputs": []}
        elif self.cur is not None and tag in ("input", "select", "textarea", "button", "option"):
            self.cur["inputs"].append((tag, attrs))

    def handle_endtag(self, tag):
        if tag == "form" and self.cur is not None:
            self.forms.append(self.cur)
            self.cur = None


def fetch(url: str) -> str:
    r = S.get(url, timeout=30, verify=False)
    r.raise_for_status()
    return r.text


def form_fields(html: str) -> List[dict]:
    fp = FormParser(); fp.feed(html)
    return fp.forms


def title_of(html: str) -> str:
    m = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s)


def build_query_params(form_inputs: List[Tuple[str, dict]], args: argparse.Namespace, captcha: Optional[str]) -> Dict[str, str]:
    params: Dict[str, str] = {}
    for tag, attrs in form_inputs:
        name = attrs.get("name")
        if not name:
            continue
        t = (attrs.get("type") or "").lower()
        value = attrs.get("value", "")
        if t == "hidden":
            params[name] = value
        elif t in ("text", "search"):
            # Fill the most common field families; leave the rest untouched.
            lower = name.lower()
            if args.name and ("parts__name" in lower or "parts__namess" in lower):
                params[name] = args.name
            elif args.case_number and ("case_number" in lower or "case__case_numberss" in lower or "judicial_uid" in lower or "uid" in lower):
                # Some fields appear in multiple variants; let all matching ones receive the same search text.
                if "uid" in lower or "judicial_uid" in lower:
                    params[name] = args.uid or args.case_number
                else:
                    params[name] = args.case_number
            elif args.uid and ("uid" in lower or "judicial_uid" in lower):
                params[name] = args.uid
            elif args.date_from and lower.endswith(("entry_date1d", "result_date1d", "publ_date1d")):
                params[name] = args.date_from
            elif args.date_to and lower.endswith(("entry_date2d", "result_date2d", "publ_date2d")):
                params[name] = args.date_to
            elif args.judge and "judge" in lower:
                params[name] = args.judge
            elif args.participant and ("parts__name" in lower or "parts__namess" in lower):
                params[name] = args.participant
        elif t == "checkbox" and attrs.get("checked") is not None:
            params[name] = value or "on"

    if captcha is not None:
        # most sites use these names in current sudrf forms
        params["captcha"] = captcha
    return params


def extract_results(html: str, court_name: str) -> List[Result]:
    soup_text = re.sub(r"\s+", " ", strip_tags(html))
    if any(x in soup_text.lower() for x in ["дел не назначено", "информация временно недоступна", "попробуйте обратиться позже"]):
        return []

    results: List[Result] = []

    # Heuristic table parsing: rows with case numbers and dates.
    for tr in re.finditer(r"<tr[^>]*>(.*?)</tr>", html, re.S | re.I):
        row = tr.group(1)
        cells = [re.sub(r"\s+", " ", strip_tags(c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S | re.I)]
        if not cells:
            continue
        joined = " | ".join(cells)
        if re.search(r"\d{2}\.\d{2}\.\d{4}", joined) or re.search(r"\b\d{1,4}/\d{1,4}/\d{4,5}\b", joined):
            if len(joined) < 8:
                continue
            r = Result(court=court_name)
            r.date = next((c for c in cells if re.search(r"\d{2}\.\d{2}\.\d{4}", c)), "")
            r.case_number = next((c for c in cells if re.search(r"\b\d{1,4}/\d{1,4}/\d{4,5}\b", c)), "")
            r.participants = next((c for c in cells if any(ch.isalpha() for ch in c) and len(c) > 3), "")
            r.judge = next((c for c in cells if "суд" not in c.lower() and "дел" not in c.lower() and any(w in c.lower() for w in ["судья", "judge"])), "")
            r.result = cells[-1] if len(cells) >= 2 else ""
            r.link = next((re.sub(r"\s+", " ", strip_tags(a)).strip() for a in re.findall(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", row, re.S | re.I)), "")
            r.note = joined[:200]
            results.append(r)

    # de-dup
    seen = set(); uniq: List[Result] = []
    for r in results:
        key = (r.case_number, r.date, r.participants, r.result, r.note)
        if key not in seen:
            seen.add(key)
            uniq.append(r)
    return uniq


def print_captcha_hint(html: str, out_dir: Path) -> None:
    m = re.search(r"<img[^>]+src=[\"']data:\s*image/png;base64,\s*([^\"']+)[\"']", html, re.I)
    if not m:
        print("  captcha: present, but image wasn't found in HTML")
        return
    b64 = re.sub(r"\s+", "", m.group(1))
    out_dir.mkdir(parents=True, exist_ok=True)
    img_path = out_dir / "captcha.png"
    import base64
    img_path.write_bytes(base64.b64decode(b64))
    print(f"  captcha image saved: {img_path}")
    print("  open it and pass --captcha <text>")


def run_court(key: str, args: argparse.Namespace) -> List[Result]:
    court = COURTS[key]
    url = court["base"] + SEARCH_URL
    html = fetch(url)
    forms = form_fields(html)
    print(f"[{court['name']}] title={title_of(html)} forms={len(forms)}")
    if not court["supported"]:
        print("  live search form not reliably available right now")
        return []
    if len(forms) < 2:
        print("  no usable search form found")
        return []

    search_form = forms[1]
    has_captcha = any((attrs.get("name") == "captcha" or attrs.get("name") == "captchaid") for _, attrs in search_form["inputs"])
    captcha = args.captcha
    if has_captcha and not captcha:
        print("  captcha required")
        print_captcha_hint(html, Path("state") / "captcha")
        return []

    params = build_query_params(search_form["inputs"], args, captcha)
    action = search_form["attrs"].get("action") or "/modules.php"
    method = (search_form["attrs"].get("method") or "get").lower()
    target = court["base"] + action
    query = urlencode(params, doseq=True)
    final_url = f"{target}?{query}" if method == "get" else target

    if args.dry_run:
        print(f"  dry-run url: {final_url}")
        return []

    if method == "get":
        page = fetch(final_url)
    else:
        r = S.post(target, data=params, timeout=30, verify=False)
        r.raise_for_status()
        page = r.text

    rows = extract_results(page, court["name"])
    print(f"  results={len(rows)}")
    return rows


def main():
    ap = argparse.ArgumentParser(description="Search sudrf courts for Sochi/Krasnodar courts")
    ap.add_argument("--court", choices=list(COURTS.keys()) + ["all"], default="all")
    ap.add_argument("--name", default="", help="participant/person name")
    ap.add_argument("--participant", default="", help="alias for --name")
    ap.add_argument("--case-number", default="", help="case number")
    ap.add_argument("--uid", default="", help="judicial UID")
    ap.add_argument("--date-from", default="", help="date from DD.MM.YYYY")
    ap.add_argument("--date-to", default="", help="date to DD.MM.YYYY")
    ap.add_argument("--judge", default="", help="judge")
    ap.add_argument("--captcha", default="", help="manual captcha text")
    ap.add_argument("--csv", default="", help="write results to CSV")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not args.participant:
        args.participant = args.name

    keys = list(COURTS.keys()) if args.court == "all" else [args.court]
    all_rows: List[Result] = []
    for key in keys:
        try:
            all_rows.extend(run_court(key, args))
        except Exception as e:
            print(f"[{COURTS[key]['name']}] ERROR: {e}")

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["court", "case_number", "date", "participants", "judge", "result", "link", "note"])
            for r in all_rows:
                w.writerow([r.court, r.case_number, r.date, r.participants, r.judge, r.result, r.link, r.note])
        print(f"wrote {args.csv}")

if __name__ == "__main__":
    main()
