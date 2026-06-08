# High-Vol Asset Market Monitor

**高波动资产市场数据分析与状态监控框架**

> 当前阶段：Phase 1 — 数据底座 + 基础指标 + 规则评分 + 每日报告

---

## 项目定位

本项目**不是交易策略系统**，不是预测系统，更不是自动买卖系统。

当前目标：建立一个稳定、可扩展、可复用的市场数据分析底座，用来每天分析大宗商品、股市、期权波动率等高波动资产的市场状态，训练跨资产金融 sense。

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
pip install -e .  # 可选：以开发模式安装
```

### 2. 生成 Mock 数据

```bash
python examples/01_generate_mock_data.py
```

这会在 `data/raw/` 下生成 `mock_market_data.parquet`，包含 30+ 资产、7 年日频数据。

### 3. 运行每日分析

```bash
python examples/02_run_daily_analysis.py
python examples/02_run_daily_analysis.py --date 2024-06-15
```

输出四个核心评分（Risk Appetite / Commodity Cycle / Equity Sentiment / Volatility Stress）及关键指标。

### 4. 生成每日报告

```bash
python examples/03_generate_daily_report.py
python examples/03_generate_daily_report.py --date 2024-06-15
```

生成 `data/reports/daily_market_report_YYYYMMDD.md`。

---

## 项目结构

```
high_vol_market_monitor/
├── config/                     # YAML 配置
│   ├── asset_universe.yaml     # 资产池定义
│   ├── indicator_config.yaml   # 指标参数
│   ├── report_config.yaml      # 报告配置
│   └── data_source_config.yaml # 数据源配置
│
├── src/market_monitor/
│   ├── data/                   # 数据层
│   │   ├── base_provider.py    # 数据接口抽象类
│   │   ├── mock_provider.py    # 模拟数据生成器
│   │   ├── csv_provider.py     # CSV 数据源
│   │   ├── data_schema.py      # 标准数据 Schema
│   │   ├── data_validator.py   # 数据质量验证
│   │   └── data_storage.py     # Parquet 持久化
│   │
│   ├── universe/               # 资产池管理
│   │   ├── asset_universe.py   # 从 YAML 加载资产池
│   │   ├── asset_classifier.py # 资产分类工具
│   │   └── sector_mapping.py   # 板块聚合
│   │
│   ├── indicators/             # 指标计算
│   │   ├── returns.py          # 收益率指标
│   │   ├── volatility.py       # 波动率指标
│   │   ├── trend.py            # 趋势/动量指标
│   │   ├── correlation.py      # 跨资产相关性
│   │   ├── commodity.py        # 商品专属指标
│   │   ├── equity.py           # 股市专属指标
│   │   ├── options.py          # 期权/波动率指标
│   │   └── registry.py         # 指标计算入口
│   │
│   ├── scoring/                # 市场状态评分
│   │   ├── risk_appetite.py    # 风险偏好评分
│   │   ├── commodity_cycle.py  # 商品周期评分
│   │   ├── equity_sentiment.py # 股市情绪评分
│   │   └── volatility_stress.py# 波动率压力评分
│   │
│   ├── analysis/               # 分析层
│   │   └── market_snapshot.py  # 单日快照 + 评分调度
│   │
│   ├── reports/                # 报告生成
│   │   ├── daily_report.py     # 每日报告主逻辑
│   │   ├── markdown_report.py  # Markdown 格式化
│   │   └── templates/          # 报告模板
│   │
│   └── utils/                  # 工具模块
│       ├── config_loader.py    # YAML 配置加载
│       ├── logger.py           # 日志配置
│       ├── calendar.py         # 交易日历
│       └── typing.py           # 类型定义
│
├── examples/                   # 示例脚本
├── notebooks/                  # Jupyter notebooks
├── tests/                      # 单元测试
└── data/                       # 数据目录
    ├── raw/                    # 原始数据
    ├── processed/              # 处理后数据
    ├── indicators/             # 指标结果
    ├── reports/                # 报告输出
    └── figures/                # 图表
```

---

## 核心评分体系

每个评分输出范围：`-2, -1, 0, +1, +2`

| 评分 | 含义 |
|---:|---|
| -2 | 极度负面 |
| -1 | 偏负面 |
| 0 | 中性 |
| +1 | 偏正面 |
| +2 | 极度正面 |

### 评分模块

| 模块 | 说明 |
|---|---|
| **Risk Appetite** | 综合股市、VIX、黄金、美元、商品判断风险偏好 |
| **Commodity Cycle** | 综合原油、铜、铁矿、黑色、农产品、商品广度判断商品周期 |
| **Equity Sentiment** | 综合 A 股、港股、美股、成交量判断股市情绪 |
| **Volatility Stress** | 综合 VIX、期权 IV、已实现波动率判断波动率压力 |

---

## 数据接口

所有数据源实现统一接口 `MarketDataProvider`：

```python
class MarketDataProvider(ABC):
    def get_daily_bars(self, assets, start_date, end_date) -> pd.DataFrame
    def get_latest_snapshot(self, assets) -> pd.DataFrame
    def get_metadata(self) -> list[AssetMeta]
```

当前已实现：
- `MockProvider` — 模拟数据（含市场状态切换）
- `CSVProvider` — 从 CSV 文件读取

预留接口：
- `EmQuantProvider` — 东方财富 Choice
- `WindProvider` — 万得
- `IFindProvider` — 同花顺

---

## 后续路线图

### Phase 2（扩展）
- Gold Logic Classifier / Oil Logic Classifier
- Cross-Asset Consistency Score
- 异动资产检测
- 跨资产相关性分析
- Streamlit Dashboard

### Phase 3（真实数据）
- CSVProvider 接入真实数据
- EmQuantProvider / WindProvider 接口
- 期权 IV 数据结构（Skew, IV Rank, Put-Call Ratio）
- 商品期限结构接口
- HMM / PCA 市场状态识别

---

## 许可

Internal use only.
