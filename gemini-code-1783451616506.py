import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# 初始化 Session State (模擬資料庫)
if 'orders' not in st.session_state:
    st.session_state.orders = []

st.set_page_config(page_title="Die 精準每日出貨排程系統 v5", layout="wide")
st.title("📦 Die 每日出貨動態排程 App (完整規則版)")

# --- 側邊欄：新增進貨訂單 ---
st.sidebar.header("📥 新增進貨件")
customer = st.sidebar.text_input("客戶名稱", value="Nitin").strip()
quantity = st.sidebar.number_input("進貨數量 (Die)", min_value=1, value=15, step=1)

# 讓使用者可以選擇進貨的日期與時間
in_date = st.sidebar.date_input("進貨日期", datetime.now().date())
in_time = st.sidebar.time_input("進貨時間", datetime.now().time())

if st.sidebar.button("提交訂單"):
    in_datetime = datetime.combine(in_date, in_time)
    st.session_state.orders.append({
        "客戶": customer,
        "原始數量": quantity,
        "進貨時間": in_datetime
    })
    st.sidebar.success(f"✅ {customer} 的進貨登記成功！")

# --- 主畫面：動態拆單與排程邏輯 ---
st.header("🗓️ 每日出貨排程規劃管理")

# 讓生管選擇要規劃/查看哪一天的「出貨撿料清單」
target_ship_date = st.date_input("🔍 請選擇要規劃/查看的「交貨日期」：", datetime.now().date() + timedelta(days=1))

st.info(f"💡 **當前排程核心規則：**\n"
        f"1. **{target_ship_date}** 當天的總出貨上限：**50 顆**\n"
        f"2. **特權與交期（優先級排序）：**\n"
        f"   - **12h 特權 (Edward)**：優先級 1 (前 9 顆享有)。\n"
        f"   - **18h 特權 (Alice, Nano, Helen, Gin)**：優先級 2 (前 12 顆享有)。\n"
        f"   - **24h 一般件 (其他人)**：優先級 3 (依進貨時間排序)。\n"
        f"   - **24h 最低優先級 (Nitin)**：優先級 4。**外加防呆：只要當天額度滿 50 顆，Nitin 優先被踢除移至明日！**")

if st.session_state.orders:
    split_orders = []
    accumulated_quota = {}
    
    # 第一階段：拆單並計算交貨日期
    for order in st.session_state.orders:
        name = order["客戶"]
        name_lower = name.lower()
        qty = order["原始數量"]
        dt_in = order["進貨時間"]
        
        if name_lower not in accumulated_quota:
            accumulated_quota[name_lower] = 0
            
        # 1. Edward (12h)
        if name_lower == 'edward':
            privilege_left = max(0, 9 - accumulated_quota[name_lower])
            if privilege_left >= qty:
                dt_out = dt_in + timedelta(hours=12)
                split_orders.append({"客戶": name, "數量": qty, "優先級": 1, "進貨時間": dt_in, "最晚交貨時間": dt_out, "交貨日期": dt_out.date(), "類型": "12h (Edward特權)"})
                accumulated_quota[name_lower] += qty
            elif privilege_left > 0:
                dt_out_p = dt_in + timedelta(hours=12)
                dt_out_d = dt_in + timedelta(hours=24)
                split_orders.append({"客戶": name, "數量": privilege_left, "優先級": 1, "進貨時間": dt_in, "最晚交貨時間": dt_out_p, "交貨日期": dt_out_p.date(), "類型": "12h (Edward特權)"})
                split_orders.append({"客戶": name, "數量": qty - privilege_left, "優先級": 3, "進貨時間": dt_in, "最晚交貨時間": dt_out_d, "交貨日期": dt_out_d.date(), "類型": "24h (Edward降級)"})
                accumulated_quota[name_lower] = 9
            else:
                dt_out = dt_in + timedelta(hours=24)
                split_orders.append({"客戶": name, "數量": qty, "優先級": 3, "進貨時間": dt_in, "最晚交貨時間": dt_out, "交貨日期": dt_out.date(), "類型": "24h (Edward降級)"})
                
        # 2. Alice, Nano, Helen, Gin (18h)
        elif name_lower in ['alice', 'nano', 'helen', 'gin']:
            privilege_left = max(0, 12 - accumulated_quota[name_lower])
            if privilege_left >= qty:
                dt_out = dt_in + timedelta(hours=18)
                split_orders.append({"客戶": name, "數量": qty, "優先級": 2, "進貨時間": dt_in, "最晚交貨時間": dt_out, "交貨日期": dt_out.date(), "類型": f"18h ({name}特權)"})
                accumulated_quota[name_lower] += qty
            elif privilege_left > 0:
                dt_out_p = dt_in + timedelta(hours=18)
                dt_out_d = dt_in + timedelta(hours=24)
                split_orders.append({"客戶": name, "數量": privilege_left, "優先級": 2, "進貨時間": dt_in, "最晚交貨時間": dt_out_p, "交貨日期": dt_out_p.date(), "類型": f"18h ({name}特權)"})
                split_orders.append({"客戶": name, "數量": qty - privilege_left, "優先級": 3, "進貨時間": dt_in, "最晚交貨時間": dt_out_d, "交貨日期": dt_out_d.date(), "類型": f"24h ({name}降級)"})
                accumulated_quota[name_lower] = 12
            else:
                dt_out = dt_in + timedelta(hours=24)
                split_orders.append({"客戶": name, "數量": qty, "優先級": 3, "進貨時間": dt_in, "最晚交貨時間": dt_out, "交貨日期": dt_out.date(), "類型": f"24h ({name}降級)"})
                
        # 3. 特殊末位淘汰名單 (Nitin) -> 雖然是 24h，但優先級設為 4 (垫底)
        elif name_lower == 'nitin':
            dt_out = dt_in + timedelta(hours=24)
            split_orders.append({"客戶": name, "數量": qty, "優先級": 4, "進貨時間": dt_in, "最晚交貨時間": dt_out, "交貨日期": dt_out.date(), "類型": "24h (Nitin 最低優先級)"})
            
        # 4. 其他一般客戶 (24h)
        else:
            dt_out = dt_in + timedelta(hours=24)
            split_orders.append({"客戶": name, "數量": qty, "優先級": 3, "進貨時間": dt_in, "最晚交貨時間": dt_out, "交貨日期": dt_out.date(), "類型": "24h (一般件)"})

    # 第二階段：篩選交貨日期並進行排序
    df_all = pd.DataFrame(split_orders)
    df_target = df_all[df_all["交貨日期"] == target_ship_date].copy()
    
    if not df_target.empty:
        # 排序規則：優先級 1 > 2 > 3 > 4(Nitin)，同優先級才看最晚交貨時間
        df_target = df_target.sort_values(by=["優先級", "最晚交貨時間"]).reset_index(drop=True)
        
        # 第三階段：扣除 50 顆大盤額度
        total_shipped = 0
        final_rows = []
        
        for idx, row in df_target.iterrows():
            qty = row["數量"]
            global_left = max(0, 50 - total_shipped)
            
            if global_left >= qty:
                actual_ship = qty
                status = "今日全數出貨"
            elif global_left > 0:
                actual_ship = global_left
                status = "今日部分出貨 (大盤額度滿)"
            else:
                actual_ship = 0
                status = "延至明日 (總額度已滿)"
                
            total_shipped += actual_ship
            
            row_copy = row.copy()
            row_copy["今日實際出貨數"] = actual_ship
            row_copy["分配結果"] = status
            final_rows.append(row_copy)
            
        df_result = pd.DataFrame(final_rows)
        
        # 格式化時間以便閱讀
        df_result["進貨時間"] = df_result["進貨時間"].dt.strftime('%Y-%m-%d %H:%M')
        df_result["最晚交貨時間"] = df_result["最晚交貨時間"].dt.strftime('%Y-%m-%d %H:%M')
        
        st.metric(label=f"📊 {target_ship_date} 當天已佔用總出貨量 (上限 50 顆)", value=f"{total_shipped} / 50")
        st.subheader(f"📋 {target_ship_date} 最終出貨排程與撿料清單")
        st.dataframe(df_result[["客戶", "數量", "今日實際出貨數", "進貨時間", "最晚交貨時間", "類型", "分配結果"]], use_container_width=True)
    else:
        st.warning(f"⚠️ {target_ship_date} 這天沒有任何預計交貨的訂單。")

else:
    st.info("目前沒有任何進貨紀錄，請從左側建立。")

if st.button("清空所有資料"):
    st.session_state.orders = []
    st.rerun()