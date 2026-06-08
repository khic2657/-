# EMQuantAPI Python接口 - 宏观数据函数文档

> 来源：EMQuantAPI_Python.pdf  
> 文档版本：V2.6.1.0  
> 更新时间：2025-10-30

---

## 目录

1. [宏观数据函数 edb()](#1-宏观数据函数-edb)
2. [宏观指标查询函数 edbquery()](#2-宏观指标查询函数-edbquery)
3. [函数常量代码](#3-函数常量代码)
4. [EmQuantData 返回结构体](#4-emquantdata-返回结构体)

---

## 1. 宏观数据函数 edb()

### 函数定义

```python
data = c.edb(edbids, options)
```

### 功能说明

获取宏观指标数据

### 输入参数

| 参数名 | 简称 | 类型 | 描述 |
|--------|------|------|------|
| edbids | 宏观指标id | 字符串 | 支持多代码输入，最多不超过100个，以半角逗号分隔。宏观指标列表见量化接口官网-命令生成-宏观数据 |
| options | 可选参数 | 字符串 | 附加参数，可填""，可填附加字段，见下表 |

### Options 可选参数列表

| 参数名 | 中文名称 | 取值范围 | 说明 |
|--------|----------|----------|------|
| Ispandas | 是否输出pandas格式 | 0, 1 | 0=非pandas格式（默认），1=pandas格式。需要安装pandas包 |
| RowIndex | pandas索引 | 1, 2 | 1=宏观指标ID，2=日期。缺省值：0 |
| StartDate | 起始日期 | 日期格式 | 支持：YYYYMMDD, YYYY/MM/DD, YYYY/M/D, YYYY-MM-DD, YYYY-M-D。若StartDate不传，从第一条数据开始返回 |
| EndDate | 截止日期 | 日期格式 | 同上。若EndDate不传，返回至最新一条数据；若都不传则输出全部数据 |
| IsLatest | 最新一条数据 | 0, 1 | 0=选定日期范围内数据（默认），1=最新一条数据 |
| IsPublishDate | 请求指标真实发布日期 | 0, 1 | 0=不请求publishdate（默认），1=请求publishdate。备注：只有部分EDB指标有发布日期 |
| FixDate | 调整返回日期 | 0, 1 | 0=按原始日期返回，不进行调整（默认）；1=调整返回的日期为每个周期对应的最后一个自然日，如年频指标则返回每年的12月31日 |
| RECVtimeout | 超时时间设置 | 正整数 | 单位秒，如设置60代表60秒 |

### 返回类型

`class EmQuantData` 结构体

### Python 3.x 示例代码

```python
# 基本调用示例
data = c.edb("EMM00087117", "IsPublishDate=1,RowIndex=1,Ispandas=1")

if not isinstance(data, c.EmQuantData):
    print(data)
else:
    if data.ErrorCode != 0:
        print("request edb Error, ", data.ErrorMsg)
    else:
        print("edbid date ", end="")
        for ind in data.Indicators:
            print(ind, end=" ")
        print("")
        for code in data.Codes:
            for j in range(0, len(data.Dates)):
                print(code, " ", data.Dates[j], end=" ")
                for i in range(0, len(data.Indicators)):
                    print(data.Data[code][i][j], end=" ")
                print("")
```

### 多指标查询示例

```python
# 同时查询多个宏观指标（最多100个）
data = c.edb("EMM00058124,EMM00087117,EMG00147350", "StartDate=2020-01-01,EndDate=2024-12-31,Ispandas=1")
```

---

## 2. 宏观指标查询函数 edbquery()

### 函数定义

```python
data = c.edbquery(edbids, indicators="", options="")
```

### 功能说明

获取宏观指标id详情信息

### 输入参数

| 参数名 | 简称 | 类型 | 描述 |
|--------|------|------|------|
| edbids | 宏观指标id | 字符串 | 支持多代码输入，最多不超过100个，以半角逗号分隔 |
| indicators | 详情字段简称 | 字符串 | 支持多字段输入，以半角逗号分隔，传空或匹配不到时则输出全部字段 |
| options | 可选参数 | 字符串 | 可填NULL，可填附加字段 |

### Indicators 支持字段列表

| 字段简称 | 中文简称 | 备注 |
|----------|----------|------|
| ID | 指标ID | |
| Name | 指标名称 | |
| Unit | 单位 | |
| Source | 来源 | |
| Region | 国家/地区 | |
| Frequency | 日期频率 | 1=日, 2=周, 3=旬, 4=半月, 5=月, 6=季, 7=半年, 8=年, 9=不定期 |
| Startdate | 起始日期 | |
| Enddate | 截止日期 | |
| Updatetime | 更新时间 | |

### Python 3.x 示例代码

```python
# 查询宏观指标详情
data = c.edbquery("EMM00058124,EMM00087117,EMG00147350")

if data.ErrorCode != 0:
    print("request edbquery Error, ", data.ErrorMsg)
else:
    print("edbid ", end="")
    for ind in data.Indicators:
        print(ind, end=" ")
    print("")
    for code in data.Codes:
        for j in range(0, len(data.Dates)):
            print(code, " ", end=" ")
            for i in range(0, len(data.Indicators)):
                print(data.Data[code][j], end=" ")
            print("")
```

### 指定字段查询示例

```python
# 只查询指标名称和单位
data = c.edbquery("EMM00087117", indicators="Name,Unit")
```

---

## 3. 函数常量代码

| 函数 | 常量代码 |
|------|----------|
| 宏观数据函数 | EM_EDB |
| 宏观查询函数 | EM_EDBQUERY |

---

## 4. EmQuantData 返回结构体

```python
class EmQuantData:
    def __init__(self):
        self.ErrorCode = 0        # 错误码
        self.ErrorMsg = 'success' # 错误信息
        self.Codes = list()       # 东财代码
        self.Indicators = list()  # 指标简称
        self.Dates = list()       # 日期序列
        self.RequestID = 0        # 请求ID
        self.SerialID = 0         # 返回的订阅号
        self.Data = dict()        # 数据结果
```

---

## 5. 完整使用示例

```python
# -*- coding: utf-8 -*-
from EmQuantAPI import *

# 登录（假设已激活）
c = EmQuantAPI()
c.start()

# ========== 示例1：获取宏观数据 ==========
# 获取GDP数据（假设EMM00087117是GDP指标代码）
data = c.edb("EMM00087117", "StartDate=2020-01-01,EndDate=2024-12-31,Ispandas=1")

if data.ErrorCode == 0:
    print("数据获取成功")
    # 处理数据...
else:
    print(f"错误：{data.ErrorMsg}")

# ========== 示例2：查询指标详情 ==========
data = c.edbquery("EMM00087117")

if data.ErrorCode == 0:
    print("指标详情：")
    for code in data.Codes:
        for i, indicator in enumerate(data.Indicators):
            print(f"{indicator}: {data.Data[code][i]}")

# 退出
c.stop()
```

---

## 6. 注意事项

1. **宏观指标ID查询**：宏观指标ID列表可以在量化接口官网（https://quantapi.eastmoney.com）的"命令生成-宏观数据"中查询

2. **多代码限制**：单次查询最多支持100个指标代码

3. **pandas格式**：使用`Ispandas=1`需要提前安装pandas包

4. **日期格式**：支持多种日期格式，如YYYYMMDD、YYYY/MM/DD、YYYY-MM-DD等

5. **频率说明**：不同指标有不同的数据频率（日、周、月、季、年等）

---

## 7. 相关函数索引

| 函数名 | 功能 | 页码 |
|--------|------|------|
| edb() | 获取宏观指标数据 | 第17页 |
| edbquery() | 获取宏观指标详情 | 第32页 |

---

*文档生成时间：2026-06-01*
