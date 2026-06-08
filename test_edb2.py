"""搜索关键宏观指标 ID — 扫描多个区间。"""
import os
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from EmQuantAPI import c

USERNAME = os.environ.get("EMQUANT_USERNAME", "")
PASSWORD = os.environ.get("EMQUANT_PASSWORD", "")

if not USERNAME or not PASSWORD:
    print("错误: 请设置环境变量 EMQUANT_USERNAME 和 EMQUANT_PASSWORD")
    print("  Windows: set EMQUANT_USERNAME=xxx && set EMQUANT_PASSWORD=xxx")
    print("  Linux:   export EMQUANT_USERNAME=xxx && export EMQUANT_PASSWORD=xxx")
    sys.exit(1)

result = c.start(f'ForceLogin=1,UserName={USERNAME},Password={PASSWORD}', lambda m: 1, lambda d: None)
if result.ErrorCode != 0:
    print(f"登录失败: {result.ErrorMsg}")
    sys.exit(1)

# 扫描多个区间，找关键宏观指标
ranges = [
    # 中国宏观 (EMM)
    ('EMM00000', 0, 200),    # 中国基础指标
    ('EMM00001', 0, 200),
    ('EMM00002', 0, 200),
    ('EMM00003', 0, 200),
    ('EMM00004', 0, 200),
    ('EMM00005', 0, 200),
    ('EMM00006', 0, 200),
    ('EMM00007', 0, 200),
    ('EMM00008', 0, 200),
    ('EMM00009', 0, 200),
    ('EMM00010', 0, 200),
    ('EMM00011', 0, 200),
    ('EMM00012', 0, 200),
    ('EMM00013', 0, 200),
    ('EMM00014', 0, 200),
    ('EMM00015', 0, 200),
    # 美国/全球 (EMG)
    ('EMG00000', 0, 200),
    ('EMG00001', 0, 200),
    ('EMG00002', 0, 200),
    ('EMG00003', 0, 200),
    ('EMG00004', 0, 200),
    ('EMG00005', 0, 200),
    ('EMG00006', 0, 200),
    ('EMG00007', 0, 200),
    ('EMG00008', 0, 200),
    ('EMG00009', 0, 200),
    ('EMG00010', 0, 200),
    ('EMG00011', 0, 200),
    ('EMG00012', 0, 200),
    ('EMG00013', 0, 200),
    ('EMG00014', 0, 200),
    ('EMG00015', 0, 200),
]

# 关键词过滤 — 只关注这些
keywords = ['收益率', '国债', '利率', 'CPI', 'PPI', 'PMI', 'GDP', '社融',
            'M1', 'M2', 'LPR', 'SHIBOR', '失业', '非农', 'CPI', '通胀',
            'VIX', '波动', 'bond', 'yield', 'treasury', 'rate', 'CPI', 'PPI',
            'GDP', 'employment', 'unemployment', 'NFP', 'ISM']

try:
    found = []
    for prefix, start, end in ranges:
        for suffix in range(start, end):
            eid = f'{prefix}{suffix:03d}'
            d = c.edb(eid, 'StartDate=2025-01-01,EndDate=2025-05-30,RowIndex=1')
            if isinstance(d, c.EmQuantData) and d.ErrorCode == 0 and len(d.Codes) > 0:
                q = c.edbquery(eid, 'Name,Unit')
                name = '?'
                if isinstance(q, c.EmQuantData) and q.ErrorCode == 0 and eid in q.Data:
                    name = q.Data[eid][0][0]
                # 过滤：只保留名称包含关键词的
                name_lower = name.lower()
                if any(kw.lower() in name_lower for kw in keywords):
                    n = len(d.Dates)
                    last = d.Data[eid][0][-1]
                    print(f'{eid}  {name:<50} n={n:<4} last={last}')
                    found.append(eid)

    print(f'\n=== 共找到 {len(found)} 个关键指标 ===')
finally:
    c.stop()
