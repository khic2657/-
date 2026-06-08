/* ═══════════════════════════════════════════════════════════════════════
   High-Vol Market Monitor — ECharts Chart Factories
   ═══════════════════════════════════════════════════════════════════════ */

/**
 * Create a gauge chart for a single score dimension.
 * @param {string} domId - DOM element ID
 * @param {number} value - Score value (-2 to +2)
 * @param {string} name  - Dimension name
 * @returns {echarts.ECharts}
 */
function createGaugeChart(domId, value, name) {
    const dom = document.getElementById(domId);
    if (!dom) return null;
    const chart = echarts.init(dom);

    const color = scoreToColor(value);

    chart.setOption({
        series: [{
            type: 'gauge',
            min: -2,
            max: 2,
            startAngle: 200,
            endAngle: -20,
            radius: '90%',
            axisLine: {
                lineStyle: {
                    width: 18,
                    color: [
                        [0.25, '#f85149'],
                        [0.5, '#da3633'],
                        [0.5, '#8b949e'],
                        [0.75, '#238636'],
                        [1, '#3fb950'],
                    ],
                },
            },
            pointer: {
                icon: 'path://M12.8,0.7l12,40.1H0.7L12.8,0.7z',
                length: '55%',
                width: 8,
                offsetCenter: [0, '-10%'],
                itemStyle: { color: 'auto' },
            },
            axisTick: {
                length: 6,
                lineStyle: { color: 'auto', width: 1 },
            },
            splitLine: {
                length: 12,
                lineStyle: { color: 'auto', width: 2 },
            },
            axisLabel: {
                color: '#8b949e',
                fontSize: 11,
                distance: -40,
                formatter: function (val) {
                    if (val === -2) return '-2';
                    if (val === -1) return '-1';
                    if (val === 0) return '0';
                    if (val === 1) return '+1';
                    if (val === 2) return '+2';
                    return '';
                },
            },
            detail: {
                valueAnimation: true,
                formatter: '{value}',
                fontSize: 36,
                fontWeight: 800,
                color: color,
                offsetCenter: [0, '30%'],
            },
            title: {
                offsetCenter: [0, '60%'],
                fontSize: 12,
                color: '#8b949e',
            },
            data: [{ value: value, name: name }],
        }],
    });

    return chart;
}

/**
 * Create an interactive heatmap (treemap) for asset returns.
 * @param {string} domId - DOM element ID
 * @param {Array} heatmapData - Array of {sector, entries: [{name, ret, ret_str}]}
 * @returns {echarts.ECharts}
 */
function createHeatmapChart(domId, heatmapData) {
    const dom = document.getElementById(domId);
    if (!dom) return null;
    const chart = echarts.init(dom);

    const data = heatmapData.map(group => ({
        name: group.sector,
        children: group.entries.map(e => ({
            name: e.name,
            value: Math.max(Math.abs(e.ret) * 10000, 1),  // Scale for visibility
            ret: e.ret,
            retStr: e.ret_str,
            itemStyle: {
                color: retToColor(e.ret),
                borderColor: '#0f1117',
                borderWidth: 2,
            },
        })),
    }));

    chart.setOption({
        tooltip: {
            formatter: function (info) {
                if (info.data && info.data.retStr) {
                    return `<strong>${info.name}</strong><br/>收益: ${info.data.retStr}`;
                }
                return info.name;
            },
        },
        series: [{
            type: 'treemap',
            data: data,
            roam: false,
            nodeClick: false,
            breadcrumb: { show: false },
            label: {
                show: true,
                formatter: function (params) {
                    if (params.data && params.data.retStr) {
                        return `${params.name}\n${params.data.retStr}`;
                    }
                    return params.name;
                },
                fontSize: 12,
                color: '#fff',
            },
            itemStyle: {
                borderColor: '#0f1117',
                borderWidth: 2,
                gapWidth: 2,
            },
            levels: [
                {
                    itemStyle: {
                        borderColor: '#30363d',
                        borderWidth: 3,
                        gapWidth: 3,
                    },
                    upperLabel: {
                        show: true,
                        height: 24,
                        fontSize: 13,
                        fontWeight: 600,
                        color: '#8b949e',
                        backgroundColor: 'transparent',
                    },
                },
            ],
        }],
    });

    return chart;
}

/**
 * Create a score trend line chart.
 * @param {string} domId - DOM element ID
 * @param {Object} scoreData - {dates, risk_appetite, commodity_cycle, equity_sentiment, volatility_stress}
 * @param {number} [startPct=70] - Initial start percentage for dataZoom
 * @returns {echarts.ECharts}
 */
function createScoreTrendChart(domId, scoreData, startPct) {
    const dom = document.getElementById(domId);
    if (!dom) return null;
    const chart = echarts.init(dom);

    const series = [
        { name: 'Risk Appetite', key: 'risk_appetite', color: '#58a6ff' },
        { name: 'Commodity Cycle', key: 'commodity_cycle', color: '#d29922' },
        { name: 'Equity Sentiment', key: 'equity_sentiment', color: '#3fb950' },
        { name: 'Volatility Stress', key: 'volatility_stress', color: '#f85149' },
    ];

    chart.setOption({
        ...DARK_THEME,
        tooltip: {
            ...DARK_THEME.tooltip,
            trigger: 'axis',
        },
        legend: {
            data: series.map(s => s.name),
            textStyle: { color: '#8b949e' },
            top: 0,
        },
        grid: { left: 50, right: 30, top: 40, bottom: 60 },
        xAxis: {
            type: 'category',
            data: scoreData.dates,
            axisLabel: { color: '#8b949e', fontSize: 11 },
            axisLine: { lineStyle: { color: '#30363d' } },
        },
        yAxis: {
            type: 'value',
            min: -2,
            max: 2,
            interval: 1,
            axisLabel: { color: '#8b949e' },
            splitLine: { lineStyle: { color: '#21262d' } },
        },
        dataZoom: [{
            type: 'slider',
            start: startPct || 70,
            end: 100,
            borderColor: '#30363d',
            backgroundColor: '#0d1117',
            fillerColor: 'rgba(88,166,255,0.1)',
            handleStyle: { color: '#58a6ff' },
            textStyle: { color: '#8b949e' },
        }],
        series: series.map(s => ({
            name: s.name,
            type: 'line',
            data: scoreData[s.key],
            color: s.color,
            symbol: 'circle',
            symbolSize: 6,
            lineStyle: { width: 2 },
            itemStyle: {
                color: function (params) {
                    return scoreToColor(params.value);
                },
            },
        })),
    });

    return chart;
}

/**
 * Create a candlestick chart with volume bars.
 * @param {string} domId - DOM element ID
 * @param {Object} ohlcData - {dates, open, high, low, close, volume}
 * @returns {echarts.ECharts}
 */
function createCandlestickChart(domId, ohlcData) {
    const dom = document.getElementById(domId);
    if (!dom) return null;
    const chart = echarts.init(dom);

    // Prepare OHLC data as [open, close, low, high]
    const candleData = ohlcData.dates.map((_, i) => [
        ohlcData.open[i],
        ohlcData.close[i],
        ohlcData.low[i],
        ohlcData.high[i],
    ]);

    chart.setOption({
        ...DARK_THEME,
        tooltip: {
            ...DARK_THEME.tooltip,
            trigger: 'axis',
            axisPointer: { type: 'cross' },
        },
        legend: {
            data: ['K线', '成交量'],
            textStyle: { color: '#8b949e' },
            top: 0,
        },
        grid: [
            { left: 60, right: 30, top: 40, bottom: '30%' },
            { left: 60, right: 30, top: '75%', bottom: 30 },
        ],
        xAxis: [
            {
                type: 'category',
                data: ohlcData.dates,
                axisLabel: { show: false },
                axisLine: { lineStyle: { color: '#30363d' } },
                gridIndex: 0,
            },
            {
                type: 'category',
                data: ohlcData.dates,
                axisLabel: { color: '#8b949e', fontSize: 11 },
                axisLine: { lineStyle: { color: '#30363d' } },
                gridIndex: 1,
            },
        ],
        yAxis: [
            {
                scale: true,
                axisLabel: { color: '#8b949e' },
                splitLine: { lineStyle: { color: '#21262d' } },
                gridIndex: 0,
            },
            {
                scale: true,
                axisLabel: { color: '#8b949e', fontSize: 10 },
                splitLine: { show: false },
                gridIndex: 1,
            },
        ],
        dataZoom: [
            { type: 'inside', xAxisIndex: [0, 1], start: 60, end: 100 },
            {
                type: 'slider',
                xAxisIndex: [0, 1],
                start: 60,
                end: 100,
                bottom: 5,
                height: 20,
                borderColor: '#30363d',
                backgroundColor: '#0d1117',
                fillerColor: 'rgba(88,166,255,0.1)',
                handleStyle: { color: '#58a6ff' },
                textStyle: { color: '#8b949e' },
            },
        ],
        series: [
            {
                name: 'K线',
                type: 'candlestick',
                data: candleData,
                xAxisIndex: 0,
                yAxisIndex: 0,
                itemStyle: {
                    color: '#3fb950',       // up body
                    color0: '#f85149',      // down body
                    borderColor: '#3fb950', // up border
                    borderColor0: '#f85149',// down border
                },
            },
            {
                name: '成交量',
                type: 'bar',
                data: ohlcData.volume,
                xAxisIndex: 1,
                yAxisIndex: 1,
                itemStyle: {
                    color: function (params) {
                        const idx = params.dataIndex;
                        if (ohlcData.close[idx] >= ohlcData.open[idx]) {
                            return 'rgba(63,185,80,0.5)';
                        }
                        return 'rgba(248,81,73,0.5)';
                    },
                },
            },
        ],
    });

    return chart;
}

/**
 * Create a horizontal bar chart for sector performance.
 * @param {string} domId - DOM element ID
 * @param {Array} sectorData - Array of {sector, avg_return, avg_return_str}
 * @returns {echarts.ECharts}
 */
function createSectorBarChart(domId, sectorData) {
    const dom = document.getElementById(domId);
    if (!dom) return null;
    const chart = echarts.init(dom);

    const sectors = sectorData.map(s => s.sector);
    const returns = sectorData.map(s => (s.avg_return * 100).toFixed(2));
    const colors = sectorData.map(s => retToColor(s.avg_return));

    chart.setOption({
        ...DARK_THEME,
        tooltip: {
            ...DARK_THEME.tooltip,
            trigger: 'axis',
            axisPointer: { type: 'shadow' },
            formatter: function (params) {
                const p = params[0];
                return `<strong>${p.name}</strong><br/>平均收益: ${sectorData[p.dataIndex].avg_return_str}`;
            },
        },
        grid: { left: 80, right: 40, top: 10, bottom: 20 },
        xAxis: {
            type: 'value',
            axisLabel: {
                color: '#8b949e',
                formatter: '{value}%',
            },
            splitLine: { lineStyle: { color: '#21262d' } },
        },
        yAxis: {
            type: 'category',
            data: sectors,
            axisLabel: { color: '#c9d1d9', fontSize: 12 },
            axisLine: { lineStyle: { color: '#30363d' } },
        },
        series: [{
            type: 'bar',
            data: returns.map((v, i) => ({
                value: parseFloat(v),
                itemStyle: { color: colors[i] },
            })),
            barWidth: '60%',
            label: {
                show: true,
                position: 'right',
                formatter: function (params) {
                    return (params.value >= 0 ? '+' : '') + params.value.toFixed(2) + '%';
                },
                color: '#8b949e',
                fontSize: 11,
            },
        }],
    });

    return chart;
}
