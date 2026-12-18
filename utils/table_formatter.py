def print_table(headers, rows, right_align=()):
    """Print tabular records in an Excel-like ASCII grid."""
    if not rows:
        return

    str_rows = [[str(cell) for cell in row] for row in rows]
    widths = [
        max(len(headers[i]), max(len(row[i]) for row in str_rows))
        for i in range(len(headers))
    ]
    border = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def format_row(values, align_cols=()):
        cells = []
        for i, val in enumerate(values):
            aligned = val.rjust(widths[i]) if i in align_cols else val.ljust(widths[i])
            cells.append(f" {aligned} ")
        return "|" + "|".join(cells) + "|"

    print(border)
    print(format_row(headers))
    print(border)
    for row in str_rows:
        print(format_row(row, align_cols=right_align))
    print(border)
