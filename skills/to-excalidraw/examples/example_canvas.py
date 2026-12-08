"""生成脚本模板：复制到临时目录后改内容，不要放进目标项目源码。
用法:
    EXCAL_SKILL_ROOT=<技能目录> python3 -B example_canvas.py <out.excalidraw>

演示：
- 流式布局（zone_wrap / stack / row）消除手算卡片 y 与高度
- 多元素类型（ellipse / diamond / card + link）与自动折行
- connect() 自动边缘锚点、多连线端口错开与正交折弯
"""
import os
import sys

SKILL_ROOT = os.environ.get('EXCAL_SKILL_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True  # 不在技能目录留下 __pycache__
sys.path.insert(0, os.path.join(SKILL_ROOT, 'scripts'))
from excal import DARK, MUTED, PALETTE, SOFT_BG, Canvas  # noqa: E402

OUT = sys.argv[1]
cv = Canvas(seed=1)  # 仅新建画布可用固定 seed；增量编辑已有画布请用 Canvas.open(OUT)

# ---- 顶栏：标题、一句话总述与图例 ----
cv.text(40, 30, '示例架构总览', 40)
cv.text(40, 92, '一句话总述：核心请求如何经过校验、分发与存储，并支持离线浏览。', 18, MUTED)
for i, (name, key) in enumerate([('声明', 'blue'), ('授权', 'green'), ('控制', 'orange')]):
    lx = 1060 + i * 100
    cv.rect(lx, 70, 20, 20, stroke=PALETTE[key][0], bg=PALETTE[key][1])
    cv.text(lx + 28, 70, name, 16, PALETTE[key][0])

# ---- ① 左列：zone_wrap + stack 自动堆叠（默认白底细框 + 底部高亮句） ----
with cv.zone_wrap(40, 170, 380, '① 现在的问题') as z1:
    st = cv.stack(z1.x, z1.y, z1.w, gap=14)
    st.card('green', '权限分散', '各端重复校验，缺少统一的策略声明入口', tag='授权')
    st.card('blue', '协议漂移', '文档与代码脱节，排查链路只能人工翻日志', tag='声明')
    st.card('orange', '变更失控', '上线前缺机械校验，局部改动容易误伤上游', tag='控制')
    st.card(
        'violet',
        '核心取舍',
        '状态只保留单一真相源，视图由脚本生成',
        highlight='倾向：代码优先于手工排版',
        highlight_color='violet',
        surface='tint',
        dashed=True,
        link='https://excalidraw.com',
    )

# ---- ② 主区：分层架构（外层极浅底 SOFT_BG + 内层白底子卡 + 核心枢纽浅彩点缀） ----
with cv.zone_wrap(450, 170, 910, '② 整体架构') as z2:
    # 接入层
    top = cv.rect(z2.x, z2.y, z2.w, 96, stroke=PALETTE['violet'][0], bg=SOFT_BG['violet'])
    cv.text(z2.x + 18, z2.y + 12, '接入方', 18, PALETTE['violet'][0])
    r_in = cv.row(z2.x + 120, z2.y + 32, z2.w - 140, cols=3, gap=24)
    for name in ('Web 页面', 'CLI 工具', 'Agent'):
        r_in.ellipse(46, label=name, label_fs=16, stroke=PALETTE['violet'][0], bg='#ffffff')

    # 核心层
    core_y = top['y'] + top['height'] + 62
    core = cv.rect(z2.x, core_y, z2.w, 224, stroke=DARK, bg='#ffffff', sw=2)
    cv.text(z2.x + 18, core_y + 12, '核心层', 18, DARK)
    r_core = cv.row(z2.x + 28, core_y + 58, z2.w - 56, cols=3, gap=68)
    s1 = r_core.rect(136, label='声明\n统一 Schema', label_fs=18, label_color=PALETTE['blue'][0],
                     stroke=PALETTE['blue'][0], bg='#ffffff')
    s2 = r_core.diamond(136, label='授权校验\n通过?', label_fs=15, label_color=PALETTE['green'][0],
                        stroke=PALETTE['green'][0], bg=PALETTE['green'][1], sw=2)
    s3 = r_core.rect(136, label='控制执行\n审计与回退', label_fs=18, label_color=PALETTE['orange'][0],
                     stroke=PALETTE['orange'][0], bg=PALETTE['orange'][1], sw=2)

    cv.connect(top, core, label='标准请求', side_a='bottom', side_b='top', color=PALETTE['violet'][0])
    cv.connect(s1, s2, label='校验', color=DARK)
    cv.connect(s2, s3, label='放行', color=PALETTE['green'][0])

    # 持久化层
    res_y = core['y'] + core['height'] + 44
    res = cv.rect(z2.x, res_y, z2.w, 92, stroke=PALETTE['blue'][0], bg=SOFT_BG['blue'])
    cv.text(z2.x + 18, res_y + 12, '持久化资源', 18, PALETTE['blue'][0])
    r_res = cv.row(z2.x + 28, res_y + 42, z2.w - 56, cols=3, gap=32)
    for name in ('策略仓库', '凭据索引', '审计日志'):
        r_res.rect(38, label=name, label_fs=15, stroke=PALETTE['blue'][0], bg='#ffffff')
    cv.connect(core, res, side_a='bottom', side_b='top', color=PALETTE['blue'][0], dashed=True)

# 对齐左右两区底边，再排底部路径区
bottom_y = max(z1.bottom, z2.bottom)
z1.frame['height'] = bottom_y - z1.frame['y']
z2.frame['height'] = bottom_y - z2.frame['y']

# ---- ③ 底部路径区：row 等宽步骤卡 + 自动连线 ----
with cv.zone_wrap(40, bottom_y + 30, 1320, '③ 演进路径') as z3:
    r_steps = cv.row(z3.x, z3.y, z3.w, cols=4, gap=48)
    steps = [
        r_steps.card(key, t, d, h=86, desc_fs=15)
        for t, d, key in (
            ('1  建基线', '统一 Schema 与校验', 'gray'),
            ('2  接渲染', '自动出离线 HTML', 'green'),
            ('3  配增量', '打开修改与快照对比', 'blue'),
            ('4  扩联动', '按需嵌入阅读页', 'violet'),
        )
    ]
    for a, b in zip(steps, steps[1:]):
        cv.connect(a, b)
    cv.text(z3.x, r_steps.bottom + 14, '关键依赖：先通过 check 校验绑定与重叠，再交付离线 HTML / SVG', 16, PALETTE['red'][0])

cv.save(OUT)
print(OUT)
