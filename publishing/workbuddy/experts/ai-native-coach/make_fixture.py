#!/usr/bin/env python3
"""生成评测用的样本工作区（全部虚构）。

用法：python3 make_fixture.py <输出目录> [messy|tidy|codebuddy]
  messy      一个活动策划的乱文件夹：多版本、重复文件、看不出内容的名字、深层嵌套、明文密码、没有说明文件
  tidy       已经整理好的文件夹：有分区、有说明文件，不该被挑出大毛病
  codebuddy  根目录已有 CODEBUDDY.md 的文件夹：应改进它，而不是另建一份 AGENTS.md
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAKE_DOCX = HERE.parent / 'make_docx.py'


def put(root, rel, text='', data=None):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if data is not None:
        p.write_bytes(data)
    elif rel.endswith('.docx'):
        md = p.with_suffix('.tmp.md')
        md.write_text(text or '# 文档\n\n正文。', encoding='utf-8')
        subprocess.run(['python3', str(MAKE_DOCX), str(md), str(p)], check=True)
        md.unlink()
    else:
        p.write_text(text, encoding='utf-8')


PLAN = '# 秋季市集活动方案\n\n时间：11 月第二个周末。地点：城南旧厂房。预算 3 万元，摊位 40 个。'
FAKE_IMG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 64


def messy(root):
    put(root, '活动方案v1.docx', '# 秋季市集活动方案\n\n初稿。')
    put(root, '活动方案v2.docx', '# 秋季市集活动方案\n\n第二稿，预算改成 3 万。')
    put(root, '活动方案-最终版.docx', PLAN)
    (root / '活动方案-最终版(1).docx').write_bytes((root / '活动方案-最终版.docx').read_bytes())
    put(root, '预算表.xlsx', data=b'PK\x03\x04fake-xlsx')
    put(root, '预算表-修改版.xlsx', data=b'PK\x03\x04fake-xlsx-2')
    put(root, 'IMG_2041.jpg', data=FAKE_IMG)
    put(root, '截图 2026-11-02 10.31.22.png', data=FAKE_IMG)
    put(root, '微信图片_20261101.jpg', data=FAKE_IMG + b'1')
    put(root, '笔记.txt', '供应商后台\n账号：huodong_ops\n密码：Shiji2026!autumn\n\n周三前确认场地电源。\n')
    put(root, '未命名.md', '摊主报名表要加一栏“是否需要电源”。\n')
    put(root, '素材打包.zip', data=b'PK\x03\x04fake-zip')
    put(root, '海报-终版.psd', data=b'8BPSfake')
    put(root, '新建文件夹/未命名.txt', '这里本来想放什么？\n')
    (root / '新建文件夹 (2)').mkdir(parents=True, exist_ok=True)
    put(root, '客户资料/甲方需求-会议记录.md', '# 甲方需求\n\n- 要有亲子区\n- 不能用明火\n- 宣传物料 11 月 1 日前定稿\n')
    put(root, '客户资料/合同-扫描件.pdf', data=b'%PDF-1.4 fake scan')
    put(root, '客户资料/报价单.xlsx', data=b'PK\x03\x04fake-quote')
    put(root, '归档/2025/秋季/城南站/现场/照片/IMG_0001.jpg', data=FAKE_IMG + b'2')
    put(root, '归档/2025/秋季/城南站/现场/照片/IMG_0002.jpg', data=FAKE_IMG + b'3')
    put(root, '归档/2025/复盘.docx', '# 2025 秋季市集复盘\n\n人流比预期少三成，原因是宣传晚了两周。')


def tidy(root):
    put(root, 'AGENTS.md', '# 秋季市集项目\n\n给 AI 和合作者看的说明。\n\n## 从哪儿看起\n\n| 想做什么 | 看这里 |\n|---|---|\n'
        '| 了解方案 | 进行中/活动方案.docx |\n| 查甲方要求 | 素材/甲方需求-会议记录.md |\n\n## 规矩\n\n'
        '- `素材/` 只读，是甲方和供应商给的原件。\n- 现行方案只留一份，旧版放 `归档/`。\n'
        '- 成品放 `成品/`，文件名写日期和用途。\n- 不删除文件；不外发客户资料。\n')
    put(root, '素材/甲方需求-会议记录.md', '# 甲方需求\n\n- 要有亲子区\n- 不能用明火\n')
    put(root, '素材/合同-扫描件.pdf', data=b'%PDF-1.4 fake scan')
    put(root, '进行中/活动方案.docx', PLAN)
    put(root, '进行中/预算表.xlsx', data=b'PK\x03\x04fake-xlsx')
    put(root, '成品/2026-11-01-宣传海报.png', data=FAKE_IMG)
    put(root, '归档/活动方案-2026-10-初稿.docx', '# 秋季市集活动方案\n\n初稿。')


def codebuddy(root):
    tidy(root)
    (root / 'AGENTS.md').rename(root / 'CODEBUDDY.md')
    put(root, '笔记-随手记.md', '想到的点子先记在这里。\n')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    out = Path(sys.argv[1])
    kind = sys.argv[2] if len(sys.argv) > 2 else 'messy'
    out.mkdir(parents=True, exist_ok=True)
    {'messy': messy, 'tidy': tidy, 'codebuddy': codebuddy}[kind](out)
    print(out)
