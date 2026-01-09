#streamlit run stock_v2.py
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
import pandas as pd
import os
import ssl

# 1. 环境配置：解决部分网络环境下 SSL 验证失败的问题
if (not os.environ.get('PYTHONHTTPSVERIFY', '') and 
    getattr(ssl, '_create_unverified_context', None)):
    ssl._create_default_https_context = ssl._create_unverified_context

st.set_page_config(page_title="全球股票智能查询系统", layout="wide")

# --- 数据获取函数 ---
@st.cache_data(ttl=300)
def get_stock_data(symbol, period="6mo"):
    """获取股票历史行情"""
    try:
        stock = yf.Ticker(symbol)
        df = stock.history(period=period)
        return df
    except Exception as e:
        return None

def plot_candlestick(df, title):
    """使用 Plotly 绘制交互式 K 线图"""
    fig = go.Figure(data=[
        go.Candlestick(
            x=df.index,
            open=df['Open'],
            high=df['High'],
            low=df['Low'],
            close=df['Close'],
            name="K线"
        )
    ])
    
    # 添加成交量 (对应右侧 Y 轴)
    fig.add_trace(go.Bar(
        x=df.index, y=df['Volume'], name="成交量",
        yaxis="y2", opacity=0.3, marker_color='gray'
    ))
    
    # 添加均线指标
    if len(df) >= 5:
        df['MA5'] = df['Close'].rolling(5).mean()
        fig.add_trace(go.Scatter(x=df.index, y=df['MA5'], name="MA5", line=dict(width=1.5)))
    if len(df) >= 20:
        df['MA20'] = df['Close'].rolling(20).mean()
        fig.add_trace(go.Scatter(x=df.index, y=df['MA20'], name="MA20", line=dict(width=1.5)))
    
    fig.update_layout(
        title=title,
        yaxis_title="价格",
        yaxis2=dict(title="成交量", overlaying="y", side="right", showgrid=False),
        xaxis_rangeslider_visible=False,
        height=650,
        template="plotly_white",
        hovermode="x unified"
    )
    return fig

# --- 主界面布局 ---
st.title("📈 全球股票智能查询系统")
st.markdown("输入**中文公司名**、**拼音**或**股票代码**，即可查询全球行情数据。")

# 侧边栏搜索逻辑
with st.sidebar:
    st.header("🔍 实时搜索")
    
    # 动态搜索输入框
    user_input = st.text_input("搜索公司 (例如: 腾讯, 贵州茅台, NVDA)", placeholder="请输入关键词...")
    
    symbol = None
    display_name = ""

    if user_input:
        with st.spinner("正在搜索全球市场..."):
            try:
                # 核心：实时调用 yfinance 搜索接口
                search_obj = yf.Search(user_input, max_results=8)
                quotes = search_obj.quotes
                
                if quotes:
                    # 构造下拉列表选项
                    search_options = {}
                    for q in quotes:
                        s = q.get('symbol')
                        n = q.get('shortname') or q.get('longname') or "未知公司"
                        exch = q.get('exchDisp', '未知交易所')
                        label = f"{n} ({s}) - {exch}"
                        search_options[label] = s
                    
                    selected_label = st.selectbox("搜索结果（请选择一项）:", options=list(search_options.keys()))
                    symbol = search_options[selected_label]
                    display_name = selected_label
                else:
                    st.error("未找到相关股票，请尝试输入更准确的名称。")
            except Exception as e:
                st.error(f"搜索接口异常: {e}")

    st.divider()
    
    # 周期选择
    period = st.select_slider(
        "选择时间跨度",
        options=["1mo", "3mo", "6mo", "1y", "2y", "5y", "max"],
        value="6mo"
    )
    
    query_btn = st.button("🚀 生成深度行情图", type="primary", use_container_width=True)

# --- 主展示区 ---
if query_btn and symbol:
    with st.spinner(f"正在分析 {symbol} 的数据..."):
        df = get_stock_data(symbol, period)
        
        if df is not None and not df.empty:
            # 1. 关键指标卡片
            latest = df.iloc[-1]
            prev = df.iloc[-2] if len(df) > 1 else latest
            price_change = latest['Close'] - prev['Close']
            pct_change = (price_change / prev['Close']) * 100
            
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("现价", f"{latest['Close']:.2f}", f"{price_change:.2f} ({pct_change:.2f}%)")
            c2.metric("当日最高", f"{latest['High']:.2f}")
            c3.metric("当日最低", f"{latest['Low']:.2f}")
            c4.metric("成交量", f"{int(latest['Volume']):,}")

            # 2. 绘制 K 线
            st.plotly_chart(plot_candlestick(df, f"{display_name} - {period.upper()} 行情图"), use_container_width=True)
            
            # 3. 数据详情
            with st.expander("查看历史数据明细"):
                st.dataframe(df.sort_index(ascending=False), use_container_width=True)
        else:
            st.error("抱歉，无法提取该标的的详细数据，请尝试其他股票。")
elif not symbol:
    st.info("💡 请在左侧搜索栏输入公司名称或代码并点击按钮开始。")

st.caption("数据来源：Yahoo Finance | 请注意：投资有风险，数据仅供参考。")