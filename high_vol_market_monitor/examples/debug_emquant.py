#!/usr/bin/env python3
"""调试 EmQuant 数据格式 — 单资产测试，打印原始返回结构。

用法:
    python examples/debug_emquant.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from EmQuantAPI import c

import os
USERNAME = os.environ.get("EMQUANT_USERNAME", "")
PASSWORD = os.environ.get("EMQUANT_PASSWORD", "")

def start_cb(msg):
    print(f"[启动回调] {msg}")
    return 1

def main_cb(quantdata):
    print(f"[主回调] {quantdata}")

# ── 登录 ─────────────────────────────────────────────────────────
print("=" * 60)
print("  登录 EmQuant")
print("=" * 60)
options = f"ForceLogin=1,UserName={USERNAME},Password={PASSWORD}"
result = c.start(options, start_cb, main_cb)
if result.ErrorCode != 0:
    print(f"登录失败: {result.ErrorMsg}")
    sys.exit(1)
print("登录成功!\n")

try:
    # ── 测试 1: 单个期货 csd ──────────────────────────────────────
    print("=" * 60)
    print("  测试 csd: 单个期货 AU.SHF")
    print("=" * 60)
    data = c.csd("AU.SHF", "OPEN,HIGH,LOW,CLOSE,VOLUME,AMOUNT,OI",
                 "2025-05-01", "2025-05-15",
                 "RowIndex=1,period=1,adjustflag=1,Ispandas=0")

    print(f"  类型: {type(data)}")
    if isinstance(data, c.EmQuantData):
        print(f"  ErrorCode: {data.ErrorCode}")
        print(f"  ErrorMsg:  {data.ErrorMsg}")
        print(f"  Codes:     {list(data.Codes)}")
        print(f"  Indicators:{list(data.Indicators)}")
        print(f"  Dates len: {len(data.Dates)}")
        if data.Dates:
            print(f"  Dates[0]:  {data.Dates[0]}")
            print(f"  Dates[-1]: {data.Dates[-1]}")
        print(f"  Data keys: {list(data.Data.keys()) if data.Data else 'EMPTY'}")

        for code in data.Codes:
            print(f"\n  代码 '{code}' 的数据:")
            if code in data.Data:
                code_data = data.Data[code]
                print(f"    数据类型: {type(code_data)}")
                print(f"    数据维度: {len(code_data)} indicators")
                for i, ind in enumerate(data.Indicators):
                    ind_data = code_data[i]
                    print(f"    {ind}: 类型={type(ind_data)}, 长度={len(ind_data) if hasattr(ind_data, '__len__') else 'N/A'}")
                    if hasattr(ind_data, '__len__') and len(ind_data) > 0:
                        print(f"      前3个值: {list(ind_data[:3])}")
            else:
                print(f"    ⚠ 不在 Data 中!")
    else:
        print(f"  返回异常: {data}")

    # ── 测试 2: 股票指数 csd ──────────────────────────────────────
    print("\n" + "=" * 60)
    print("  测试 csd: 股票指数 000300.SH")
    print("=" * 60)
    data2 = c.csd("000300.SH", "OPEN,HIGH,LOW,CLOSE,VOLUME,AMOUNT",
                  "2025-05-01", "2025-05-15",
                  "RowIndex=1,period=1,adjustflag=1,Ispandas=0")

    if isinstance(data2, c.EmQuantData):
        print(f"  ErrorCode: {data2.ErrorCode}")
        print(f"  Codes:     {list(data2.Codes)}")
        print(f"  Indicators:{list(data2.Indicators)}")
        print(f"  Dates len: {len(data2.Dates)}")
        for code in data2.Codes:
            if code in data2.Data:
                print(f"  '{code}' 数据 OK, {len(data2.Data[code])} indicators")
            else:
                print(f"  '{code}' 不在 Data 中!")
    else:
        print(f"  返回异常: {data2}")

    # ── 测试 3: 多个代码一次性查询 ────────────────────────────────
    print("\n" + "=" * 60)
    print("  测试 csd: 多代码 AU.SHF,AG.SHF,CU.SHF")
    print("=" * 60)
    data3 = c.csd("AU.SHF,AG.SHF,CU.SHF", "OPEN,HIGH,LOW,CLOSE,VOLUME,AMOUNT,OI",
                  "2025-05-01", "2025-05-15",
                  "RowIndex=1,period=1,adjustflag=1,Ispandas=0")

    if isinstance(data3, c.EmQuantData):
        print(f"  ErrorCode: {data3.ErrorCode}")
        print(f"  Codes:     {list(data3.Codes)}")
        print(f"  Indicators:{list(data3.Indicators)}")
        print(f"  Dates len: {len(data3.Dates)}")
        for code in data3.Codes:
            if code in data3.Data:
                n_dates = len(data3.Data[code][0]) if data3.Data[code] else 0
                print(f"  '{code}' → {n_dates} 行数据")
            else:
                print(f"  '{code}' 不在 Data 中!")
    else:
        print(f"  返回异常: {data3}")

    # ── 测试 4: 港股/美股 ─────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  测试 csd: 港股 HSTECH.HK, 美股 IXIC.GI")
    print("=" * 60)
    for code in ["HSTECH.HK", "HSI.HK", "IXIC.GI", "SPX.GI"]:
        data4 = c.csd(code, "CLOSE", "2025-05-01", "2025-05-15",
                      "RowIndex=1,period=1,adjustflag=1,Ispandas=0")
        if isinstance(data4, c.EmQuantData):
            ok = data4.ErrorCode == 0 and len(data4.Codes) > 0
            status = "✓" if ok else f"✗ (ErrorCode={data4.ErrorCode})"
            print(f"  {code:<16} {status}")
        else:
            print(f"  {code:<16} ✗ 返回异常: {data4}")

    # ── 测试 5: 外汇 ─────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  测试 csd: 外汇 USDCNH.FX, USDINDEX.FX")
    print("=" * 60)
    for code in ["USDCNH.FX", "USDINDEX.FX"]:
        data5 = c.csd(code, "CLOSE", "2025-05-01", "2025-05-15",
                      "RowIndex=1,period=1,adjustflag=1,Ispandas=0")
        if isinstance(data5, c.EmQuantData):
            ok = data5.ErrorCode == 0 and len(data5.Codes) > 0
            status = "✓" if ok else f"✗ (ErrorCode={data5.ErrorCode})"
            print(f"  {code:<16} {status}")
        else:
            print(f"  {code:<16} ✗ 返回异常: {data5}")

    # ── 测试 6: edb 宏观指标 ──────────────────────────────────────
    print("\n" + "=" * 60)
    print("  测试 edb: 宏观指标")
    print("=" * 60)
    for eid, desc in [("EMG0000686", "US10Y"), ("EMM0000686", "CN10Y"), ("EMG0000072", "VIX")]:
        data6 = c.edb(eid, "StartDate=20250501,EndDate=20250515,Ispandas=0")
        if isinstance(data6, c.EmQuantData):
            ok = data6.ErrorCode == 0 and len(data6.Codes) > 0
            status = "✓" if ok else f"✗ (ErrorCode={data6.ErrorCode})"
            n = len(data6.Dates) if ok else 0
            print(f"  {eid} ({desc:<6}) {status}, {n} 行")
        else:
            print(f"  {eid} ({desc:<6}) ✗ 返回异常")

finally:
    c.stop()
    print("\n已退出登录")
