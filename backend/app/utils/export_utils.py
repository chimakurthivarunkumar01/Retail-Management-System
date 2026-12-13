"""Pure-Python Excel (.xlsx) and PDF generators for SmartRetail invoices and reports."""
import io
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from html import escape
from typing import Dict, List, Sequence


def xlsx_bytes_to_rows(data: bytes) -> List[Dict[str, str]]:
    """Parse the first worksheet of an .xlsx file into a list of header-keyed dicts."""
    with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
        shared_strings: List[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sst_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sst_root.iter():
                if si.tag.endswith("}si") or si.tag == "si":
                    texts = [t.text or "" for t in si.iter() if (t.tag.endswith("}t") or t.tag == "t")]
                    shared_strings.append("".join(texts))

        sheet_name = next(
            (n for n in sorted(zf.namelist()) if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")),
            None,
        )
        if not sheet_name:
            return []
        sheet_root = ET.fromstring(zf.read(sheet_name))

        raw_rows: List[List[str]] = []
        for row_el in sheet_root.iter():
            if not (row_el.tag.endswith("}row") or row_el.tag == "row"):
                continue
            row_vals: Dict[int, str] = {}
            max_col = -1
            for cell in row_el:
                if not (cell.tag.endswith("}c") or cell.tag == "c"):
                    continue
                ref = cell.attrib.get("r", "")
                col_letters = "".join(ch for ch in ref if ch.isalpha()).upper()
                col_idx = 0
                for ch in col_letters:
                    col_idx = col_idx * 26 + (ord(ch) - 64)
                col_idx = max(0, col_idx - 1) if col_letters else (max_col + 1)
                max_col = max(max_col, col_idx)

                ctype = cell.attrib.get("t", "")
                val = ""
                if ctype == "inlineStr":
                    val = "".join(t.text or "" for t in cell.iter() if (t.tag.endswith("}t") or t.tag == "t"))
                else:
                    v_el = next((ch for ch in cell if (ch.tag.endswith("}v") or ch.tag == "v")), None)
                    if v_el is not None and v_el.text is not None:
                        if ctype == "s":
                            idx = int(v_el.text)
                            val = shared_strings[idx] if 0 <= idx < len(shared_strings) else ""
                        else:
                            val = v_el.text
                row_vals[col_idx] = val
            if max_col >= 0:
                raw_rows.append([row_vals.get(i, "") for i in range(max_col + 1)])

    if len(raw_rows) < 2:
        return []
    headers = [h.strip() for h in raw_rows[0]]
    out: List[Dict[str, str]] = []
    for r in raw_rows[1:]:
        if not any(cell.strip() for cell in r):
            continue
        out.append({headers[i]: (r[i] if i < len(r) else "") for i in range(len(headers)) if headers[i]})
    return out


def _col_letter(idx: int) -> str:
    """Convert 1-based column index to Excel column letters (A, B, ..., AA)."""
    out = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        out = chr(65 + rem) + out
    return out


def rows_to_xlsx_bytes(rows: List[Dict[str, str]], sheet_name: str = "Report") -> bytes:
    """Generate a valid Office Open XML (.xlsx) file without external dependencies."""
    safe_sheet = "".join(c for c in sheet_name if c not in '[]:*?/\\')[:31] or "Report"
    headers: List[str] = list(rows[0].keys()) if rows else ["message"]
    table_rows: List[List[str]] = [headers]
    if rows:
        for r in rows:
            table_rows.append([str(r.get(h, "")) for h in headers])
    else:
        table_rows.append(["No records matched the selected filters."])

    xml_rows = []
    for r_idx, row in enumerate(table_rows, start=1):
        cells = []
        for c_idx, val in enumerate(row, start=1):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(val)}</t></is></c>')
        xml_rows.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(xml_rows)}</sheetData>'
        "</worksheet>"
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{escape(safe_sheet)}" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


def _pdf_escape(text: str) -> str:
    ascii_safe = text.replace("₹", "INR ").encode("latin-1", errors="replace").decode("latin-1")
    return ascii_safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def lines_to_pdf_bytes(title: str, lines: Sequence[str]) -> bytes:
    """Build a valid multi-page PDF 1.4 document with Helvetica monospace-friendly layout."""
    lines_per_page = 46
    pages_content: List[List[str]] = []
    all_lines = [title, f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", "-" * 84, *lines]
    for i in range(0, len(all_lines), lines_per_page):
        pages_content.append(all_lines[i : i + lines_per_page])
    if not pages_content:
        pages_content = [[title, "No data."]]

    objects: List[bytes] = []
    # 1: Catalog, 2: Pages, 3: Font
    font_obj_id = 3
    page_ids: List[int] = []
    next_id = 4
    page_entries: List[tuple[int, int, str]] = []

    for page_lines in pages_content:
        page_id = next_id
        content_id = next_id + 1
        next_id += 2
        page_ids.append(page_id)

        stream_cmds = ["BT", "/F1 10 Tf", "40 760 Td", "14 TL"]
        for idx, line in enumerate(page_lines):
            escaped = _pdf_escape(line[:96])
            if idx == 0:
                stream_cmds.append(f"({escaped}) Tj")
            else:
                stream_cmds.append(f"T* ({escaped}) Tj")
        stream_cmds.append("ET")
        stream_data = "\n".join(stream_cmds)
        page_entries.append((page_id, content_id, stream_data))

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objects.append(f"2 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>\nendobj\n".encode("ascii"))
    objects.append(b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n")

    for page_id, content_id, stream_data in page_entries:
        objects.append(
            f"{page_id} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_obj_id} 0 R >> >> /Contents {content_id} 0 R >>\nendobj\n".encode("ascii")
        )
        raw_stream = stream_data.encode("latin-1", errors="replace")
        objects.append(
            f"{content_id} 0 obj\n<< /Length {len(raw_stream)} >>\nstream\n".encode("ascii")
            + raw_stream
            + b"\nendstream\nendobj\n"
        )

    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets: List[int] = [0]
    for obj in objects:
        offsets.append(out.tell())
        out.write(obj)

    xref_pos = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.write(f"{off:010d} 00000 n \n".encode("ascii"))
    out.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return out.getvalue()


def rows_to_pdf_bytes(title: str, rows: List[Dict[str, str]]) -> bytes:
    if not rows:
        return lines_to_pdf_bytes(title, ["No records matched the selected filters."])
    headers = list(rows[0].keys())
    lines = [" | ".join(headers)]
    lines.append("-" * 84)
    for row in rows:
        lines.append(" | ".join(str(row.get(h, "")) for h in headers))
    return lines_to_pdf_bytes(title, lines)
