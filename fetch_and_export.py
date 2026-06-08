"""拉取所有已验证可用的 EmQuant 数据，导出 Excel 查看效果。"""

import os
import sys
import pandas as pd
from EmQuantAPI import c

USERNAME = os.environ.get("EMQUANT_USERNAME", "")
PASSWORD = os.environ.get("EMQUANT_PASSWORD", "")

if not USERNAME or not PASSWORD:
    print("错误: 请设置环境变量 EMQUANT_USERNAME 和 EMQUANT_PASSWORD")
    print("  Windows: set EMQUANT_USERNAME=xxx && set EMQUANT_PASSWORD=xxx")
    print("  Linux:   export EMQUANT_USERNAME=xxx && export EMQUANT_PASSWORD=xxx")
    sys.exit(1)

# ── 登录 ─────────────────────────────────────────────────────────
result = c.start(
    f"ForceLogin=1,UserName={USERNAME},Password={PASSWORD}",
    lambda m: 1, lambda d: None,
)
if result.ErrorCode != 0:
    print(f"登录失败: {result.ErrorMsg}")
    sys.exit(1)
print("登录成功!\n")

try:
    # ── 所有已验证可用的代码 ──────────────────────────────────────────
    codes = {
        # 上期所主力
        "AU0.SHF":   "沪金",
        "AG0.SHF":   "沪银",
        "CU0.SHF":   "沪铜",
        "AL0.SHF":   "沪铝",
        "RB0.SHF":   "螺纹钢",
        "HC0.SHF":   "热卷",
        # 大商所主力
        "I0.DCE":    "铁矿石",
        "J0.DCE":    "焦炭",
        "JM0.DCE":   "焦煤",
        "M0.DCE":    "豆粕",
        "Y0.DCE":    "豆油",
        "C0.DCE":    "玉米",
        # 郑商所主力
        "SR0.CZC":   "白糖",
        "CF0.CZC":   "棉花",
        # 能源中心 (具体合约)
        "SC2507.INE":"原油2507",
        "SC2508.INE":"原油2508",
        "SC2509.INE":"原油2509",
        # 股指期货 (具体合约)
        "IF2506.CFE":"IF沪深300",
        "IF2507.CFE":"IF沪深300",
        "IC2506.CFE":"IC中证500",
        "IC2507.CFE":"IC中证500",
        # A股指数
        "000300.SH": "沪深300",
        "000905.SH": "中证500",
        "399006.SZ": "创业板指",
        # 美股指数
        "IXIC.GI":   "纳斯达克",
        "SPX.GI":    "标普500",
        # 外汇
        "USDCNH.FX": "美元兑离岸人民币",
        "USDX.FX":   "美元指数",
    }

    codes_str = ",".join(codes.keys())
    names = list(codes.values())
    emq_codes = list(codes.keys())

    # ── 拉取数据 ─────────────────────────────────────────────────────
    print(f"拉取 {len(codes)} 个品种, 2024-01-01 → 2025-05-30 ...")
    data = c.csd(
        codes_str,
        "OPEN,HIGH,LOW,CLOSE,VOLUME,AMOUNT,OI",
        "2024-01-01", "2025-05-30",
        "RowIndex=1,period=1,adjustflag=1,Ispandas=0",
    )

    if data.ErrorCode != 0:
        print(f"csd 失败: {data.ErrorCode} - {data.ErrorMsg}")
        sys.exit(1)

    print(f"返回 {len(data.Codes)} 个品种, {len(data.Dates)} 个交易日\n")

    # ── 整理成 DataFrame ─────────────────────────────────────────────
    rows = []
    code_to_name = dict(zip(emq_codes, names))

    for emq_code in data.Codes:
        name = code_to_name.get(emq_code, emq_code)
        for j, date in enumerate(data.Dates):
            row = {"日期": date, "品种代码": emq_code, "品种名称": name}
            for i, ind in enumerate(data.Indicators):
                row[ind] = data.Data[emq_code][i][j]
            rows.append(row)

    df = pd.DataFrame(rows)
    print(f"总行数: {len(df):,}")
    print(f"品种数: {df['品种代码'].nunique()}")
    print(f"日期范围: {df['日期'].min()} → {df['日期'].max()}")

    # ── 导出 Excel ───────────────────────────────────────────────────
    output = "emquant_data_preview.xlsx"

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        # Sheet 1: 全部数据
        df.to_excel(writer, sheet_name="全部数据", index=False)

        # Sheet 2: 每个品种最新5天
        latest_rows = []
        for code in data.Codes:
            name = code_to_name.get(code, code)
            code_df = df[df["品种代码"] == code].tail(5)
            for _, r in code_df.iterrows():
                latest_rows.append(r)
        pd.DataFrame(latest_rows).to_excel(writer, sheet_name="最新5天", index=False)

        # Sheet 3: 品种汇总
        summary = []
        for code in data.Codes:
            name = code_to_name.get(code, code)
            code_df = df[df["品种代码"] == code]
            summary.append({
                "品种代码": code,
                "品种名称": name,
                "交易日数": len(code_df),
                "最新收盘价": code_df["CLOSE"].iloc[-1] if len(code_df) > 0 else None,
                "最高价": code_df["HIGH"].max() if len(code_df) > 0 else None,
                "最低价": code_df["LOW"].min() if len(code_df) > 0 else None,
            })
        pd.DataFrame(summary).to_excel(writer, sheet_name="品种汇总", index=False)

    print(f"\n已导出: {output}")

finally:
    c.stop()
    print("退出登录")
