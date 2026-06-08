# -*- coding:utf-8 -*-
"""
EMQuantAPI 指标对照表
从 CHM 指标手册提取的完整指标列表
"""

# ============================================================
#  日行情指标 (CSD/CSS)
# ============================================================
DAILY_INDICATORS = {
    # 基础行情
    "PRECLOSE":         "前收盘价",
    "OPEN":             "开盘价",
    "HIGH":             "最高价",
    "LOW":              "最低价",
    "CLOSE":            "收盘价",
    "AVGPRICE":         "均价",
    "DIFFER":           "涨跌",
    "DIFFERRANGE":      "涨跌幅",
    "TURN":             "换手率",
    "FREETURNOVER":     "换手率(标准.自由流通股本)",
    "VOLUME":           "成交量",
    "AMOUNT":           "成交额",
    "AMPLITUDE":        "振幅",
    "TNUM":             "成交笔数",

    # 复权相关
    "CLOSEB":           "收盘价(不复权)",
    "TAFACTOR":         "复权因子",
    "FRONTTAFACTOR":    "前复权因子(不复权)",

    # 涨跌停
    "ISSURGEDLIMIT":    "是否涨停",
    "ISDECLINELIMIT":   "是否跌停",
    "HLIMITEDAYS":      "连续涨停天数",
    "LLIMITEDDAYS":     "连续跌停天数",
    "MAXUPORDOWN":      "涨跌停状态",

    # 相对发行价
    "RELIPODIFFER":         "相对发行价涨跌",
    "RELIPODIFFERRANGE":    "相对发行价涨跌幅",

    # 资金流向
    "INPVOLUME":        "主动买入成交量",
    "OUTPVOLUME":       "主动卖出成交量",
    "AMOUNTBTIN":       "成交额(包含大宗交易)",
    "VOLUMEBTIN":       "成交量(包含大宗交易)",
    "CCAVOLUME":        "收盘集合竞价成交量",
    "CCAAMOUNT":        "收盘集合竞价成交额",

    # 其他
    "AVGTVOL":          "每笔平均成交手数",
    "PROFITRATIO":      "盈利比率",
    "AVERAGECOST":      "平均成本",
    "NTRADEDAY":        "上市后第N个交易日",
    "AHPREMIUMRATE":    "AH溢价率",
}

# ============================================================
#  区间行情指标
# ============================================================
INTERVAL_INDICATORS = {
    "AVGAMPLITUDEP":    "区间平均振幅",
    "AVGINPVOLUMEP":    "区间平均主动买入量",
    "AVGOUTPVOLUMEP":   "区间平均主动卖出量",
    "AVGPRICEN":        "区间平均价",
    "FALLDAYS":         "区间下跌天数",
    "INPVOLUMEP":       "区间主动买入量",
    "MAXDOWN":          "区间最大回撤",
    "MAXDOWNDAILY":     "区间日最大跌幅",
    "MAXUP":            "区间最大涨幅",
    "MAXUPDAILY":       "区间日最大涨幅",
    "MAXUPMONTH":       "区间月最大涨幅",
    "MAXUPWEEK":        "区间周最大涨幅",
    "MHLIMITED":        "区间涨停次数",
    "MLLIMITED":        "区间跌停次数",
    "OUTPVOLUMEP":      "区间主动卖出量",
    "RISEDAYS":         "区间上涨天数",
}

# ============================================================
#  估值指标
# ============================================================
VALUATION_INDICATORS = {
    "ESTPEFTM":         "预测PE(FY1)",
    "ESTPBFTM":         "预测PB(FY1)",
    "ESTPSFTM":         "预测PS(FY1)",
    "PCFCFO":           "PCF/CFO",
    "PCFNCF":           "PCF/NCF",
    "PEG":              "PEG",
    "PRR":              "价格营收比",
}

# ============================================================
#  股本指标
# ============================================================
SHARE_CAPITAL_INDICATORS = {
    "TOTALSHARE":           "总股本",
    "LIQSHARE":             "流通股本",
    "FREELIQSHARE":         "自由流通股本",
    "TOTALLIQSHARE":        "总流通股本",
    "TOTALRESTRICTEDSHARE": "总限售股本",
    "TOTALASHARE":          "A股总股本",
    "TOTALBSHARE":          "B股总股本",
    "TOTALHSHARE":          "H股总股本",
    "LIQASHARE":            "A股流通股本",
    "LIQBSHARE":            "B股流通股本",
    "LIQHSHARE":            "H股流通股本",
    "RESTRICTEDASHARE":     "A股限售股本",
    "RESTRICTEDBSHARE":     "B股限售股本",
    "RESTRICTEDHSHARE":     "H股限售股本",
    "OTHERSHARES":          "其他股本",
    "NONLIQSHAREBFREFORM":  "股改前非流通股本",
    "LIQAADDEXECUTIVESHARE": "流通A股(加高管持股)",
}

# ============================================================
#  股东指标
# ============================================================
SHAREHOLDER_INDICATORS = {
    # 股东人数
    "HOLDNUM":              "股东人数",
    "HOLDTNUM":             "股东总户数",
    "HOLDAVGNUM":           "平均每户持股数",
    "HOLDAVGPCT":           "平均每户持股比例",
    "HOLDNUMCHGPCT":        "股东人数变化比例",
    "HOLDTNUMCHGPCT":       "股东总户数变化比例",
    "HOLDAVGNUMCHGPCT":     "平均每户持股数变化比例",
    "HOLDAVGPCTCHGPCT":     "平均每户持股比例变化比例",
    "HOLDCHANGEDATE":       "股东人数变动日期",
    "HOLDCHANGENOTICEDATE": "股东人数变动公告日期",
    "HOLDUPDATE":           "股东人数更新日期",
    "HOLDUPALTERDATE":      "股东人数变更日期",

    # 十大股东
    "HOLDNAME":             "股东名称",
    "HOLDSHARETYPE":        "股东股份类型",
    "HOLDAMT":              "股东持股数量",
    "HOLDPCT":              "股东持股比例",
    "HOLDERSEPNAME":        "股东分离名称",
    "HOLDERACCPLEDGE":      "股东质押股份",
    "HOLDERACCFROZEN":      "股东冻结股份",
    "CTLHOLDAMT":           "控股股东持股数量",
    "CTLHOLDPCT":           "控股股东持股比例",
    "HOLDMAJORITY":         "大股东",
    "LARGESTSHAREHOLDERNATURE": "最大股东性质",
    "TRADESHAREHOLDERNATURE":   "交易股东性质",
    "ESOPPURCHASEPRICE":    "员工持股计划购买价格",

    # 十大流通股东
    "HOLDLIQNAME":          "流通股东名称",
    "HOLDLIQSHARETYPE":     "流通股东股份类型",
    "HOLDLIQAMT":           "流通股东持股数量",
    "HOLDLIQPCT":           "流通股东持股比例",
    "HOLDLIQNAMEDIV":       "流通股东名称(分红)",
    "HOLDLIQAMTDIV":        "流通股东持股数量(分红)",
    "HOLDLIQPCTDIV":        "流通股东持股比例(分红)",

    # 十大股东/十大流通股东(排名)
    "TOP10NAME":            "十大股东名称",
    "HOLDTOP10AMT":         "十大股东持股数量",
    "HOLDTOP10PCT":         "十大股东持股比例",
    "HOLDTOP10LIQAMT":      "十大流通股东持股数量",
    "HOLDTOP10LIQPCT":      "十大流通股东持股比例",
    "HOLDTOP10LIQAMTDIV":   "十大流通股东持股数量(分红)",
    "HOLDTOP10LIQPCTDIV":   "十大流通股东持股比例(分红)",

    # 机构持股
    "HOLDINSTNUM":          "机构持股数量",
    "HOLDLIQBYINST":        "机构流通持股",
    "HOLDTOTALBYINST":      "机构总持股",
    "HOLDPCTBYINST":        "机构持股比例",

    # 各类机构持股
    "HOLDLIQBYFUND":        "基金流通持股",
    "HOLDTOTALBYFUND":      "基金总持股",
    "HOLDPCTBYFUND":        "基金持股比例",

    "HOLDLIQBYQFII":        "QFII流通持股",
    "HOLDTOTALBYQFII":      "QFII总持股",
    "HOLDPCTBYQFII":        "QFII持股比例",

    "HOLDLIQBYINSUR":       "保险流通持股",
    "HOLDTOTALBYINSUR":     "保险总持股",
    "HOLDPCTBYINSUR":       "保险持股比例",

    "HOLDLIQBYBANK":        "银行流通持股",
    "HOLDTOTALBYBANK":      "银行总持股",
    "HOLDPCTBYBANK":        "银行持股比例",

    "HOLDLIQBYTRUSTCORP":   "信托公司流通持股",
    "HOLDTOTALBYTRUSTCORP": "信托公司总持股",
    "HOLDPCTBYTRUSTCORP":   "信托公司持股比例",

    "HOLDLIQBYSEC":         "券商流通持股",
    "HOLDTOTALBYBYSEC":     "券商总持股",
    "HOLDPCTBYSEC":         "券商持股比例",

    "HOLDLIQBYSSFUND":      "社保基金流通持股",
    "HOLDTOTALBYSSFUND":    "社保基金总持股",
    "HOLDPCTBYSSFUND":      "社保基金持股比例",

    # 股东增减持
    "HOLDINCREASENAME":     "增持股东名称",
    "HOLDINCREASENUM":      "增持数量",
    "HOLDINCREASERATE":     "增持比例",
    "HOLDINCREASEANNCDATE": "增持公告日期",
    "HOLDINCREASETIMES":    "增持次数",

    "HOLDDECREASENAME":     "减持股东名称",
    "HOLDDECREASENUM":      "减持数量",
    "HOLDDECREASERATE":     "减持比例",
    "HOLDDECREASEANNCDATE": "减持公告日期",
    "HOLDDECREASETIMES":    "减持次数",
}

# ============================================================
#  资金流向指标
# ============================================================
MONEY_FLOW_INDICATORS = {
    "INFLOW":           "资金流入",
    "OUTFLOW":          "资金流出",
    "NETINFLOW":        "资金净流入",
    "INFLOWRATE":       "资金流入率",
    "BIGINFLOW":        "大单资金流入",
    "BIGOUTFLOW":       "大单资金流出",
    "BIGNETINFLOW":     "大单资金净流入",
    "BIGINFLOWRATE":    "大单资金流入率",
    "MIDINFLOW":        "中单资金流入",
    "MIDOUTFLOW":       "中单资金流出",
    "MIDNETINFLOW":     "中单资金净流入",
    "MIDINFLOWRATE":    "中单资金流入率",
    "SMALLINFLOW":      "小单资金流入",
    "SMALLOUTFLOW":     "小单资金流出",
    "SMALLNETINFLOW":   "小单资金净流入",
    "SMALLINFLOWRATE":  "小单资金流入率",
    "SUPERINFLOW":      "超大单资金流入",
    "SUPEROUTFLOW":     "超大单资金流出",
    "SUPERINFLOWRATE":  "超大单资金流入率",
    "NETFLOWINXL":      "超大单净流入",
    "DDX":              "DDX",
    "DDXREDDAYS":       "DDX红盘天数",
}

# ============================================================
#  融资融券指标
# ============================================================
MARGIN_TRADING_INDICATORS = {
    "FINBALANCE":           "融资余额",
    "FINPURCH":             "融资买入",
    "FINPMT":               "融资偿还",
    "SECBALANCE":           "融券余额",
    "SECBALANCEVOL":        "融券余量",
    "SECSOLD":              "融券卖出",
    "SECPMT":               "融券偿还",
    "MARGINBALANCE":        "融资融券余额",
    "MARGINDIFFRENCE":      "融资融券差额",
    "FINBALANCETOLIQMU":    "融资余额占流通市值比",
    "SECBALANCETOLIQMU":    "融券余额占流通市值比",
    "MARKTCAPRATIO":        "市值占比",
    "MAXFINBALANCE":        "最高融资余额",
    "MINFINBALANCE":        "最低融资余额",
    "MAXMARGINBALANCE":     "最高融资融券余额",
    "MINMARGINBALANCE":     "最低融资融券余额",
    "MAXSECBALANCEVOL":     "最高融券余量",
    "MINSECBALANCEVOL":     "最低融券余量",
    "NFINBALANCECHGPCT":    "融资余额变化比例",
    "NSECBALANCECHGPCT":    "融券余额变化比例",
}

# ============================================================
#  财务指标 (常用)
# ============================================================
FINANCIAL_INDICATORS = {
    # 每股指标
    "EPS":              "每股收益",
    "EPSDILUTED":       "稀释每股收益",
    "BPS":              "每股净资产",
    "CFPS":             "每股经营现金流",
    "CAPITALRESERVEPS": "每股资本公积金",
    "UNDISTRIBUTEDPS":  "每股未分配利润",

    # 盈利能力
    "ROE":              "净资产收益率",
    "ROEDILUTED":       "稀释净资产收益率",
    "ROA":              "总资产收益率",
    "GROSSPROFITMARGIN": "毛利率",
    "NETPROFITMARGIN":  "净利率",
    "OPERATEPROFITMARGIN": "营业利润率",

    # 成长能力
    "NETPROFITGROWTHRATE":     "净利润增长率",
    "OPERATEINCOMEGROWTHRATE": "营业收入增长率",
    "TOTALASSETGROWTHRATE":    "总资产增长率",
    "BPSGROWTHRATE":           "每股净资产增长率",

    # 营运能力
    "TOTALASSETTURNOVER":      "总资产周转率",
    "FIXEDASSETTURNOVER":      "固定资产周转率",
    "INVENTORYTURNOVER":       "存货周转率",
    "RECEIVABLETURNOVER":      "应收账款周转率",

    # 偿债能力
    "CURRENTRATIO":            "流动比率",
    "QUICKRATIO":              "速动比率",
    "CASHPATIO":               "现金比率",
    "ASSETLIABRATIO":          "资产负债率",
    "EQUITYMULTIPLIER":        "权益乘数",
}

# ============================================================
#  实时行情指标 (CSQ)
# ============================================================
REALTIME_INDICATORS = {
    "TIME":         "时间",
    "NOW":          "最新价",
    "OPEN":         "开盘价",
    "HIGH":         "最高价",
    "LOW":          "最低价",
    "PRECLOSE":     "前收盘价",
    "VOLUME":       "成交量",
    "AMOUNT":       "成交额",
    "TURN":         "换手率",
    "DIFFER":       "涨跌",
    "DIFFERRANGE":  "涨跌幅",
    "AMPLITUDE":    "振幅",
    "BUY1":         "买一价",
    "BUY1VOL":      "买一量",
    "SELL1":        "卖一价",
    "SELL1VOL":     "卖一量",
}

# ============================================================
#  板块指标 (CSES)
# ============================================================
SECTOR_INDICATORS = {
    "SECTOPREAVG":      "板块开盘价均值",
    "CFOPSAVG":         "板块每股经营现金流均值",
    "MANAEXPAVG":       "板块管理费用均值",
    "SECTORCOUNT":      "板块成分股数量",
}

# ============================================================
#  期货指标
# ============================================================
FUTURES_INDICATORS = {
    # 日行情指标
    "CLOSE":            "收盘价",
    "OPEN":             "开盘价",
    "HIGH":             "最高价",
    "LOW":              "最低价",
    "CLEAR":            "结算价",
    "PRECLEAR":         "前结算价",
    "PRECLOSE":         "前收盘价",
    "AVGPRICE":         "成交均价",
    "DIFFER":           "涨跌",
    "CLOSEDIFFER":      "涨跌(收盘价)",
    "CLEARDIFFER":      "涨跌(结算价)",
    "DIFFERRANGE":      "涨跌幅",
    "CLOSEDIFFERRANGE": "涨跌幅(收盘价)",
    "CLEARDIFFERRANGE": "涨跌幅(结算价)",
    "AMPLITUDE":        "振幅",
    "VOLUME":           "成交量",
    "UNIVOLUME":        "成交量(单边)",
    "AMOUNT":           "成交额",
    "UNIAMOUNT":        "成交额(单边)",
    "OI":               "持仓量",
    "UNIOI":            "持仓量(单边)",
    "OICHG":            "持仓量变化",
    "UNIOICHG":         "持仓量变化(单边)",
    "OIAMOUNT":         "持仓额",
    "SPREAD":           "价差",
    "MAINFORCE":        "主力合约",
    "HIGHLIMIT":        "涨停价",
    "LOWLIMIT":         "跌停价",

    # 周/月/季/年行情指标
    "CLOSEDIFFERW":     "周涨跌",
    "CLOSEDIFFERRANGEW": "周涨跌幅",
    "OIW":              "周持仓量",
    "CLOSEDIFFERM":     "月涨跌",
    "CLOSEDIFFERRANGEM": "月涨跌幅",
    "OIM":              "月持仓量",
    "CLOSEDIFFERQ":     "季涨跌",
    "CLOSEDIFFERRANGEQ": "季涨跌幅",
    "OIQ":              "季持仓量",
    "CLOSEDIFFERY":     "年涨跌",
    "CLOSEDIFFERRANGEY": "年涨跌幅",
    "OIY":              "年持仓量",

    # 区间行情指标
    "CLOSEDIFFERP":     "区间涨跌",
}

# 期货基本资料指标
FUTURES_BASIC_INDICATORS = {
    "SECUNAME":         "合约名称",
    "SECUCODE":         "合约代码",
    "EXCHANGE":         "交易所",
    "PRODUCTCODE":      "品种代码",
    "PRODUCTNAME":      "品种名称",
    "LISTDATE":         "上市日期",
    "DELDATE":          "交割日期",
    "TRADEDUNIT":       "交易单位",
    "PRICEUNIT":        "报价单位",
    "MINCHANGE":        "最小变动价位",
    "DAILYPRICELIMIT":  "每日涨跌停板幅度",
    "MARGINRATE":       "保证金比例",
    "TRADINGMARGIN":    "交易保证金",
    "DELMONTH":         "交割月份",
    "TRADINGTIME":      "交易时间",
    "LASTTRADDATE":     "最后交易日",
    "LASTDELDATE":      "最后交割日",
    "DELGRADE":         "交割品级",
    "DELMETHOD":        "交割方式",
    "LISTEDMARKET":     "挂牌基准价",
}

# 期货会员持仓指标
FUTURES_POSITION_INDICATORS = {
    "MEMBERNAME":       "会员名称",
    "MEMBERCODE":       "会员代码",
    "RANK":             "排名",
    "LONGVOL":          "多头持仓量",
    "LONGCHG":          "多头持仓变化",
    "SHORTVOL":         "空头持仓量",
    "SHORTCHG":         "空头持仓变化",
    "NETVOL":           "净持仓量",
    "LONGAMT":          "多头持仓额",
    "SHORTAMT":         "空头持仓额",
}

# 期货仓单指标
FUTURES_WAREHOUSE_INDICATORS = {
    "WAREHOUSE":        "仓库名称",
    "RECEIPTVOL":       "仓单数量",
    "RECEIPTCHG":       "仓单变化",
    "RECEIPTAMT":       "仓单金额",
}

# ============================================================
#  常用代码后缀说明
# ============================================================
CODE_SUFFIX = {
    ".SH":  "上海证券交易所",
    ".SZ":  "深圳证券交易所",
    ".BJ":  "北京证券交易所",
    ".HK":  "香港交易所",
    ".FX":  "外汇",
}

# 期货交易所代码
FUTURES_EXCHANGE = {
    "CZCE":  "郑州商品交易所 (CZCE)",
    "DCE":   "大连商品交易所 (DCE)",
    "SHFE":  "上海期货交易所 (SHFE)",
    "INE":   "上海国际能源交易中心 (INE)",
    "CFFEX": "中国金融期货交易所 (CFFEX)",
    "GFEX":  "广州期货交易所 (GFEX)",
}

# 常用期货品种代码
FUTURES_PRODUCTS = {
    # 上期所 (SHFE)
    "CU":   "铜",
    "AL":   "铝",
    "ZN":   "锌",
    "PB":   "铅",
    "NI":   "镍",
    "SN":   "锡",
    "AU":   "黄金",
    "AG":   "白银",
    "RB":   "螺纹钢",
    "HC":   "热轧卷板",
    "SS":   "不锈钢",
    "BU":   "沥青",
    "RU":   "天然橡胶",
    "FU":   "燃料油",
    "SP":   "纸浆",
    "NR":   "20号胶",
    "LU":   "低硫燃料油",
    "BC":   "国际铜",

    # 大商所 (DCE)
    "M":    "豆粕",
    "Y":    "豆油",
    "A":    "豆一",
    "B":    "豆二",
    "P":    "棕榈油",
    "C":    "玉米",
    "CS":   "玉米淀粉",
    "JD":   "鸡蛋",
    "L":    "塑料",
    "V":    "PVC",
    "PP":   "聚丙烯",
    "EB":   "苯乙烯",
    "EG":   "乙二醇",
    "PG":   "液化石油气",
    "J":    "焦炭",
    "JM":   "焦煤",
    "I":    "铁矿石",
    "FB":   "纤维板",
    "BB":   "胶合板",
    "RR":   "粳米",
    "LH":   "生猪",

    # 郑商所 (CZCE)
    "SR":   "白糖",
    "CF":   "棉花",
    "CY":   "棉纱",
    "ZC":   "动力煤",
    "FG":   "玻璃",
    "TA":   "PTA",
    "MA":   "甲醇",
    "OI":   "菜油",
    "RM":   "菜粕",
    "RS":   "菜籽",
    "AP":   "苹果",
    "CJ":   "红枣",
    "UR":   "尿素",
    "SA":   "纯碱",
    "PF":   "涤纶短纤",
    "PK":   "花生",

    # 中金所 (CFFEX)
    "IF":   "沪深300股指",
    "IC":   "中证500股指",
    "IH":   "上证50股指",
    "IM":   "中证1000股指",
    "T":    "10年期国债",
    "TF":   "5年期国债",
    "TS":   "2年期国债",

    # 能源中心 (INE)
    "SC":   "原油",

    # 广期所 (GFEX)
    "SI":   "工业硅",
    "LC":   "碳酸锂",
}


def print_indicator_table(category: str, indicators: dict):
    """打印指标对照表"""
    print(f"\n{'='*60}")
    print(f"  {category}")
    print(f"{'='*60}")
    print(f"{'指标代码':<25} {'说明'}")
    print(f"{'-'*60}")
    for code, desc in indicators.items():
        print(f"{code:<25} {desc}")


if __name__ == "__main__":
    print_indicator_table("股票日行情指标", DAILY_INDICATORS)
    print_indicator_table("区间行情指标", INTERVAL_INDICATORS)
    print_indicator_table("估值指标", VALUATION_INDICATORS)
    print_indicator_table("股本指标", SHARE_CAPITAL_INDICATORS)
    print_indicator_table("股东指标", SHAREHOLDER_INDICATORS)
    print_indicator_table("资金流向指标", MONEY_FLOW_INDICATORS)
    print_indicator_table("融资融券指标", MARGIN_TRADING_INDICATORS)
    print_indicator_table("财务指标", FINANCIAL_INDICATORS)
    print_indicator_table("实时行情指标", REALTIME_INDICATORS)
    print_indicator_table("板块指标", SECTOR_INDICATORS)
    print_indicator_table("期货行情指标", FUTURES_INDICATORS)
    print_indicator_table("期货基本资料", FUTURES_BASIC_INDICATORS)
    print_indicator_table("期货会员持仓", FUTURES_POSITION_INDICATORS)
    print_indicator_table("期货仓单", FUTURES_WAREHOUSE_INDICATORS)
    print_indicator_table("期货交易所", FUTURES_EXCHANGE)
    print_indicator_table("期货品种代码", FUTURES_PRODUCTS)
