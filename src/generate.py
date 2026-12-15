import re
import time
import torch
from transformers import pipeline
from .text_index import search
from .explain import explain

MODEL = 'Qwen/Qwen2.5-1.5B-Instruct'
_pipe = None

SYSTEM = ('You explain WHY a financial result happened, using only the '
          'numbered passages you are given. Numbers in the passages are '
          'hidden as #. Rules: (1) Write NO digits, numbers, percentages '
          'or years. (2) Paraphrase the reasons in your own words, such '
          'as costs or product mix. (3) Cite passages like [1]. (4) If the '
          'passages give no reason, say exactly: Not enough evidence in '
          'the retrieved passages. (5) Write at most 2 short sentences.')


def get_pipe():
    global _pipe
    if _pipe is None:
        _pipe = pipeline('text-generation', model=MODEL,
                         dtype=torch.bfloat16)
    return _pipe


def mask(text):
    return re.sub(r'\d[\d,\.]*%?', '#', text)


def numbers_in(text):
    text = re.sub(r'\[\d+\]', ' ', text)
    return {n.replace(',', '').rstrip('.')
            for n in re.findall(r'\d[\d,]*\.?\d*', text)}


def get_passages(claim, result, as_of, k):
    """Best reason sentences if the claim is a direction claim,
    otherwise the top retrieved chunks."""
    if 'cur' in result and claim['ticker']:
        res = explain(claim['metric'], claim['ticker'], claim['fy'],
                      result['cur'] > result['prev'], as_of, n=k)
        return [(it['sentence'], dict(ticker=it['ticker'], form=it['form'],
                                      filed=it['filed']))
                for it in res['items']]
    if claim['ticker']:
        return [(d[:500], m) for d, m in
                search(claim['text'], ticker=claim['ticker'],
                       as_of=as_of, k=k)]
    return []


def generate_explanation(claim, result, as_of=None, k=3,
                         max_new_tokens=90):
    """Retrieve passages, then generate an explanation from them only.
    Numbers are hidden from the model; any digit it writes is flagged."""
    t0 = time.time()
    passages = get_passages(claim, result, as_of, k)
    if not passages:
        return dict(text='Not enough evidence in the retrieved passages.',
                    passages=[], seconds=time.time() - t0,
                    grounded=True, bad_numbers=[])
    ctx = '\n\n'.join(f'[{i}] {mask(doc)}'
                      for i, (doc, meta) in enumerate(passages, 1))
    user = (f"Claim: {mask(claim['text'])}\n"
            f"Verified result: {result['label']}.\n\n"
            f"Passages:\n{ctx}\n\n"
            'Task: in at most 2 short sentences, paraphrase the reasons '
            'the passages give. No digits. Cite as [1], [2].')
    msgs = [{'role': 'system', 'content': SYSTEM},
            {'role': 'user', 'content': user}]
    out = get_pipe()(msgs, max_new_tokens=max_new_tokens, do_sample=False)
    text = out[0]['generated_text'][-1]['content'].strip()
    bad = sorted(numbers_in(text))
    return dict(text=text, passages=passages, seconds=time.time() - t0,
                grounded=not bad, bad_numbers=bad)
