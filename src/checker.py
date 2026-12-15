from pydantic import BaseModel
from .models import Quantity, Trace

ORDER = {'COMPARABLE': 0, 'ADJUSTED': 1, 'WARNING': 2, 'BLOCKED': 3}


class Verdict(BaseModel):
    level: str = 'COMPARABLE'
    reasons: list[str] = []
    fixes: list[str] = []

    def add(self, level, reason, fix=''):
        if ORDER[level] > ORDER[self.level]:
            self.level = level
        self.reasons.append(reason)
        if fix:
            self.fixes.append(fix)


def check_pair(a: Quantity, b: Quantity, can_normalize_basis=False, calendarized=False):
    v = Verdict()
    if a.unit != b.unit:
        v.add('BLOCKED', f'Different units: {a.unit} vs {b.unit}',
              'Convert currency with a logged exchange rate')
    if a.scale != b.scale:
        v.add('BLOCKED', f'Different scale: 10^{a.scale} vs 10^{b.scale}',
              'Convert both to base units')
    if a.basis != b.basis:
        if can_normalize_basis:
            v.add('ADJUSTED', 'Different basis (GAAP vs adjusted)',
                  'Add back or remove the listed items')
        else:
            v.add('BLOCKED', 'Different basis and no reconciliation found')
    if a.standard != b.standard:
        v.add('WARNING', f'Different accounting standards: {a.standard} vs {b.standard}')
    if a.period_end.month != b.period_end.month and not calendarized:
        v.add('WARNING', f'Fiscal years end in different months ({a.period_end} vs {b.period_end})',
              'Calendarize with quarterly data, or state the mismatch clearly')
    la = (a.period_end - a.period_start).days
    lb = (b.period_end - b.period_start).days
    if abs(la - lb) > 20:
        v.add('BLOCKED', f'Periods have different lengths ({la} vs {lb} days)')
    if a.status != b.status:
        v.add('WARNING', f'One value is {a.status}, the other is {b.status}',
              'Use the same restatement status for both')
    return v


def margin(num: Quantity, den: Quantity, trace: Trace | None = None):
    v = check_pair(num, den)  # numerator and denominator must match each other
    if v.level == 'BLOCKED':
        return None, v
    value = num.value / den.value
    if trace is not None:
        trace.steps.append({'op': 'margin', 'num': num.model_dump(mode='json'),
                            'den': den.model_dump(mode='json'), 'result': value})
    return value, v