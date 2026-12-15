from src.config import COMPANIES
from src.facts import build_db
from src.auditor import audit
from src.trace import export_notebook

con = build_db(COMPANIES)
text = ('Apple gross margin improved in fiscal 2023. '
        'Microsoft revenue increased in fiscal 2023.')
results = audit(text, con)
export_notebook(results, 'notebooks/replay.ipynb')
print('Saved notebooks/replay.ipynb')