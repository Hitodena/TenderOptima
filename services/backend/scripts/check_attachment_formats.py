"""Which attachment formats the letter analysis really reads, on this server.

Two parts, both through ``read_attachments`` — the code the letter analysis
uses:

1. Samples: one small file per format with a known price («15042»),
   made here (LibreOffice for .doc / .rtf / .odt / .pdf). A row is «да»
   when the text came back and the price is in it.
2. Real supplier files in the uploads folder: per format, how many were
   read and why the rest were not (up to ``--per-format`` newest files).

Run in the worker container:
    docker compose exec worker python -m backend.scripts.check_attachment_formats
Reads files only; writes nothing outside a temporary folder.
"""

from __future__ import annotations

import argparse
import csv
import io
import shutil
import subprocess
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from backend.services.analysis.email_attachments import read_attachments
from backend.services.extraction.docx_to_pdf import find_soffice_executable

MARK = "15042"
LINES = [
    "Коммерческое предложение",
    "Установка обратного осмоса RO 40-0,25",
    f"Итого с НДС: {MARK},00 руб",
    "Срок поставки 30-40 рабочих дней",
]
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _docx(path: Path) -> None:
    import docx

    d = docx.Document()
    for line in LINES:
        d.add_paragraph(line)
    table = d.add_table(rows=2, cols=2)
    table.cell(0, 0).text, table.cell(0, 1).text = "Позиция", "Сумма"
    table.cell(1, 0).text, table.cell(1, 1).text = "RO 40", MARK
    d.save(str(path))


def _soffice(src: Path, fmt: str, out_dir: Path) -> Path | None:
    soffice = find_soffice_executable()
    if not soffice:
        return None
    profile = out_dir / "lo_profile"
    profile.mkdir(exist_ok=True)
    subprocess.run(
        [
            soffice,
            f"-env:UserInstallation={profile.as_uri()}",
            "--headless",
            "--convert-to",
            fmt,
            "--outdir",
            str(out_dir),
            str(src),
        ],
        capture_output=True,
        timeout=180,
        check=False,
        env={"HOME": str(out_dir), "PATH": "/usr/bin:/bin"},
    )
    ext = fmt.split(":")[0]
    out = out_dir / f"{src.stem}.{ext}"
    return out if out.is_file() else None


def _xlsx(path: Path) -> None:
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Позиция", "Кол-во", "Цена", "Сумма"])
    ws.append(["RO 40-0,25", 1, 8520, "=B2*C2"])
    ws.append(["Итого", None, None, int(MARK)])
    wb.save(str(path))


def _ods(path: Path) -> None:
    content = f"""<?xml version="1.0" encoding="UTF-8"?>
<office:document-content
 xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 office:version="1.2"><office:body><office:spreadsheet>
<table:table table:name="КП">
<table:table-row><table:table-cell><text:p>Позиция</text:p></table:table-cell>
<table:table-cell><text:p>Сумма</text:p></table:table-cell></table:table-row>
<table:table-row><table:table-cell><text:p>RO 40</text:p></table:table-cell>
<table:table-cell><text:p>{MARK}</text:p></table:table-cell></table:table-row>
</table:table></office:spreadsheet></office:body></office:document-content>"""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(
            "mimetype", "application/vnd.oasis.opendocument.spreadsheet"
        )
        zf.writestr("content.xml", content)


def _image(path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    font = None
    for candidate in FONT_CANDIDATES:
        if Path(candidate).is_file():
            font = ImageFont.truetype(candidate, 36)
            break
    image = Image.new("RGB", (1400, 360), "white")
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(LINES):
        draw.text((40, 30 + i * 75), line, fill="black", font=font)
    if path.suffix.lower() == ".gif":
        image = image.convert("P")
    image.save(path)


def make_samples(work: Path) -> dict[str, Path | str]:
    """Format → sample file, or why there is none."""
    out: dict[str, Path | str] = {}
    base = work / "kp.docx"
    _docx(base)
    out[".docx"] = base
    for ext, fmt in (
        (".doc", "doc:MS Word 97"),
        (".rtf", "rtf"),
        (".odt", "odt"),
        (".pdf", "pdf"),
    ):
        sub = work / ext.strip(".")
        sub.mkdir()
        made = _soffice(base, fmt, sub)
        out[ext] = made if made else "образец не создан (нет LibreOffice)"

    xlsx = work / "kp.xlsx"
    _xlsx(xlsx)
    out[".xlsx"] = xlsx
    out[".xls"] = "образец не создан: на сервере нет программы для записи .xls"
    ods = work / "kp.ods"
    _ods(ods)
    out[".ods"] = ods

    text = "\n".join(LINES)
    (work / "kp.txt").write_text(text, encoding="cp1251")
    out[".txt"] = work / "kp.txt"
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(["Позиция", "Сумма"])
    writer.writerow(["RO 40", MARK])
    (work / "kp.csv").write_text(buf.getvalue(), encoding="cp1251")
    out[".csv"] = work / "kp.csv"
    html = "<html><body>" + "".join(f"<p>{x}</p>" for x in LINES)
    (work / "kp.html").write_text(html + "</body></html>", encoding="utf-8")
    out[".html"] = work / "kp.html"

    for ext in (".png", ".jpg", ".webp", ".bmp", ".gif", ".tif"):
        path = work / f"scan{ext}"
        _image(path)
        out[ext] = path
    scan_pdf = work / "scan_pdf"
    scan_pdf.mkdir()
    from PIL import Image

    with Image.open(work / "scan.png") as img:
        img.convert("RGB").save(scan_pdf / "scan.pdf")
    out[".pdf (скан)"] = scan_pdf / "scan.pdf"

    zpath = work / "kp.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.write(base, "КП.docx")
        zf.write(xlsx, "Смета.xlsx")
    out[".zip (docx+xlsx)"] = zpath

    for ext in (".rar", ".7z", ".eml", ".msg", ".pptx"):
        path = work / f"kp{ext}"
        path.write_bytes(b"sample")
        out[ext] = path
    return out


def check_samples(work: Path) -> list[tuple[str, str, str]]:
    rows = []
    for fmt, sample in make_samples(work).items():
        if isinstance(sample, str):
            rows.append((fmt, "—", sample))
            continue
        items = read_attachments([sample])
        texts = [i.text or "" for i in items]
        reasons = [i.reason for i in items if i.reason]
        joined = " ".join(texts).replace(" ", "").replace(" ", "")
        if any(texts) and MARK in joined:
            rows.append((fmt, "да", "цена прочитана"))
        elif any(texts):
            rows.append((fmt, "частично", "текст есть, цены нет"))
        else:
            rows.append((fmt, "нет", "; ".join(r for r in reasons if r)))
    return rows


def check_uploads(root: Path, per_format: int) -> None:
    files = [
        p
        for p in root.rglob("*")
        if p.is_file() and "supplier_" in str(p.parent)
    ]
    by_ext: dict[str, list[Path]] = defaultdict(list)
    for p in files:
        by_ext[p.suffix.lower() or "(без расширения)"].append(p)
    print(f"\nНастоящие вложения поставщиков в {root}: {len(files)} файлов")
    print(
        f"{'формат':<18}{'всего':>6}{'проверено':>11}{'прочитано':>11}  причины"
    )
    for ext, paths in sorted(by_ext.items(), key=lambda kv: -len(kv[1])):
        paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        sample = paths[:per_format]
        ok = 0
        reasons: Counter[str] = Counter()
        for p in sample:
            items = read_attachments([p])
            if items and all(i.text for i in items):
                ok += 1
            else:
                for i in items:
                    if not i.text:
                        reasons[i.reason or "?"] += 1
        why = "; ".join(f"{r} ×{n}" for r, n in reasons.most_common(3))
        print(f"{ext:<18}{len(paths):>6}{len(sample):>11}{ok:>11}  {why}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--uploads", default="/app/uploads")
    parser.add_argument("--per-format", type=int, default=15)
    parser.add_argument("--skip-uploads", action="store_true")
    args = parser.parse_args()

    work = Path(tempfile.mkdtemp(prefix="fmtcheck_"))
    try:
        print("Образцы (текст с ценой 15042):")
        print(f"{'формат':<18}{'прочитан':<10}  комментарий")
        for fmt, ok, note in check_samples(work):
            print(f"{fmt:<18}{ok:<10}  {note}")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if not args.skip_uploads:
        root = Path(args.uploads)
        if root.is_dir():
            check_uploads(root, args.per_format)
        else:
            print(
                f"\nПапка {root} не найдена — настоящие вложения не проверены"
            )


if __name__ == "__main__":
    main()
