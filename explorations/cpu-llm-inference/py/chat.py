"""Tokenizer + chat template shared by every script, so both engines receive identical token ids."""
import json, os, re
from jinja2 import Environment
from jinja2.ext import loopcontrols
from tokenizers import Tokenizer
from paths import LFM3

MODEL_DIR = os.environ.get("LFM3_DIR", LFM3)
EOS = 124900

def _raise(msg):
    raise ValueError(msg)

class Chat:
    def __init__(self, model_dir=MODEL_DIR):
        self.tok = Tokenizer.from_file(f"{model_dir}/tokenizer.json")
        env = Environment(trim_blocks=True, lstrip_blocks=True, extensions=[loopcontrols])
        env.globals["raise_exception"] = _raise
        env.filters["tojson"] = lambda x, **k: json.dumps(x, ensure_ascii=False)
        src = open(f"{model_dir}/chat_template.jinja").read()
        # {% generation %} only marks assistant spans for training; it emits no text
        src = re.sub(r"\{%-?\s*(end)?generation\s*-?%\}", lambda m: "{%- if true -%}" if not m.group(1) else "{%- endif -%}", src)
        self.template = env.from_string(src)

    def render(self, messages, thinking=True):
        return self.template.render(messages=messages, add_generation_prompt=True,
                                    enable_thinking=thinking, bos_token="<|startoftext|>")

    def encode(self, messages, thinking=True):
        return self.tok.encode(self.render(messages, thinking), add_special_tokens=False).ids

    def decode(self, ids, skip_special=True):
        return self.tok.decode(ids, skip_special_tokens=skip_special)
