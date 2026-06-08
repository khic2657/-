"""补测: 原油INE / 股指期货CFFEX / 港股 / 美元指数。"""

import os
import sys
from EmQuantAPI import c

USERNAME = os.environ.get("EMQUANT_USERNAME", "")
PASSWORD = os.environ.get("EMQUANT_PASSWORD", "")

if not USERNAME or not PASSWORD:
    print("错误: 请设置环境变量 EMQUANT_USERNAME 和 EMQUANT_PASSWORD")
    print("  Windows: set EMQUANT_USERNAME=xxx && set EMQUANT_PASSWORD=xxx")
    print("  Linux:   export EMQUANT_USERNAME=xxx && export EMQUANT_PASSWORD=xxx")
    sys.exit(1)


def start_cb(msg):
    return 1


def main_cb(quantdata):
    pass


options = f"ForceLogin=1,UserName={USERNAME},Password={PASSWORD}"
result = c.start(options, start_cb, main_cb)
if result.ErrorCode != 0:
    print(f"登录失败: {result.ErrorMsg}")
    sys.exit(1)
print("登录成功!\n")

try:
    test_codes = {
        # ── 原油 INE 各种写法 ──
        "SC0.INE":     "原油 v0",
        "SC2507.INE":  "原油 2507",
        "SC2508.INE":  "原油 2508",
        "SC2509.INE":  "原油 2509",
        "SC2510.INE":  "原油 2510",
        "SC2512.INE":  "原油 2512",
        "SC2601.INE":  "原油 2601",
        "SC0.SHF":     "原油 SHF",
        "SC0.SHFE":    "原油 SHFE",
        "SC2507.SHF":  "原油2507 SHF",
        # ── 股指期货 CFFEX 各种写法 ──
        "IF0.CFE":     "IF主力 CFE",
        "IF2506.CFE":  "IF2506 CFE",
        "IF2507.CFE":  "IF2507 CFE",
        "IF0.CFX":     "IF主力 CFX",
        "IF0.CFFEX":   "IF主力 CFFEX",
        "IF2506.CFFEX":"IF2506 CFFEX",
        "IF0.SHF":     "IF主力 SHF",
        "IF0.SH":      "IF主力 SH",
        "IF0.CZC":     "IF主力 CZC",
        "IC0.CFE":     "IC主力 CFE",
        "IC2506.CFE":  "IC2506 CFE",
        "IC2507.CFE":  "IC2507 CFE",
        "IC0.CFX":     "IC主力 CFX",
        "IC0.CFFEX":   "IC主力 CFFEX",
        # ── 港股各种写法 ──
        "HSTECH.HK":   "恒生科技 HK",
        "HSI.HK":      "恒生 HK",
        "HSTECH.HKI":  "恒生科技 HKI",
        "HSI.HKI":     "恒生 HKI",
        "HSTECH.HKEX": "恒生科技 HKEX",
        "HSI.HKEX":    "恒生 HKEX",
        "HSTECH.GI":   "恒生科技 GI",
        "HSI.GI":      "恒生 GI",
        "HSTECH.HSI":  "恒生科技 HSI",
        "HSI.HSI":     "恒生 HSI",
        "800700.SH":   "恒生科技指数(沪)",
        "H30533.SH":   "恒生科技(中证)",
        # ── 美元指数各种写法 ──
        "USDINDEX.FX": "美元指数 FX",
        "DXY.FX":      "DXY FX",
        "USDX.FX":     "USDX FX",
        "DXY.GI":      "DXY GI",
        "USDX.GI":     "USDX GI",
        "DXY.FX1":     "DXY FX1",
        "DXY.DINN":    "DXY DINN",
    }

    print(f"{'代码':<20} {'状态':<4} {'说明':<20} {'返回Codes':<20} {'Dates'}")
    print("-" * 80)

    for code, desc in test_codes.items():
        try:
            d = c.csd(code, "CLOSE", "2025-01-01", "2025-05-15",
                      "RowIndex=1,period=1,adjustflag=1,Ispandas=0")
            if isinstance(d, c.EmQuantData):
                if d.ErrorCode == 0 and len(d.Codes) > 0:
                    returned = list(d.Codes)[0]
                    n = len(d.Dates)
                    print(f"{code:<20} {'✓':<4} {desc:<20} {returned:<20} {n}")
                else:
                    print(f"{code:<20} {'✗':<4} {desc:<20} {'':20} Err={d.ErrorCode}")
            else:
                print(f"{code:<20} {'✗':<4} {desc:<20} {'':20} 非EmQuantData")
        except Exception as e:
            print(f"{code:<20} {'!':<4} {desc:<20} {'':20} {e}")

finally:
    c.stop()
    print("\n退出登录")
