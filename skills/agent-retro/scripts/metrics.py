#!/usr/bin/env python3
"""Compare repeated-input metrics across all retro runs and list skill usage for the latest run.

usage: metrics.py [ROOT]
Every metric in ROOT/config.json is recomputed on every run's corpus (prompts only, minus the
run's meta.json exclude_ids), so changing a definition never breaks comparability.
Writes the report to the latest run's metrics.md and prints it.
"""
import collections
import json
import os
import re
import sys

HOME = os.path.expanduser('~')
ROOT = os.path.abspath(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HOME, '.agents', 'retro')))
config = json.load(open(os.path.join(ROOT, 'config.json')))
LINES = [(name, [re.compile(p) for p in pats]) for name, pats in config.get('lines', {}).items()]
DEFAULT_LINE = config.get('default_line', '其他')
METRICS = [(m['name'], re.compile(m['pattern'], re.I)) for m in config.get('metrics', [])]


def line_of(cwd):
    for name, pats in LINES:
        if any(p.search(cwd) for p in pats):
            return name
    return DEFAULT_LINE


runs = []
for d in sorted(os.listdir(ROOT)):
    mp = os.path.join(ROOT, d, 'meta.json')
    if not os.path.isfile(mp):
        continue
    meta = json.load(open(mp))
    skip = set(meta.get('exclude_ids', []))
    rows = [json.loads(l) for l in open(os.path.join(ROOT, d, meta.get('corpus', 'corpus.jsonl')))]
    runs.append((d, meta, [r for r in rows if r['kind'] == 'prompt' and r['id'] not in skip]))
if not runs:
    sys.exit(f'no runs under {ROOT}')
latest, meta, P = runs[-1]
per_tool = collections.Counter(r['tool'] for r in P)


def rate(n, total):
    return f'{n / total * 100:.1f}' if total else '-'


out = ['# 指标（每百条用户输入）', '',
       '| 轮次 | 窗口 | 用户输入（不含斜杠命令、选项回复和粘贴） |', '|---|---|---:|']
out += [f"| {d} | {m['since']} → {m['until']} | {len(p)} |" for d, m, p in runs]
out += ['', '| 指标 | ' + ' | '.join(d for d, _, _ in runs) + ' | 本轮条数 | 本轮会话 | 本轮按线 | 本轮按工具（每百条） |',
        '|---|' + '---:|' * len(runs) + '---:|---:|---|---|']
for name, rx in METRICS:
    hits = [r for r in P if rx.search(r['text'].strip())]
    trend = [rate(sum(1 for r in p if rx.search(r['text'].strip())), len(p)) for _, _, p in runs]
    lines = collections.Counter(line_of(r['cwd']) for r in hits)
    tools = collections.Counter(r['tool'] for r in hits)
    out.append(f"| {name} | " + ' | '.join(trend) + f" | {len(hits)} | {len({(r['tool'], r['session']) for r in hits})} | "
               + ' · '.join(f'{k} {v}' for k, v in lines.most_common()) + ' | '
               + ' · '.join(f'{t} {rate(tools[t], per_tool[t])}' for t in sorted(tools, key=lambda t: -tools[t] / per_tool[t])) + ' |')

skills_path = os.path.join(ROOT, latest, 'skills.json')
if os.path.isfile(skills_path):
    skills = json.load(open(skills_path))
    usage, installed = skills['usage'], skills['installed']
    out += ['', f'## 技能使用（{latest}，按会话计）', '', '| 技能 | 会话数 | 按工具 |', '|---|---:|---|']
    for name, by in sorted(usage.items(), key=lambda kv: -sum(kv[1].values())):
        out.append(f"| {name} | {sum(by.values())} | " + ' · '.join(f'{t} {n}' for t, n in sorted(by.items(), key=lambda kv: -kv[1])) + ' |')
    unused = [s for s in installed if s not in usage]
    out += ['', '已安装、本轮 0 次：' + ('、'.join(unused) if unused else '无'), '',
            '口径：会话里读过该技能安装目录下的 SKILL.md、显式调用过它，或在别的项目里按路径读过它；'
            '在技能自己的仓库里读源码不算。只统计进了本轮语料的会话。']

text = '\n'.join(out) + '\n'
path = os.path.join(ROOT, latest, 'metrics.md')
with open(path, 'w') as fh:
    fh.write(text)
os.chmod(path, 0o600)
print(text)
