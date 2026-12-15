#!/usr/bin/env python3
"""Start a retro run: extract what the user typed into Claude Code, Codex, Antigravity CLI (agy)
and pi since the last run, plus which skills each session loaded.

usage: extract.py [ROOT] [--since 'YYYY-MM-DD[ HH:MM]']
  ROOT     retro workspace, default ~/.agents/retro (needs config.json)
  --since  window start, local time; default: `until` of the latest run, or 60 days ago
writes ROOT/<run>/meta.json, corpus.jsonl, skills.json and prints per-tool coverage.
"""
import argparse
import collections
import datetime as dt
import glob
import hashlib
import html
import json
import os
import re
import subprocess
import sys

HOME = os.path.expanduser('~')
SELF = 'agent-retro'

ap = argparse.ArgumentParser()
ap.add_argument('root', nargs='?', default=os.path.join(HOME, '.agents', 'retro'))
ap.add_argument('--since')
args = ap.parse_args()
ROOT = os.path.abspath(os.path.expanduser(args.root))
config = json.load(open(os.path.join(ROOT, 'config.json')))
LINES = [(name, [re.compile(p) for p in pats]) for name, pats in config.get('lines', {}).items()]
DEFAULT_LINE = config.get('default_line', '其他')

runs = sorted(d for d in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, d, 'meta.json')))
if args.since:
    SINCE = args.since if ' ' in args.since else args.since + ' 00:00'
elif runs:
    SINCE = json.load(open(os.path.join(ROOT, runs[-1], 'meta.json')))['until']
else:
    SINCE = (dt.datetime.now() - dt.timedelta(days=60)).strftime('%Y-%m-%d 00:00')
    print(f'first run: window starts {SINCE} (pass --since to change)')
UNTIL = dt.datetime.now().strftime('%Y-%m-%d %H:%M')  # exclusive; the next run starts here
SINCE_EPOCH = dt.datetime.strptime(SINCE, '%Y-%m-%d %H:%M').timestamp()
if SINCE >= UNTIL:
    sys.exit(f'nothing to extract: window {SINCE} -> {UNTIL}')

SECRETS = [
    (re.compile(r'sk-[A-Za-z0-9_\-]{16,}'), '<SECRET:sk>'),
    (re.compile(r'gh[pousr]_[A-Za-z0-9]{20,}'), '<SECRET:gh>'),
    (re.compile(r'github_pat_[A-Za-z0-9_]{20,}'), '<SECRET:gh>'),
    (re.compile(r'xox[abprs]-[A-Za-z0-9\-]{10,}'), '<SECRET:slack>'),
    (re.compile(r'AKIA[0-9A-Z]{16}'), '<SECRET:aws>'),
    (re.compile(r'AIza[0-9A-Za-z_\-]{30,}'), '<SECRET:google>'),
    (re.compile(r'eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}'), '<SECRET:jwt>'),
    (re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----'), '<SECRET:pem>'),
    (re.compile(r'(?i)(bearer\s+)[A-Za-z0-9_\-\.=]{16,}'), r'\1<SECRET:bearer>'),
    (re.compile(r'(?i)((?:api[_-]?key|secret|token|password|passwd|pwd|access[_-]?key)["\']?\s*[:=]\s*["\']?)[^\s"\',;]{8,}'), r'\1<SECRET>'),
    (re.compile(r'((?:账号|帐号|用户名|密码|口令)(?:都)?(?:是|为)?\s*[:：]?\s*)([A-Za-z0-9@._\-#!$%^&*]{3,})(\s*[/／,，]\s*[A-Za-z0-9@._\-#!$%^&*]{3,})?'), r'\1<CRED>'),
    (re.compile(r'(?<!\d)1[3-9]\d{9}(?!\d)'), '<PHONE>'),
    # 「账号密码可以使用 user/pass」「账密是 user/pass」：凭据词附近的成对值
    (re.compile(r'((?:账号|帐号|账密|密码|登录|用户名)[^\n]{0,14}?)([A-Za-z0-9@._\-]{3,}\s*[/／]\s*[A-Za-z0-9@._\-#!$%]{3,})'), r'\1<CRED>'),
    # 「test3 是 someone，密码是 …」
    (re.compile(r'(\S+ 是 )([A-Za-z][A-Za-z0-9_]{2,})(，密码)'), r'\1<CRED>\3'),
    # 手机号被替换后紧跟的纯数字口令
    (re.compile(r'(<PHONE>[\s\\]+)\d{4,8}(?!\d)'), r'\1<CRED>'),
    # 代理认证串 host:port:user:pass 与 URL 内嵌凭据 scheme://user:pass@host
    (re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}[:：]\d{2,5}[:：][^\s:：]{3,}[:：][^\s:：]{3,}'), '<CRED:proxy>'),
    (re.compile(r'([a-z][a-z0-9+.-]*://)[^\s/:@]+:[^\s/@]+@'), r'\1<CRED>@'),
]

EXCLUDE_CWD = re.compile(r'^(/tmp/|/private/|/var/folders/)|-wt/|/\.tmp/|/\.orca/bots|/\.worktrees/|/\.git/')
# 消息级：系统注入、派活单、编排器注入
SKIP_PREFIX = (
    '[派活说明]', '[Orca:', 'You are working inside Orca', 'Tidy-up:', 'Reply with exactly',
    '只回复 READY', '只回复：ok', '<task-notification>', '<local-command-', '<system-reminder>',
    'Base directory for this skill', 'This session is being continued', '[Request interrupted',
    '<environment_context>', '# AGENTS.md instructions', '<image', '</image>', '<external_',
    '<in-app-browser-context', '<skill>', '<skill name=', '## Referenced ChatGPT conversation',
    '<turn_aborted>', '<user_instructions>', '<user_shell_command>', 'Caveat: The messages below',
)
# pi 会话首条消息像 agent 写的派活或复核单时，整个会话排除
AGENT_WRITTEN = re.compile(
    r'^(你负责 |# WP\d|只读|独立只读|独立(评审|审计|为|处理)|对本轮|对 \S+ (本轮|做|作)|这是用户要求|任务：|请在 /|你在 /|在 /Users/\S+ (做|只读)|请完整阅读 \S+PLAN|仓库/Users/|请推进 .{0,40}项目|请针对 .{0,40}项目)'
    r'|用户已(明确|授权|同意|在)|用户在你|用户要求把|主 agent|不再委派|再委派|不改任何文件。先|先完整读 AGENTS|HANDOFF\.md|dispatched worker|父(当前|方|单|代理| checkout)'
)
# 调用过本技能的会话是复盘本身，整段排除
RETRO_CALL = re.compile(
    r'<command-name>/?' + SELF + r'</command-name>|Base directory for this skill: \S*/' + SELF + r'\b'
    r'|<name>' + SELF + r'</name>|(?:^|\s)(?:/skill:|/|\$)' + SELF + r'\b')
# 没装技能、按路径调用时也认得出：工具输出里有本脚本打印的计数（源码里这里是花括号，读源码不会命中）
RETRO_RAN = re.compile(r'retro_sessions_excluded=\d')
# 技能加载：安装目录下的 SKILL.md，或显式调用
SKILL_PATH = re.compile(r'((?:~|/)[^\s"\'`\\]*?/([\w.:-]+)/SKILL\.md)')
INSTALL_DIRS = ['.agents/skills', '.claude/skills', '.codex/skills', '.pi/agent/skills',
                '.gemini/config/skills', '.gemini/antigravity-cli/skills']
INSTALL_ROOT = re.compile(r'/\.(?:agents|claude|codex|pi/agent|gemini/config|gemini/antigravity-cli)/skills/')
INSTALLED = sorted({os.path.basename(os.path.dirname(p)) for d in INSTALL_DIRS
                    for p in glob.glob(os.path.join(HOME, d, '*', 'SKILL.md'))})
INVOKE = re.compile(r'<command-name>/?([\w.:-]+)</command-name>|<skill>\s*<name>([^<]+)</name>'
                    r'|(?:^|\s)(?:/skill:|/|\$)([A-Za-z0-9][\w.:-]*)')
EDIT_TOOL = re.compile(r'edit|write|patch|replace|create|delete|move', re.I)


def redact(t):
    for pat, rep in SECRETS:
        t = pat.sub(rep, t)
    return t


def minute(ts=None, epoch=None):
    """UTC ISO timestamp or epoch seconds -> local 'YYYY-MM-DD HH:MM'."""
    if epoch is not None:
        return dt.datetime.fromtimestamp(epoch).strftime('%Y-%m-%d %H:%M')
    d = dt.datetime.fromisoformat(ts)
    if d.tzinfo:
        d = d.astimezone().replace(tzinfo=None)
    return d.strftime('%Y-%m-%d %H:%M')


def in_window(when):
    return SINCE <= when < UNTIL


def tilde(p):
    return '~' + p[len(HOME):] if p and p.startswith(HOME) else (p or '')


def excluded_cwd(cwd):
    return bool(EXCLUDE_CWD.search((cwd or '') + '/'))


def line_of(cwd):
    c = tilde(cwd)
    for name, pats in LINES:
        if any(p.search(c) for p in pats):
            return name
    return DEFAULT_LINE


def project_of(cwd):
    if not cwd:
        return '?'
    c = re.sub(r'-wt/[^/]+.*$', '', tilde(cwd))
    parts = c.split('/')
    if len(parts) >= 3 and parts[1] == 'Documents' and parts[2] == 'Codex':
        return 'codex-scratch'
    return '/'.join(parts[-2:]) if len(parts) > 3 else parts[-1]


def classify(text):
    """-> (kind, text), or None to skip."""
    t = text.strip()
    if not t or t.startswith(SKIP_PREFIX):
        return None
    if '<command-name>' in t[:200]:
        name = re.search(r'<command-name>(.*?)</command-name>', t, re.S)
        arg = re.search(r'<command-args>(.*?)</command-args>', t, re.S)
        return 'slash', ((name.group(1).strip() if name else '?') + ' ' + (arg.group(1).strip() if arg else '')).strip()
    if t.startswith('<send_user_message_question_reply>'):
        try:
            items = json.loads(re.search(r'\[.*\]', t, re.S).group(0))
            return 'reply', '\n'.join(f"Q: {i.get('question', '')[:160]} → A: {i.get('answer', '')}" for i in items)
        except (AttributeError, json.JSONDecodeError):
            return None
    if t.startswith('# Files mentioned by the user'):
        m = re.search(r'## My request[^\n]*:\s*\n', t)
        return ('prompt', t[m.end():]) if m else None
    if t.startswith('<pasted_content'):
        return 'paste', t
    return 'prompt', t


def jsonl(path):
    if path.endswith('.zst'):
        data = subprocess.run(['zstd', '-dc', path], capture_output=True).stdout.decode('utf-8', 'replace')
        lines = data.splitlines()
    else:
        lines = open(path, errors='replace')
    for line in lines:
        try:
            yield line, json.loads(line)
        except json.JSONDecodeError:
            continue


records, seen, uuids = [], set(), set()
sessions = {}  # (tool, full session id) -> {cwd, files, retro, invoked}
coverage = collections.defaultdict(lambda: collections.Counter())


def session(tool, sid, cwd, path=None):
    s = sessions.setdefault((tool, sid), {'cwd': cwd, 'files': set(), 'retro': False, 'invoked': set()})
    if path:
        s['files'].add(path)
    return s


def is_skill(name, cwd):
    return name in INSTALLED or any(os.path.isfile(os.path.join(cwd, d, name, 'SKILL.md'))
                                    for d in ('.agents/skills', '.claude/skills'))


def add(tool, sid, short, cwd, when, raw):
    s = session(tool, sid, cwd)
    if RETRO_CALL.search(raw):
        s['retro'] = True
    for m in INVOKE.finditer(raw):  # 用户显式调用技能：/名、$名、/skill:名，或工具注入的技能块
        name = next(g for g in m.groups() if g).lstrip('/')
        if is_skill(name, s['cwd']):
            s['invoked'].add(name)
    r = classify(raw)
    if not r:
        return
    kind, text = r
    text = html.unescape(text).replace(' ', ' ').strip()
    key = (hashlib.md5(text.encode()).hexdigest(), when)
    if not text or key in seen:  # 同一句在两个工具里各存一份时只留一条
        return
    seen.add(key)
    text = redact(text)
    home = s['cwd']  # 会话中途 cd 过也归到会话起点的项目
    records.append(dict(tool=tool, ts=when, line=line_of(home), project=project_of(home), cwd=tilde(home),
                        session=short, kind=kind, text=text, chars=len(text), _key=(tool, sid)))


def recent(pattern):
    files = [f for f in glob.glob(pattern) if os.path.getmtime(f) >= SINCE_EPOCH]
    return files


# ---------- Claude Code ----------
INTERACTIVE_CLAUDE = {'cli', 't3-code', 'claude-desktop-3p'}
for f in recent(f'{HOME}/.claude/projects/*/*.jsonl'):
    coverage['claude']['files'] += 1
    for _, o in jsonl(f):
        if o.get('type') != 'user' or o.get('isSidechain') or o.get('entrypoint') not in INTERACTIVE_CLAUDE:
            continue
        cwd, when = o.get('cwd', ''), minute(o['timestamp']) if o.get('timestamp') else ''
        if not when or not in_window(when) or excluded_cwd(cwd):
            continue
        sid = o.get('sessionId', '')
        s = session('claude', sid, cwd, f)
        c = (o.get('message') or {}).get('content')
        if isinstance(c, list):
            if any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in c):
                continue
            text = '\n'.join(b.get('text', '') for b in c if isinstance(b, dict) and b.get('type') == 'text'
                             and not b.get('text', '').startswith('[Image'))
        elif isinstance(c, str):
            text = c
        else:
            continue
        if o.get('isMeta'):
            if RETRO_CALL.search(text):
                s['retro'] = True
            continue
        if o.get('uuid') in uuids:  # 续接的会话会复制历史消息
            continue
        uuids.add(o.get('uuid'))
        add('claude', sid, sid[:8], cwd, when, text)

# ---------- Codex ----------
INTER_CODEX = {'Codex Desktop', 'codex_work_desktop', 'codex-tui', 'T3 Code'}
for f in recent(f'{HOME}/.codex/sessions/*/*/*/*'):
    if not (f.endswith('.jsonl') or f.endswith('.jsonl.zst')):
        continue
    coverage['codex']['files'] += 1
    meta = None
    for _, o in jsonl(f):
        if o.get('type') == 'session_meta':
            meta = o['payload']
            break
    if not meta or meta.get('originator') not in INTER_CODEX or meta.get('source') not in ('vscode', 'cli'):
        continue
    cwd = meta.get('cwd', '')
    if excluded_cwd(cwd):
        continue
    sid = meta.get('id') or f
    for _, o in jsonl(f):
        p = o.get('payload')
        if o.get('type') != 'response_item' or not isinstance(p, dict) or p.get('type') != 'message' or p.get('role') != 'user':
            continue
        when = minute(o['timestamp'])
        if not in_window(when):
            continue
        session('codex', sid, cwd, f)
        for item in p.get('content', []):
            add('codex', sid, sid[-8:], cwd, when, item.get('text') or '')

# ---------- Antigravity CLI ----------
AGY = f'{HOME}/.gemini/antigravity-cli'
if os.path.exists(f'{AGY}/history.jsonl') and os.path.getmtime(f'{AGY}/history.jsonl') >= SINCE_EPOCH:
    coverage['agy']['files'] += 1
    for _, o in jsonl(f'{AGY}/history.jsonl'):
        when = minute(epoch=o['timestamp'] / 1000)
        cwd = o.get('workspace', '')
        if not in_window(when) or excluded_cwd(cwd):
            continue
        cid = o.get('conversationId') or ''
        transcript = f'{AGY}/brain/{cid}/.system_generated/logs/transcript.jsonl'
        session('agy', cid, cwd, transcript if cid and os.path.exists(transcript) else None)
        t = o.get('display', '')
        if o.get('type') == 'slash_command':
            t = f'<command-name>{t.split()[0] if t.split() else t}</command-name><command-args>{" ".join(t.split()[1:])}</command-args>'
        add('agy', cid, cid[:8], cwd, when, t)

# ---------- pi ----------
for f in recent(f'{HOME}/.pi/agent/sessions/*/*.jsonl'):
    coverage['pi']['files'] += 1
    cwd, sid, msgs = '', '', []
    for _, o in jsonl(f):
        if o.get('type') == 'session':
            cwd, sid = o.get('cwd', ''), str(o.get('id', ''))
        if o.get('type') == 'message' and (o.get('message') or {}).get('role') == 'user':
            c = o['message'].get('content')
            t = c if isinstance(c, str) else '\n'.join(b.get('text', '') for b in (c or []) if isinstance(b, dict) and b.get('type') == 'text')
            msgs.append((o.get('timestamp', ''), t))
    if not msgs or excluded_cwd(cwd) or sid.startswith('wo-'):
        continue
    if AGENT_WRITTEN.search(msgs[0][1][:400]) or msgs[0][1].lstrip().startswith(SKIP_PREFIX):
        continue
    for ts, t in msgs:
        when = minute(ts) if ts else ''
        if when and in_window(when):
            session('pi', sid, cwd, f)
            add('pi', sid, sid[:8], cwd, when, t)

# ---------- 扫描会话里的工具调用：窗口内加载过哪些技能，有没有跑过本脚本 ----------
def skill_of(path, cwd):
    p = os.path.expanduser(path)
    name = os.path.basename(os.path.dirname(p))
    if cwd and os.path.isfile(os.path.join(cwd, 'skills', name, 'SKILL.md')):
        return None  # 会话就在这个技能的源码仓库里，读安装副本多半是在维护它
    if INSTALL_ROOT.search(p):
        return name
    if cwd and (p + '/').startswith(cwd.rstrip('/') + '/'):
        return None  # 在技能自己的仓库里读源码，多半是在改它
    return name


def paths_in(text, cwd):
    return {n for n in (skill_of(m.group(1), cwd) for m in SKILL_PATH.finditer(text)) if n}


def scan(tool, files, cwd):
    found, ran = set(), False
    for f in files:
        for line, o in jsonl(f):
            if RETRO_RAN.search(line):
                ran = True
            if 'SKILL.md' not in line and 'skill' not in line:
                continue
            ts = o.get('timestamp') or o.get('created_at')
            if not isinstance(ts, str) or not in_window(minute(ts)):
                continue
            if tool == 'claude':
                c = (o.get('message') or {}).get('content')
                blocks = c if isinstance(c, list) else [{'type': 'text', 'text': c or ''}]
                for b in blocks:
                    if not isinstance(b, dict):
                        continue
                    if o.get('type') == 'user' and b.get('type') == 'text':
                        found |= {m.group(1).rstrip('/').split('/')[-1]
                                  for m in re.finditer(r'Base directory for this skill: (\S+)', b.get('text', ''))}
                    if o.get('type') == 'assistant' and b.get('type') == 'tool_use' and not EDIT_TOOL.search(b.get('name', '')):
                        found |= paths_in(json.dumps(b.get('input'), ensure_ascii=False), cwd)
            elif tool == 'codex':
                p = o.get('payload') or {}
                if p.get('type') in ('function_call', 'custom_tool_call', 'local_shell_call'):
                    body = json.dumps(p, ensure_ascii=False)
                    if p.get('name') != 'apply_patch' and '*** Begin Patch' not in body:
                        found |= paths_in(body, cwd)
            elif tool == 'agy':
                for call in o.get('tool_calls') or []:
                    if not EDIT_TOOL.search(call.get('name', '')):
                        found |= paths_in(json.dumps(call.get('args'), ensure_ascii=False), cwd)
            elif tool == 'pi':
                m = o.get('message') or {}
                for b in m.get('content') or [] if isinstance(m.get('content'), list) else []:
                    if b.get('type') == 'toolCall' and not EDIT_TOOL.search(b.get('name', '')):
                        found |= paths_in(json.dumps(b.get('arguments'), ensure_ascii=False), cwd)
    return found, ran


# ---------- 去掉复盘会话，编号，统计技能 ----------
scanned = {k: scan(k[0], sorted(sessions[k]['files']), sessions[k]['cwd']) for k in {r['_key'] for r in records}}
retro = {k for k, s in sessions.items() if s['retro']} | {k for k, (_, ran) in scanned.items() if ran}
records = [r for r in records if r['_key'] not in retro]
kept = {r['_key'] for r in records}
records.sort(key=lambda r: (r['ts'], r['tool']))
usage = collections.defaultdict(collections.Counter)
for key in kept:
    for name in scanned[key][0] | sessions[key]['invoked']:
        usage[name][key[0]] += 1

# ---------- 写出 ----------
for r in records:
    coverage[r['tool']]['records'] += 1
for key in kept:
    coverage[key[0]]['sessions'] += 1
run = UNTIL[:10]
n = 2
while os.path.exists(os.path.join(ROOT, run)):
    run, n = f'{UNTIL[:10]}-{n}', n + 1
out = os.path.join(ROOT, run)
os.makedirs(out, mode=0o700)
with open(os.path.join(out, 'corpus.jsonl'), 'w') as fh:
    for i, r in enumerate(records, 1):
        r.pop('_key')
        fh.write(json.dumps({'id': f'U{i:04d}', **r}, ensure_ascii=False) + '\n')
json.dump({'installed': INSTALLED, 'usage': {k: dict(v) for k, v in sorted(usage.items())}},
          open(os.path.join(out, 'skills.json'), 'w'), ensure_ascii=False, indent=1)
warnings = [f'{t}: {c["files"]} 个有更新的记录文件，却没抽出输入，检查记录格式是否变了'
            for t, c in coverage.items() if c['files'] and not c['records']]
meta = dict(run=run, since=SINCE, until=UNTIL, corpus='corpus.jsonl', exclude_ids=[],
            records=len(records), sessions=len(kept), retro_sessions_excluded=len(retro),
            by_tool={t: dict(c) for t, c in sorted(coverage.items())},
            by_kind=dict(collections.Counter(r['kind'] for r in records)),
            by_line=dict(collections.Counter(r['line'] for r in records)), warnings=warnings)
json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), ensure_ascii=False, indent=1)
for name in ('corpus.jsonl', 'skills.json', 'meta.json'):
    os.chmod(os.path.join(out, name), 0o600)

print(f'run {run}: {SINCE} -> {UNTIL}  records={len(records)} sessions={len(kept)} '
      f'chars={sum(r["chars"] for r in records)} retro_sessions_excluded={len(retro)}')
for t, c in sorted(coverage.items()):
    print(f'  {t}: files={c["files"]} sessions={c["sessions"]} records={c["records"]}')
print('  by line:', meta['by_line'], ' by kind:', meta['by_kind'])
for w in warnings:
    print('  WARNING', w)
print(out)
