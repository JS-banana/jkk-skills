#!/usr/bin/env python3
"""Render a run's corpus into session-grouped Markdown: corpus.md plus shards/shard-N.md.

usage: render.py RUN_DIR [--shard-chars 60000]
Sessions are grouped by line, then project, so one shard rarely mixes lines.
"""
import argparse
import collections
import json
import os
import re

ap = argparse.ArgumentParser()
ap.add_argument('run_dir')
ap.add_argument('--shard-chars', type=int, default=60000)
args = ap.parse_args()
RUN = os.path.abspath(os.path.expanduser(args.run_dir))
meta = json.load(open(os.path.join(RUN, 'meta.json')))
config = json.load(open(os.path.join(RUN, '..', 'config.json')))
LINES = [(name, [re.compile(p) for p in pats]) for name, pats in config.get('lines', {}).items()]
DEFAULT_LINE = config.get('default_line', '其他')
ORDER = [name for name, _ in LINES] + [DEFAULT_LINE]
R = [json.loads(l) for l in open(os.path.join(RUN, meta.get('corpus', 'corpus.jsonl')))]


def line_of(cwd):
    for name, pats in LINES:
        if any(p.search(cwd) for p in pats):
            return name
    return DEFAULT_LINE


def clip(r):
    t = r['text']
    lim = 600 if r['kind'] == 'paste' else 2500
    if len(t) > lim:
        head, tail = (450, 120) if r['kind'] == 'paste' else (1700, 600)
        t = f"{t[:head]}\n…[省略 {len(t) - head - tail} 字]…\n{t[-tail:]}"
    return t.replace('\n', '\n    ')


sessions = collections.defaultdict(list)
for r in R:
    sessions[(line_of(r['cwd']), r['project'], r['tool'], r['session'])].append(r)


def render(key, rows):
    line, project, tool, sid = key
    rows.sort(key=lambda r: r['ts'])
    out = [f"\n### [{line}][{tool}] {project} · {rows[0]['ts'][:10]} · s:{sid} · {len(rows)} 条"]
    for r in rows:
        tag = '' if r['kind'] == 'prompt' else f"[{r['kind']}] "
        out.append(f"- {r['id']} {r['ts'][5:]} › {tag}{clip(r)}")
    return '\n'.join(out) + '\n'


order = sorted(sessions, key=lambda k: (ORDER.index(k[0]) if k[0] in ORDER else len(ORDER), k[1], sessions[k][0]['ts']))
blocks = [(k, render(k, sessions[k])) for k in order]
HEADER = ("# 用户输入语料（{scope}）\n\n"
          "说明：每个 ### 是一个会话，标题里依次是线、工具、项目、日期、会话号和条数；`U####` 是条目编号，引用证据时用它。"
          "`[reply]` 是用户在 agent 给出的选项里做的选择，`[slash]` 是斜杠命令，`[paste]` 是用户粘贴的大段材料（已截断）。"
          "超长输入已截断并标注省略字数；账号、密码、手机号与密钥已替换为 <CRED>/<PHONE>/<SECRET>。\n")

with open(os.path.join(RUN, 'corpus.md'), 'w') as fh:
    fh.write(HEADER.format(scope=f"{meta['since']} → {meta['until']}，{len(R)} 条，{len(sessions)} 个会话"))
    for _, b in blocks:
        fh.write(b)
os.chmod(os.path.join(RUN, 'corpus.md'), 0o600)

shards, cur, size, cur_group = [], [], 0, None
for k, b in blocks:
    group = k[:2]
    if cur and (size + len(b) > args.shard_chars or (group[0] != cur_group[0] and size > args.shard_chars * 0.6)):
        shards.append(cur)
        cur, size = [], 0
    cur.append((k, b))
    size += len(b)
    cur_group = group
if cur:
    shards.append(cur)

os.makedirs(os.path.join(RUN, 'shards'), mode=0o700, exist_ok=True)
for i, sh in enumerate(shards, 1):
    n = sum(len(sessions[k]) for k, _ in sh)
    path = os.path.join(RUN, 'shards', f'shard-{i}.md')
    with open(path, 'w') as fh:
        fh.write(HEADER.format(scope=f"分片 {i}/{len(shards)}：{n} 条，{len(sh)} 个会话"))
        for _, b in sh:
            fh.write(b)
    os.chmod(path, 0o600)
    lines = collections.Counter(k[0] for k, _ in sh)
    projects = collections.Counter(k[1] for k, _ in sh)
    print(f"shard-{i}: {sum(len(b) for _, b in sh)} chars, {n} records, {len(sh)} sessions, "
          f"lines={dict(lines)}, projects={dict(projects.most_common(5))}")
print(f"corpus.md: {os.path.getsize(os.path.join(RUN, 'corpus.md'))} bytes, {len(shards)} shard(s)")
