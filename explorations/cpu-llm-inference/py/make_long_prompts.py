"""Prompts of given lengths (text of WikiText-2, then a question), to see how speed depends on the context. usage: make_long_prompts.py NEW LEN LEN ... > requests"""
import sys
from chat import Chat
from paths import DATA
c = Chat(); text = open(DATA + "wikitext/test.txt").read(); t = c.tok.encode(text[:200000], add_special_tokens=False).ids
for n in map(int, sys.argv[2:]): print(sys.argv[1], *c.encode([{"role": "user", "content": c.decode(t[:n]) + "\n\nWhat is this text about? Discuss it in detail."}], thinking=False)[:])
