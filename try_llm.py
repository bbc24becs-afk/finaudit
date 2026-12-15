import torch
from transformers import pipeline

pipe = pipeline('text-generation', model='Qwen/Qwen2.5-1.5B-Instruct',
                dtype=torch.bfloat16)
msgs = [{'role': 'user',
         'content': 'In one sentence, what is a 10-K filing?'}]
out = pipe(msgs, max_new_tokens=60)
print(out[0]['generated_text'][-1]['content'])
