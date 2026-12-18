from pathlib import Path
import re
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment

    HAS_OPENPYXL = True
except ModuleNotFoundError:
    HAS_OPENPYXL = False

_NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _col_letter(index):
    """Convert 1-based column index to Excel column letters (1 -> A)."""
    letters = []
    while index > 0:
        index, rem = divmod(index - 1, 26)
        letters.append(chr(65 + rem))
    return "".join(reversed(letters))


def _col_index(cell_ref):
    """Convert Excel cell reference like 'C12' to 0-based column index (2)."""
    match = re.match(r"([A-Za-z]+)", cell_ref or "")
    if not match:
        return 0
    idx = 0
    for ch in match.group(1).upper():
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1


def _read_shared_strings(zf):
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    strings = []
    for si in root.findall(f"{{{_NS_MAIN}}}si"):
        parts = [t.text or "" for t in si.iter(f"{{{_NS_MAIN}}}t")]
        strings.append("".join(parts))
    return strings


def _resolve_sheet_path(zf, sheet_name):
    default_path = "xl/worksheets/sheet1.xml"
    if "xl/workbook.xml" not in zf.namelist() or "xl/_rels/workbook.xml.rels" not in zf.namelist():
        return default_path

    wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
    rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    rel_map = {
        rel.attrib.get("Id"): rel.attrib.get("Target", "")
        for rel in rels_root
    }

    target_rid = None
    first_rid = None
    for sheet in wb_root.iter(f"{{{_NS_MAIN}}}sheet"):
        rid = sheet.attrib.get(f"{{{_NS_REL}}}id")
        if first_rid is None:
            first_rid = rid
        if sheet.attrib.get("name") == sheet_name:
            target_rid = rid
            break

    rid = target_rid or first_rid
    target = rel_map.get(rid, "")
    if not target:
        return default_path
    target = target.lstrip("/")
    return target if target.startswith("xl/") else f"xl/{target}"


def _read_rows_stdlib(file_path, sheet_name):
    with zipfile.ZipFile(file_path, "r") as zf:
        shared_strings = _read_shared_strings(zf)
        sheet_path = _resolve_sheet_path(zf, sheet_name)
        if sheet_path not in zf.namelist():
            return []
        root = ET.fromstring(zf.read(sheet_path))

    raw_rows = []
    for row_el in root.iter(f"{{{_NS_MAIN}}}row"):
        row_values = {}
        max_col = -1
        for cell in row_el.findall(f"{{{_NS_MAIN}}}c"):
            col_idx = _col_index(cell.attrib.get("r", "A1"))
            max_col = max(max_col, col_idx)
            cell_type = cell.attrib.get("t", "")

            if cell_type == "inlineStr":
                is_el = cell.find(f"{{{_NS_MAIN}}}is")
                val = "".join(t.text or "" for t in is_el.iter(f"{{{_NS_MAIN}}}t")) if is_el is not None else ""
            else:
                v_el = cell.find(f"{{{_NS_MAIN}}}v")
                raw = v_el.text if v_el is not None else None
                if raw is None:
                    val = None
                elif cell_type == "s":
                    idx = int(raw)
                    val = shared_strings[idx] if 0 <= idx < len(shared_strings) else ""
                elif cell_type == "str":
                    val = raw
                elif cell_type == "b":
                    val = raw == "1"
                else:
                    val = float(raw) if "." in raw or "e" in raw.lower() else int(raw)

            row_values[col_idx] = val

        if max_col >= 0:
            raw_rows.append([row_values.get(i) for i in range(max_col + 1)])

    if not raw_rows:
        return []

    file_headers = [str(h).strip() if h is not None else "" for h in raw_rows[0]]
    records = []
    for raw_row in raw_rows[1:]:
        if all(cell is None or str(cell).strip() == "" for cell in raw_row):
            continue
        record = {}
        for idx, col_name in enumerate(file_headers):
            if not col_name:
                continue
            record[col_name] = raw_row[idx] if idx < len(raw_row) else None
        records.append(record)
    return records


def _write_rows_stdlib(file_path, headers, records, sheet_name):
    rows = [headers]
    for record in records:
        rows.append([record.get(h, "") for h in headers])

    row_xml_parts = []
    for r_idx, row in enumerate(rows, start=1):
        cells_xml = []
        for c_idx, val in enumerate(row, start=1):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            if val is None:
                val = ""
            if isinstance(val, bool):
                cells_xml.append(f'<c r="{ref}" t="b"><v>{1 if val else 0}</v></c>')
            elif isinstance(val, (int, float)):
                cells_xml.append(f'<c r="{ref}"><v>{val}</v></c>')
            else:
                text = escape(str(val))
                cells_xml.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>')
        row_xml_parts.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(row_xml_parts)}</sheetData>'
        '</worksheet>'
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '</Types>'
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    safe_sheet = escape(sheet_name)
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{safe_sheet}" sheetId="1" r:id="rId1"/></sheets>'
        '</workbook>'
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>'
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>'
        '</styleSheet>'
    )

    with zipfile.ZipFile(file_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)


class ExcelHandler:
    """Utility class for reading and writing tabular records to .xlsx files."""

    if HAS_OPENPYXL:
        HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        HEADER_FONT = Font(bold=True, color="FFFFFF")

    def __init__(self, file_path, headers, sheet_name="Sheet1"):
        """Initialize handler with target Excel path, ordered column headers, and sheet name."""
        self.file_path = Path(file_path)
        self.headers = list(headers)
        self.sheet_name = sheet_name
        self.ensure_file_exists()

    def ensure_file_exists(self):
        """Create the Excel file with headers if it does not already exist."""
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            self.write_rows([])

    def read_rows(self):
        """Read all data rows from the Excel file as a list of dictionaries."""
        self.ensure_file_exists()
        if not HAS_OPENPYXL:
            return _read_rows_stdlib(self.file_path, self.sheet_name)

        wb = load_workbook(self.file_path, data_only=True)
        ws = wb[self.sheet_name] if self.sheet_name in wb.sheetnames else wb.active

        rows_iter = ws.iter_rows(values_only=True)
        header_row = next(rows_iter, None)
        if not header_row:
            wb.close()
            return []

        file_headers = [str(h).strip() if h is not None else "" for h in header_row]
        records = []
        for raw_row in rows_iter:
            if raw_row is None or all(cell is None or str(cell).strip() == "" for cell in raw_row):
                continue
            record = {}
            for idx, col_name in enumerate(file_headers):
                if not col_name:
                    continue
                val = raw_row[idx] if idx < len(raw_row) else None
                record[col_name] = val
            records.append(record)

        wb.close()
        return records

    def write_rows(self, records):
        """Overwrite the worksheet with headers followed by all given dictionary records."""
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not HAS_OPENPYXL:
            _write_rows_stdlib(self.file_path, self.headers, records, self.sheet_name)
            return

        wb = Workbook()
        ws = wb.active
        ws.title = self.sheet_name

        # Write styled header row
        ws.append(self.headers)
        for col_idx in range(1, len(self.headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = self.HEADER_FONT
            cell.fill = self.HEADER_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center")

        # Write data rows preserving text format for string fields (e.g., phone/ID leading zeros)
        for row_idx, record in enumerate(records, start=2):
            for col_idx, header in enumerate(self.headers, start=1):
                value = record.get(header, "")
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                if isinstance(value, str):
                    cell.number_format = "@"

        # Auto-fit column widths for readability
        for col_idx, header in enumerate(self.headers, start=1):
            max_len = len(str(header))
            for record in records:
                val_str = str(record.get(header, ""))
                if len(val_str) > max_len:
                    max_len = len(val_str)
            col_letter = ws.cell(row=1, column=col_idx).column_letter
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

        wb.save(self.file_path)
        wb.close()
