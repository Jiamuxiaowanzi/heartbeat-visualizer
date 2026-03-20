import streamlit as st
import time
import datetime
import threading
import queue
import pandas as pd
import numpy as np

# --- 1. 页面配置 ---
st.set_page_config(
    page_title="无人机心跳包监控系统",
    page_icon="📡",
    layout="wide" # 使用宽屏模式，图表更舒展
)

# --- 2. 样式美化 (CSS) ---
# 你可以自定义一些简单的CSS来改变主题色
st.markdown(
    """
    <style>
    .stApp {
        background-color: #f0f2f6; /* 浅灰色背景 */
    }
    .metric-container {
        background-color: white;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        text-align: center;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# --- 3. 初始化数据 ---
if 'data_log' not in st.session_state:
    st.session_state.data_log = []
if 'start_time' not in st.session_state:
    st.session_state.start_time = time.time()
if 'last_seq' not in st.session_state:
    st.session_state.last_seq = 0

data_queue = queue.Queue()

# --- 4. 模拟无人机线程 ---
def drone_simulation():
    seq = 0
    while True:
        seq += 1
        packet = {
            'seq': seq,
            'timestamp': datetime.datetime.now(),
            'latency': np.random.uniform(0.1, 0.5) # 模拟一点延迟数据
        }
        data_queue.put(packet)
        time.sleep(1) # 模拟每秒发送一次

threading.Thread(target=drone_simulation, daemon=True).start()

# --- 5. Streamlit 主界面逻辑 ---
st.title("📡 无人机心跳包监控系统")
st.write("实时监控无人机连接状态与数据序列")

# 创建两列布局用于展示关键指标
col1, col2, col3 = st.columns(3)

metric_placeholder = st.empty() # 用于更新指标
chart_placeholder = st.empty()   # 用于更新图表
status_placeholder = st.empty()  # 用于更新状态栏

# --- 6. 主循环 ---
while True:
    # 检查队列是否有新数据
    if not data_queue.empty():
        packet = data_queue.get()

        # 更新状态
        st.session_state.data_log.append(packet)
        current_time = time.time()

        # --- 计算关键指标 ---
        duration = int(current_time - st.session_state.start_time)
        current_seq = packet['seq']
        # 简单的丢包检测 (如果当前序号比上一次大超过1)
        packet_loss = current_seq - st.session_state.last_seq > 1
        st.session_state.last_seq = current_seq

        # --- 更新指标区域 ---
        with metric_placeholder.container():
            col1, col2, col3 = st.columns(3)
            col1.metric("⏱️ 运行时长", f"{duration} 秒")
            col2.metric("🔢 当前序号", current_seq)
            if packet_loss:
                col3.metric("⚠️ 状态", "信号波动", delta="可能丢包", delta_color="inverse")
            else:
                col3.metric("✅ 状态", "连接正常", delta="稳定", delta_color="normal")

        # --- 更新图表 ---
        # 将日志转换为 DataFrame
        df = pd.DataFrame(st.session_state.data_log)
        # 确保时间是索引或作为X轴
        df['time'] = df['timestamp'].dt.strftime('%H:%M:%S')

        # 使用更美观的折线图配置
        with chart_placeholder.container():
            st.subheader("心跳包序列趋势")
            # 使用 st.line_chart 并指定 X 和 Y 轴
            st.line_chart(df.set_index('time')['seq'], height=400, use_container_width=True)

        # --- 更新状态栏 ---
        with status_placeholder:
            if packet_loss:
                st.warning(f"⚠️ 警告：检测到序号跳跃，可能丢失了数据包 (当前: {current_seq})")
            else:
                st.success(f"✅ 正常：收到心跳包 {current_seq}，延迟 {packet['latency']:.2f}s")

    # 简单的休眠，防止CPU占用过高
    time.sleep(0.1)
