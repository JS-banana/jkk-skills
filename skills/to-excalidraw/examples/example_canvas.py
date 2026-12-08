"""生成脚本模板：复制到临时目录后改内容，不要放进目标项目源码。
用法:
    EXCAL_SKILL_ROOT=<技能目录> python3 -B example_canvas.py <out.excalidraw>

演示：标题 + 图例、分区卡片（自动折行）、分层架构（容器/椭圆/菱形/双向绑定 connect）、演进路径与可点击 link。
"""
import os
import sys

SKILL_ROOT = os.environ.get('EXCAL_SKILL_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True  # 不在技能目录留下 __pycache__
sys.path.insert(0, os.path.join(SKILL_ROOT, 'scripts'))
from excal import DARK, MUTED, PALETTE, Canvas, measure  # noqa: E402

OUT = sys.argv[1]
cv = Canvas(seed=1)  # 固定 seed 便于复现；追加到已有画布时换一个 seed

# ---- 网格（先定再画）：画布宽 1400，边距 40，区间距 30 ----
# 顶栏 y=30..145；左列 x=40 w=380；主图 x=450 w=910；底部路径区 y=780

# 标题、总述、图例
cv.text(40, 30, '示例架构总览', 40)
cv.text(40, 92, '一句话总述：核心请求如何经过校验、分发与存储，并支持离线浏览。', 18, MUTED)
for i, (name, key) in enumerate([('声明', 'blue'), ('授权', 'green'), ('控制', 'orange')]):
    x = 1060 + i * 100
    cv.rect(x, 70, 20, 20, stroke=PALETTE[key][0], bg=PALETTE[key][1])
    cv.text(x + 28, 70, name, 16, PALETTE[key][0])

# ① 分区卡片：颜色与主图环节一致，auto_wrap 自动折行
cv.zone(40, 170, 380, 580, '① 现在的问题')
for i, (t, d, key, tag) in enumerate([
    ('权限分散', '各端重复校验逻辑，缺少统一的策略声明入口', 'green', '授权'),
    ('协议漂移', '文档与代码脱节，排查链路只能人工翻日志', 'blue', '声明'),
    ('变更失控', '上线前缺机械校验，局部改动容易误伤上游', 'orange', '控制'),
]):
    cv.card(60, 228 + i * 124, 340, 108, key, t, d, tag=tag)

cv.card(
    60,
    604,
    340,
    120,
    'violet',
    '核心取舍',
    '状态只保留单一真相源，其余视图由脚本生成',
    lean='倾向：代码优先于手工排版',
    dashed=True,
    link='https://excalidraw.com',
)

# ② 分层架构：接入方 → 核心三段 + 网关判断 → 下层资源（上下对齐）
cv.zone(450, 170, 910, 580, '② 整体架构')
top = cv.rect(480, 228, 850, 92, stroke=PALETTE['violet'][0], bg=PALETTE['violet'][1])
cv.text(500, 240, '接入方', 18, PALETTE['violet'][0])
for i, name in enumerate(['Web 页面', 'CLI 工具', 'Agent']):
    n = cv.ellipse(600 + i * 240, 254, 190, 48, stroke=PALETTE['violet'][0], bg='#ffffff')
    cv.label(n, name, 16)

core = cv.rect(480, 382, 850, 218, stroke=DARK, bg='#f8f9fa', sw=3)
cv.text(500, 394, '核心层', 18, DARK)
s1 = cv.rect(510, 444, 210, 128, stroke=PALETTE['blue'][0], bg=PALETTE['blue'][1])
cv.label(s1, '声明\n统一 Schema', 18, PALETTE['blue'][0])
s2 = cv.diamond(795, 440, 170, 136, stroke=PALETTE['green'][0], bg=PALETTE['green'][1])
cv.label(s2, '授权校验\n通过?', 16, PALETTE['green'][0])
s3 = cv.rect(1050, 444, 240, 128, stroke=PALETTE['orange'][0], bg=PALETTE['orange'][1])
cv.label(s3, '控制执行\n审计与回退', 18, PALETTE['orange'][0])

cv.connect(top, core, label='标准请求', side_a='bottom', side_b='top', color=PALETTE['violet'][0])
cv.connect(s1, s2, label='校验', color=DARK)
cv.connect(s2, s3, label='放行', color=PALETTE['green'][0])

res = cv.rect(480, 642, 850, 88, stroke=PALETTE['blue'][0], bg=PALETTE['blue'][1])
cv.text(500, 654, '持久化资源', 18, PALETTE['blue'][0])
for i, name in enumerate(['策略仓库', '凭据索引', '审计日志']):
    r = cv.rect(510 + i * 270, 682, 230, 38, stroke=PALETTE['blue'][0], bg='#ffffff')
    cv.label(r, name, 15)
cv.connect(core, res, side_a='bottom', side_b='top', color=PALETTE['blue'][0], dashed=True)

# ③ 演进路径：步骤卡 + connect 自动绑定，关键依赖用红字写在下方
cv.zone(40, 780, 1320, 190, '③ 演进路径')
steps = [
    cv.card(80 + i * 320, 836, 270, 84, key, t, d, desc_fs=15)
    for i, (t, d, key) in enumerate([
        ('1  建基线', '统一 Schema 与校验', 'gray'),
        ('2  接渲染', '自动出离线 HTML', 'green'),
        ('3  配增量', '补丁与差异回读', 'blue'),
        ('4  扩联动', '按需嵌入阅读页', 'violet'),
    ])
]
for a, b in zip(steps, steps[1:]):
    cv.connect(a, b)

warn = '关键依赖：先确保所有节点双向绑定通过 check，再交付渲染产物'
cv.text(steps[0]['x'], 932, warn, 16, PALETTE['red'][0])
assert measure(warn, 16)[0] < 600

cv.save(OUT)  # 已存在会报错：已有画布用 cv.append_to(OUT)
print(OUT)
