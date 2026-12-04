"""Build the CV site from cv.json.

Writes index.html, one page per role, and (with --pdf) a PDF per role
using headless Microsoft Edge or Chrome. Run: python build.py [--pdf]
"""
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROLE_ORDER = ["cs", "seo", "data"]


def load():
    return json.loads((ROOT / "cv.json").read_text(encoding="utf-8"))


def e(text):
    return html.escape(text, quote=True)


def pdf_name(key):
    return f"pdf/zubair-abdullah-cv-{key}.pdf"


def contact_line(person):
    parts = [e(person["location"])]
    if person.get("email"):
        parts.append(f'<a href="mailto:{e(person["email"])}">{e(person["email"])}</a>')
    if person.get("phone"):
        parts.append(e(person["phone"]))
    if person.get("linkedin"):
        url = person["linkedin"]
        parts.append(f'<a href="{e(url)}">{e(url.replace("https://", ""))}</a>')
    return " | ".join(parts)


def nav(data, active):
    links = []
    for key in ROLE_ORDER:
        role = data["roles"][key]
        cur = ' aria-current="page"' if key == active else ""
        links.append(f'<a href="{role["file"]}"{cur}>{e(role["label"])}</a>')
    pdf = ""
    if active:
        pdf = f'<a class="pdf" href="{pdf_name(active)}" download>Unduh PDF</a>'
    return f'<nav class="tabs" aria-label="Pilih bidang">{"".join(links)}{pdf}</nav>'


def bullets_for(job, key):
    picked = [b for b in job["bullets"] if key in b["tags"]]
    general = [b for b in job["bullets"] if "all" in b["tags"]]
    return picked + general


def page(data, key):
    person, role = data["person"], data["roles"][key]
    jobs = []
    for job in data["experience"]:
        items = bullets_for(job, key)
        if not items:
            continue
        lis = "\n".join(f"        <li>{e(b['text'])}</li>" for b in items)
        jobs.append(f"""    <article class="job">
      <h3>{e(job['role'])}</h3>
      <p class="meta">{e(job['company'])} | {e(job['location'])} | {e(job['start'])} – {e(job['end'])}</p>
      <ul>
{lis}
      </ul>
    </article>""")
    edu = "\n".join(
        f"    <p><strong>{e(x['degree'])}</strong><br>{e(x['school'])} | {e(x['year'])}</p>"
        for x in data["education"])
    skills = ", ".join(e(s) for s in role["skills"])
    langs = ", ".join(e(s) for s in data["languages"])
    title = f"{person['name']} – CV {role['label']}"
    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(role['headline'])}. {e(person['location'])}.">
<link rel="stylesheet" href="style.css">
</head>
<body>
{nav(data, key)}
<main class="cv">
  <header>
    <h1>{e(person['name'])}</h1>
    <p class="headline">{e(role['headline'])}</p>
    <p class="contact">{contact_line(person)}</p>
  </header>
  <section>
    <h2>Ringkasan (Summary)</h2>
    <p>{e(role['summary'])}</p>
  </section>
  <section>
    <h2>Pengalaman Kerja (Experience)</h2>
{chr(10).join(jobs)}
  </section>
  <section>
    <h2>Keahlian (Skills)</h2>
    <p>{skills}</p>
  </section>
  <section>
    <h2>Pendidikan (Education)</h2>
{edu}
  </section>
  <section>
    <h2>Bahasa (Languages)</h2>
    <p>{langs}</p>
  </section>
</main>
</body>
</html>
"""


def index(data):
    person = data["person"]
    cards = []
    for key in ROLE_ORDER:
        role = data["roles"][key]
        cards.append(f"""    <a class="card" href="{role['file']}">
      <span class="card-label">{e(role['label'])}</span>
      <span class="card-head">{e(role['headline'])}</span>
    </a>""")
    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(person['name'])} – CV</title>
<meta name="description" content="CV {e(person['name'])}: Customer Support, SEO & Web, Data & E-commerce.">
<link rel="stylesheet" href="style.css">
</head>
<body>
<main class="cv">
  <header>
    <h1>{e(person['name'])}</h1>
    <p class="contact">{contact_line(person)}</p>
  </header>
  <p>Pilih bidang untuk melihat CV yang disesuaikan. Setiap halaman bisa diunduh sebagai PDF.</p>
  <div class="cards">
{chr(10).join(cards)}
  </div>
</main>
</body>
</html>
"""


def find_browser():
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    return shutil.which("msedge") or shutil.which("chrome") or shutil.which("chromium")


def make_pdfs(data):
    browser = find_browser()
    if not browser:
        sys.exit("No Edge/Chrome found for --pdf")
    (ROOT / "pdf").mkdir(exist_ok=True)
    for key in ROLE_ORDER:
        src = (ROOT / data["roles"][key]["file"]).as_uri()
        out = ROOT / pdf_name(key)
        subprocess.run([browser, "--headless=new", "--disable-gpu",
                        "--no-pdf-header-footer", f"--print-to-pdf={out}", src],
                       check=True, capture_output=True, timeout=120)
        print("pdf", out.relative_to(ROOT))


def main():
    data = load()
    (ROOT / "index.html").write_text(index(data), encoding="utf-8")
    for key in ROLE_ORDER:
        f = data["roles"][key]["file"]
        (ROOT / f).write_text(page(data, key), encoding="utf-8")
        print("html", f)
    if "--pdf" in sys.argv:
        make_pdfs(data)


if __name__ == "__main__":
    main()
