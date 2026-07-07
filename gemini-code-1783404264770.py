import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

if 'orders' not in st.session_state:
    st.session_state.orders = []

st.set_page_config(page_title="Die 出貨動態排程系統", layout="wide")
st.title("📦 Die 每日出貨動態降級排程 App")

# --- 側邊欄：新增訂單 ---
st.sidebar.header("📥 新增出貨訂單")
customer = st.sidebar.text_input("客戶名稱", value="Edward").strip()
quantity = st.sidebar.number_input("需求數量 (Die)", min_value=1, value=15, step=1)

if st.sidebar.button("提交訂單"):
    st.session_state.orders.append({
        "客戶": customer,
        "原始數量": quantity,
        "下單時間": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    st.sidebar.success(f"✅ {customer} 的原始訂單已接收！")

# --- 主畫面：動態拆單與排程邏輯 ---
st.header("🗓️ 今日出貨排程規劃 (動態降級機制)")

st.info("💡 **當前最新排程規則：**\n"
        "1. 每日總出貨上限：**50 顆**\n"
        "2. **特權額度：** Edward 前 **9 顆**享有 12h 優先權；Alice 前 **12 顆**享有 18h 優先權。\n"
        "3. **動態降級：** 超過特權額度的顆數，**自動轉為 24h 出貨**，與一般人依下單時間排隊爭奪每日 50 顆的總額度。")

if st.session_state.orders:
    split_orders = []
    edward_accumulated = 0
    alice_accumulated = 0
    
    # 第一階段：動態拆分特權與降級件
    for order in st.session_state.orders:
        name = order["客戶"]
        name_lower = name.lower()
        qty = order["原始數量"]
        time_stamp = order["下單時間"]
        
        if name_lower == 'edward':
            privilege_left = max(0, 9 - edward_accumulated)
            if privilege_left >= qty:
                split_orders.append({"客戶": name, "數量": qty, "優先級": 1, "交期要求": "12 小時 (特權)", "下單時間": time_stamp})
                edward_accumulated += qty
            elif privilege_left > 0:
                split_orders.append({"客戶": name, "數量": privilege_left, "優先級": 1, "交期要求": "12 小時 (特權)", "下單時間": time_stamp})
                split_orders.append({"客戶": name, "數量": qty - privilege_left, "優先級": 3, "交期要求": "24 小時 (降級)", "下單時間": time_stamp})
                edward_accumulated = 9
            else:
                split_orders.append({"客戶": name, "數量": qty, "優先級": 3, "交期要求": "24 小時 (降級)", "下單時間": time_stamp})
                
        elif name_lower == 'alice':
            privilege_left = max(0, 12 - alice_accumulated)
            if privilege_left >= qty:
                split_orders.append({"客戶": name, "數量": qty, "優先級": 2, "交期要求": "18 小時 (特權)", "下單時間": time_stamp})
                alice_accumulated += qty
            elif privilege_left > 0:
                split_orders.append({"客戶": name, "數量": privilege_left, "優先級": 2, "交期要求": "18 小時 (特權)", "下單時間": time_stamp})
                split_orders.append({"客戶": name, "數量": qty - privilege_left, "優先級": 3, "交期要求": "24 小時 (降級)", "下單時間": time_stamp})
                alice_accumulated = 12
            else:
                split_orders.append({"客戶": name, "數量": qty, "優先級": 3, "交期要求": "24 小時 (降級)", "下單時間": time_stamp})
                
        else:
            split_orders.append({"客戶": name, "數量": qty, "優先級": 3, "交期要求": "24 小時", "下單時間": time_stamp})

    # 第二階段：核心排序
    df_split = pd.DataFrame(split_orders)
    df_split = df_split.sort_values(by=["優先級", "下單時間"]).reset_index(drop=True)
    
    # 第三階段：扣除每日總額度 50 顆
    total_shipped = 0
    final_rows = []
    
    for idx, row in df_split.iterrows():
        qty = row["數量"]
        global_left = max(0, 50 - total_shipped)
        
        if global_left >= qty:
            actual_ship = qty
            status = "今日全數出貨"
        elif global_left > 0:
            actual_ship = global_left
            status = "今日部分出貨 (總額度滿)"
        else:
            actual_ship = 0
            status = "延至明日 (總額度已滿)"
            
        total_shipped += actual_ship
        
        row_copy = row.copy()
        row_copy["今日實際出貨數"] = actual_ship
        row_copy["分配結果"] = status
        final_rows.append(row_copy)
        
    df_result = pd.DataFrame(final_rows)
    
    # 呈現結果
    st.metric(label="今日總出貨量 (總上限 50 顆)", value=f"{total_shipped} / 50")
    st.subheader("📊 最終動態排程與出貨清單")
    st.dataframe(df_result[["客戶", "數量", "今日實際出貨數", "交期要求", "分配結果", "下單時間"]], use_container_width=True)

else:
    st.info("目前沒有任何出貨訂單，請從左側建立。")

if st.button("清空所有資料"):
    st.session_state.orders = []
    st.rerun()