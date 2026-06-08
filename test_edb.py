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

try:
    # 文档示例ID + 已知ID
    test_ids = ['EMG00147350', 'EMM00087117', 'EMM00058124']
    for eid in test_ids:
        d = c.edb(eid, 'StartDate=2025-01-01,EndDate=2025-05-30,RowIndex=1')
        if isinstance(d, c.EmQuantData) and d.ErrorCode == 0 and len(d.Codes) > 0:
            q = c.edbquery(eid, 'Name,Unit,Region')
            name = '?'
            if isinstance(q, c.EmQuantData) and q.ErrorCode == 0 and eid in q.Data:
                name = q.Data[eid][0][0]
            n = len(d.Dates)
            last = d.Data[eid][0][-1]
            print(f'{eid}  {name}  n={n}  last={last}  {d.Dates[-1]}')
        else:
            print(f'{eid}  FAIL({d.ErrorCode if isinstance(d, c.EmQuantData) else "N/A"})')

    print()
    print('Scanning EMG001473xx...')
    for suffix in range(100):
        eid = f'EMG001473{suffix:02d}'
        d = c.edb(eid, 'StartDate=2025-01-01,EndDate=2025-05-30,RowIndex=1')
        if isinstance(d, c.EmQuantData) and d.ErrorCode == 0 and len(d.Codes) > 0:
            q = c.edbquery(eid, 'Name,Unit')
            name = '?'
            if isinstance(q, c.EmQuantData) and q.ErrorCode == 0 and eid in q.Data:
                name = q.Data[eid][0][0]
            n = len(d.Dates)
            last = d.Data[eid][0][-1]
            print(f'{eid}  {name}  n={n}  last={last}')

finally:
    c.stop()
