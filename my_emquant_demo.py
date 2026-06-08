# -*- coding:utf-8 -*-
"""
EMQuantAPI Python 调用示例
基于东方财富量化接口 EMQuantAPI
"""

import sys
import os
from datetime import datetime, timedelta

# 添加 python3 目录到路径，以便导入 EmQuantAPI
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "python3"))

from EmQuantAPI import c, eOT_buy, eOT_sell, eCfnMode_EndCount

# ============================================================
#  账号密码配置区 - 从环境变量读取
# ============================================================
USERNAME = os.environ.get("EMQUANT_USERNAME", "")
PASSWORD = os.environ.get("EMQUANT_PASSWORD", "")
# ============================================================


def main_callback(quantdata):
    """
    主回调函数，处理登录掉线等全局事件
    :param quantdata: c.EmQuantData
    """
    print("[主回调]", str(quantdata))
    if str(quantdata.ErrorCode) == "10001011" or str(quantdata.ErrorCode) == "10001009":
        print("账号已掉线，可在此处自动重连")


def start_callback(message):
    """启动回调，打印启动信息"""
    print("[启动]", message)
    return 1


def csq_callback(quantdata):
    """
    实时行情订阅回调
    :param quantdata: c.EmQuantData
    """
    print("[实时行情]", str(quantdata))


def cnq_callback(quantdata):
    """
    资讯订阅回调
    :param quantdata: c.EmQuantData
    """
    print("[资讯订阅]")
    for code in quantdata.Data:
        for item in quantdata.Data[code]:
            print(item)


def check_error(data, api_name: str) -> bool:
    """
    检查返回数据是否有错误
    :param data: EmQuantData 或错误信息
    :param api_name: API 名称，用于打印
    :return: True 表示有错误，False 表示正常
    """
    if not isinstance(data, c.EmQuantData):
        print(f"[{api_name}] 返回异常: {data}")
        return True
    if data.ErrorCode != 0:
        print(f"[{api_name}] 错误: {data.ErrorMsg}")
        return True
    return False


def print_data_flat(data):
    """打印一维数据（如 css 返回格式）"""
    for code in data.Codes:
        for i in range(len(data.Indicators)):
            print(f"  {code} - {data.Indicators[i]}: {data.Data[code][i]}")


def print_data_matrix(data):
    """打印二维数据（如 csd 返回格式）"""
    for code in data.Codes:
        print(f"\n  代码: {code}")
        for i in range(len(data.Indicators)):
            for j in range(len(data.Dates)):
                print(f"    {data.Indicators[i]} @ {data.Dates[j]}: {data.Data[code][i][j]}")


def login():
    """
    登录 EMQuantAPI
    :return: 登录结果
    """
    if not USERNAME or not PASSWORD:
        print("错误: 请设置环境变量 EMQUANT_USERNAME 和 EMQUANT_PASSWORD")
        print("  Windows: set EMQUANT_USERNAME=xxx && set EMQUANT_PASSWORD=xxx")
        print("  Linux:   export EMQUANT_USERNAME=xxx && export EMQUANT_PASSWORD=xxx")
        sys.exit(1)

    options = f"ForceLogin=1,UserName={USERNAME},Password={PASSWORD}"
    result = c.start(options, start_callback, main_callback)
    if result.ErrorCode != 0:
        print(f"登录失败: {result.ErrorMsg}")
        sys.exit(1)
    print("登录成功!")
    return result


def logout():
    """退出登录"""
    c.stop()
    print("已退出登录")


# ============================================================
#  API 功能示例
# ============================================================

def demo_csd():
    """csd - 序列数据查询（历史日线等）"""
    print("\n" + "=" * 50)
    print("csd 序列数据查询")
    print("=" * 50)

    data = c.csd(
        "300059.SZ,600425.SH",   # 代码
        "open,close,high,low",    # 指标
        "2025-05-01",             # 开始日期
        "2025-05-15",             # 结束日期
        "RowIndex=1,period=1,adjustflag=1,Ispandas=0"
    )
    if check_error(data, "csd"):
        return
    print_data_matrix(data)


def demo_css():
    """css - 截面数据查询（最新快照）"""
    print("\n" + "=" * 50)
    print("css 截面数据查询")
    print("=" * 50)

    data = c.css(
        "300059.SZ,000002.SZ",   # 代码
        "open,close,high,low",   # 指标
        "TradeDate=20250515, Ispandas=0"
    )
    if check_error(data, "css"):
        return
    print_data_flat(data)


def demo_cmc():
    """cmc - 分钟线数据"""
    print("\n" + "=" * 50)
    print("cmc 分钟线数据")
    print("=" * 50)

    end_date = datetime.today().strftime("%Y-%m-%d")
    start_date = (datetime.today() - timedelta(days=3)).strftime("%Y-%m-%d")

    data = c.cmc(
        "300059.SZ",          # 代码
        "OPEN,CLOSE,HIGH,LOW,NOW",  # 指标
        start_date,           # 开始日期
        end_date,             # 结束日期
        "RowIndex=2,Ispandas=0"
    )
    if check_error(data, "cmc"):
        return
    for i in range(len(data.Indicators)):
        for j in range(len(data.Dates)):
            print(f"  {data.Indicators[i]} @ {data.Dates[j]}: {data.Data[i][j]}")


def demo_cses():
    """cses - 板块/行业统计数据"""
    print("\n" + "=" * 50)
    print("cses 板块统计数据")
    print("=" * 50)

    data = c.cses(
        "B_011001003",                          # 板块代码
        "SECTOPREAVG,CFOPSAVG,SECTORCOUNT",      # 指标
        "TradeDate=2025-05-15,type=1"
    )
    if check_error(data, "cses"):
        return
    print_data_flat(data)


def demo_sector():
    """sector - 板块成分股查询"""
    print("\n" + "=" * 50)
    print("sector 板块成分股")
    print("=" * 50)

    # 001004 = 全部A股
    data = c.sector("001004", "2025-05-15", "Ispandas=0")
    if check_error(data, "sector"):
        return
    print(f"  板块成分股数量: {len(data.Codes)}")
    print(f"  前10只: {data.Codes[:10]}")


def demo_tradedates():
    """tradedates - 交易日历"""
    print("\n" + "=" * 50)
    print("tradedates 交易日历")
    print("=" * 50)

    data = c.tradedates("2025-05-01", "2025-05-31")
    if check_error(data, "tradedates"):
        return
    print(f"  2025年5月交易日: {data.Data}")


def demo_getdate():
    """getdate - 获取偏移交易日"""
    print("\n" + "=" * 50)
    print("getdate 偏移交易日")
    print("=" * 50)

    data = c.getdate("20250515", -3, "Market=CNSESH")
    if check_error(data, "getdate"):
        return
    print(f"  2025-05-15 往前3个交易日: {data.Data}")


def demo_edb():
    """edb - 宏观经济指标查询"""
    print("\n" + "=" * 50)
    print("edb 宏观指标")
    print("=" * 50)

    # EMM00087117 = GDP
    data = c.edb("EMM00087117", "IsPublishDate=1,RowIndex=1,Ispandas=0")
    if check_error(data, "edb"):
        return
    for code in data.Codes:
        for j in range(len(data.Dates)):
            print(f"  {code} @ {data.Dates[j]}: ", end="")
            for i in range(len(data.Indicators)):
                print(f"{data.Data[code][i][j]}  ", end="")
            print()


def demo_edbquery():
    """edbquery - 宏观指标ID详情查询"""
    print("\n" + "=" * 50)
    print("edbquery 宏观指标详情")
    print("=" * 50)

    data = c.edbquery("EMM00058124,EMM00087117")
    if check_error(data, "edbquery"):
        return
    for code in data.Codes:
        print(f"  {code}: ", end="")
        for i in range(len(data.Indicators)):
            print(f"{data.Data[code][i][0]}  ", end="")
        print()


def demo_cfn():
    """cfn - 资讯查询"""
    print("\n" + "=" * 50)
    print("cfn 资讯查询")
    print("=" * 50)

    data = c.cfn(
        "300059.SZ,600519.SH",
        "companynews",
        eCfnMode_EndCount,
        "starttime=20250501000000,endtime=20250515000000,count=5"
    )
    if check_error(data, "cfn"):
        return
    for code in data.Data:
        print(f"\n  代码: {code}")
        for item in data.Data[code]:
            print(f"    {item}")


def demo_cfc():
    """cfc - 财务数据查询"""
    print("\n" + "=" * 50)
    print("cfc 财务数据")
    print("=" * 50)

    data = c.cfc("000001.SZ,600000.SH", "CODE,NAME", "FunType=css")
    if check_error(data, "cfc"):
        return
    for indicator in data.Indicators:
        print(f"  {indicator}", end="\t")
    print()
    for key, value in data.Data.items():
        for v in value:
            print(f"  {v}", end="\t")
        print()


def demo_cec():
    """cec - 代码转换"""
    print("\n" + "=" * 50)
    print("cec 代码转换")
    print("=" * 50)

    data = c.cec("000001.SZ,600000.SH", "ReturnType=0")
    if check_error(data, "cec"):
        return
    for indicator in data.Indicators:
        print(f"  {indicator}", end="\t")
    print()
    for key, value in data.Data.items():
        for v in value:
            print(f"  {v}", end="\t")
        print()


def demo_cps():
    """cps - 选股"""
    print("\n" + "=" * 50)
    print("cps 选股")
    print("=" * 50)

    # B_001004 = 全部A股板块
    data = c.cps(
        "B_001004",                                    # 板块
        "s0,OPEN,2025/5/15,1;s1,NAME",                 # 指标
        "[s0]>0",                                       # 过滤条件
        "orderby=rd([s0]),top=max([s0],10)"             # 排序取前10
    )
    if check_error(data, "cps"):
        return
    for item in data.Data:
        print(f"  {item}")


def demo_ctr():
    """ctr - 专题报表"""
    print("\n" + "=" * 50)
    print("ctr 专题报表")
    print("=" * 50)

    data = c.ctr("StockInfo", "", "StartDate=2025-05-01,EndDate=2025-05-15,Ispandas=0")
    if check_error(data, "ctr"):
        return
    for indicator in data.Indicators:
        print(f"  {indicator}", end="\t")
    print()
    for key, value in list(data.Data.items())[:5]:  # 只打印前5行
        for v in value:
            print(f"  {v}", end="\t")
        print()


def demo_datastatistics():
    """datastatistics - 流量统计"""
    print("\n" + "=" * 50)
    print("datastatistics 流量统计")
    print("=" * 50)

    start_date = (datetime.today() - timedelta(days=29)).strftime("%Y-%m-%d")
    end_date = datetime.today().strftime("%Y-%m-%d")

    data = c.datastatistics(
        "",
        "FUNCENAME,SECUTYPE,PERIOD,STARTDATE,ENDDATE,USEDDATA,AVAILABEDATA",
        f"StartDate={start_date},EndDate={end_date},Ispandas=0"
    )
    if check_error(data, "datastatistics"):
        return
    for indicator in data.Indicators:
        print(f"  {indicator}", end="\t")
    print()
    for key, value in data.Data.items():
        for v in value:
            print(f"  {v}", end="\t")
        print()


def demo_tradedatesnum():
    """tradedatesnum - 区间交易日天数"""
    print("\n" + "=" * 50)
    print("tradedatesnum 区间交易日天数")
    print("=" * 50)

    data = c.tradedatesnum("2025-01-01", "2025-05-15")
    if check_error(data, "tradedatesnum"):
        return
    print(f"  2025-01-01 到 2025-05-15 交易日天数: {data.Data}")


def demo_csqsnapshot():
    """csqsnapshot - 行情快照"""
    print("\n" + "=" * 50)
    print("csqsnapshot 行情快照")
    print("=" * 50)

    data = c.csqsnapshot(
        "600000.SH,300059.SZ,000001.SZ",
        "PRECLOSE,OPEN,HIGH,LOW,NOW,AMOUNT",
        "Ispandas=0"
    )
    if check_error(data, "csqsnapshot"):
        return
    for key, value in data.Data.items():
        print(f"  {key}: {value}")


# ============================================================
#  主程序入口
# ============================================================

def main():
    """主函数 - 运行所有示例"""

    # 登录
    login()

    try:
        # 依次调用各个 API 示例
        demo_csd()              # 序列数据（历史日线）
        demo_css()              # 截面数据（最新快照）
        demo_cmc()              # 分钟线
        demo_sector()           # 板块成分股
        demo_tradedates()       # 交易日历
        demo_getdate()          # 偏移交易日
        demo_edb()              # 宏观指标
        demo_edbquery()         # 宏观指标详情
        demo_cfn()              # 资讯查询
        demo_cfc()              # 财务数据
        demo_cec()              # 代码转换
        demo_cps()              # 选股
        demo_ctr()              # 专题报表
        demo_datastatistics()   # 流量统计
        demo_tradedatesnum()    # 区间交易日天数
        demo_csqsnapshot()      # 行情快照
        demo_cses()             # 板块统计

    except Exception as e:
        print(f"发生异常: {e}")
        import traceback
        traceback.print_exc()

    finally:
        logout()


if __name__ == "__main__":
    main()
