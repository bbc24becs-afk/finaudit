import pprint
import nbformat as nbf


def export_notebook(results, path):
    nb = nbf.v4.new_notebook()
    cells = [nbf.v4.new_markdown_cell(
        '# FinAudit replay\nEach cell re-runs one verdict from its stored inputs.')]
    for i, r in enumerate(results):
        lines = [
            f'# Claim {i + 1}: {r["claim"]}',
            'steps = ' + pprint.pformat(r['trace']),
            'for s in steps:',
            '    if s["op"] == "margin":',
            '        print("recomputed", s["num"]["value"] / s["den"]["value"], "stored", s["result"])',
            '    elif s["op"] == "lookup":',
            '        print("value", s["result"], "source", s["quantity"]["source"])',
            '    elif s["op"] == "compare":',
            '        print("compare", s["a"], s["a_value"], "vs", s["b"], s["b_value"], "->", s["result"], "| fairness:", s["fairness"])',
            f'print("label:", {r["label"]!r})',
        ]
        cells.append(nbf.v4.new_code_cell(chr(10).join(lines)))
    nb['cells'] = cells
    nbf.write(nb, path)
