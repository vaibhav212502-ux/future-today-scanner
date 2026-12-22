import streamlit as st
import pandas as pd
import numpy as np
import requests
import gzip
import json
import io
import time as pytime
import plotly.graph_objects as go
from datetime import datetime, timedelta, time
from concurrent.futures import ThreadPoolExecutor

st.set_page_config(page_title="F&O Futures Time-of-Day RVOL Scanner", layout="wide")

APP_PASSWORD = "trading2026"

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("🔒 प्राइवेट F&O Futures सेक्टर स्कैनर")
    pwd = st.text_input("टूल खोलने के लिए अपना पासवर्ड डालें:", type="password")
    if st.button("लॉगिन करें"):
        if pwd == APP_PASSWORD:
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("ग़लत पासवर्ड! कृपया सही पासवर्ड डालें।")
    st.stop()

NSE_INDEX_EXACT = {
    "AUTO": ["ind_niftyautolist.csv"],
    "PVT BANK": ["ind_nifty_privatebanklist.csv"],
    "FINNIFTY": ["ind_niftyfinancelist.csv"],
    "REALTY": ["ind_niftyrealtylist.csv"],
    "BANKNIFTY": ["ind_niftybanklist.csv"],
    "CONSUMPTION": ["ind_niftyconsumptionlist.csv"],
    "NIFTY": ["ind_nifty50list.csv"],
    "INFRA": ["ind_niftyinfralist.csv"],
    "PSU BANK": ["ind_niftypsubanklist.csv"],
    "OIL & GAS": ["ind_niftyoilgaslist.csv"],
    "MIDCAP": ["ind_niftymidcapselectlist.csv"],
    "SERVICES": ["ind_niftyservicelist.csv"],
    "CAPITAL MRKT": list(),
    "FMCG": ["ind_niftyfmcglist.csv"],
    "COMMODITIES": ["ind_niftycommoditieslist.csv"],
    "HEALTHCARE": ["ind_niftyhealthcarelist.csv"],
    "DEFENCE": list(),
    "CONSR DURBL": ["ind_niftyconsumerdurableslist.csv"],
    "ENERGY": ["ind_niftyenergylist.csv"],
    "PHARMA": ["ind_niftypharmalist.csv"],
    "CHEMICALS": list(),
    "METAL": ["ind_niftymetallist.csv"],
    "IT": ["ind_niftyitlist.csv"]
}

FALLBACK_SECTORS = {
    "AUTO": ["M&M", "MARUTI", "BAJAJ-AUTO", "TATAMOTORS", "EICHERMOT", "TVSMOTOR", "HEROMOTOCO", "ASHOKLEY", "BHARATFORG", "MOTHERSON", "BALKRISIND", "MRF", "BOSCHLTD", "EXIDEIND", "TIINDIA"],
    "PVT BANK": ["HDFCBANK", "ICICIBANK", "AXISBANK", "KOTAKBANK", "INDUSINDBK", "FEDERALBNK", "IDFCFIRSTB", "BANDHANBNK", "RBLBANK", "CUB"],
    "FINNIFTY": ["HDFCBANK", "ICICIBANK", "SBIN", "KOTAKBANK", "AXISBANK", "BAJFINANCE", "BAJAJFINSV", "JIOFIN", "SHRIRAMFIN", "CHOLAFIN", "SBILIFE", "HDFCLIFE", "ICICIPRULI", "ICICIGI", "SBICARD", "MUTHOOTFIN", "PFC", "RECLTD", "LICHSGFIN", "HDFCAMC"],
    "REALTY": ["DLF", "LODHA", "GODREJPROP", "OBEROIRLTY", "PHOENIXLTD", "PRESTIGE", "BRIGADE", "SOBHA"],
    "BANKNIFTY": ["HDFCBANK", "ICICIBANK", "SBIN", "KOTAKBANK", "AXISBANK", "INDUSINDBK", "BANKBARODA", "PNB", "FEDERALBNK", "AUBANK", "IDFCFIRSTB", "CANBK"],
    "CONSUMPTION": ["BHARTIARTL", "ITC", "HINDUNILVR", "M&M", "MARUTI", "TITAN", "ASIANPAINT", "BAJAJ-AUTO", "NESTLEIND", "TRENT", "ETERNAL", "VBL", "BRITANNIA", "TATACONSUM", "APOLLOHOSP", "INDHOTEL", "DLF", "INDIGO", "EICHERMOT", "TVSMOTOR", "HAVELLS", "GODREJCP", "DABUR", "MARICO", "COLPAL", "PAGEIND", "JUBLFOOD", "NAUKRI", "DMART"],
    "NIFTY": ["RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "BHARTIARTL", "INFY", "SBIN", "LICI", "ITC", "HINDUNILVR", "LT", "BAJFINANCE", "HCLTECH", "MARUTI", "SUNPHARMA", "ADANIENT", "KOTAKBANK", "TITAN", "ONGC", "TATAMOTORS", "NTPC", "AXISBANK", "ADANIPORTS", "ULTRACEMCO", "ASIANPAINT", "COALINDIA", "BAJAJFINSV", "BAJAJ-AUTO", "POWERGRID", "NESTLEIND", "WIPRO", "M&M", "IOC", "JIOFIN", "HAL", "DLF", "BEL", "VBL", "TRENT", "ETERNAL", "JSWSTEEL", "TATASTEEL", "SIEMENS", "GRASIM", "TECHM", "HINDALCO", "SBILIFE", "HDFCLIFE", "DRREDDY", "CIPLA"],
    "INFRA": ["RELIANCE", "BHARTIARTL", "LT", "NTPC", "ULTRACEMCO", "ADANIPORTS", "ONGC", "POWERGRID", "INDIGO", "GRASIM", "DLF", "BPCL", "IOC", "GAIL", "TATAPOWER", "SIEMENS", "ABB", "CUMMINSIND", "AMBUJACEM", "SHREECEM", "APOLLOHOSP", "MAXHEALTH", "INDUSTOWER", "CONCOR", "IRCTC"],
    "PSU BANK": ["SBIN", "BANKBARODA", "PNB", "CANBK", "UNIONBANK", "INDIANB", "BANKINDIA"],
    "OIL & GAS": ["RELIANCE", "ONGC", "IOC", "BPCL", "GAIL", "HINDPETRO", "PETRONET", "IGL", "MGL", "ATGL", "OIL", "GSPL"],
    "MIDCAP": ["PERSISTENT", "COFORGE", "MPHASIS", "DIXON", "POLYCAB", "ASTRAL", "SUPREMEIND", "VOLTAS", "CUMMINSIND", "BHEL", "ASHOKLEY", "FEDERALBNK", "AUBANK", "IDFCFIRSTB", "LUPIN", "AUROPHARMA", "MAXHEALTH", "OBEROIRLTY", "PRESTIGE", "PETRONET", "PIIND", "SRF", "UPL", "CONCOR", "INDHOTEL"],
    "SERVICES": ["HDFCBANK", "ICICIBANK", "BHARTIARTL", "TCS", "INFY", "SBIN", "KOTAKBANK", "AXISBANK", "BAJFINANCE", "HCLTECH", "ADANIPORTS", "INDIGO", "ETERNAL", "NAUKRI", "IRCTC", "INDHOTEL", "MAXHEALTH", "APOLLOHOSP", "DMART", "DELHIVERY"],
    "CAPITAL MRKT": ["MCX", "KFINTECH", "CAMS", "HDFCAMC", "360ONE", "BSE", "ANGELONE", "NAM-INDIA", "ANANDRATHI", "CDSL", "MOTILALOFS"],
    "FMCG": ["ITC", "HINDUNILVR", "NESTLEIND", "VBL", "BRITANNIA", "TATACONSUM", "GODREJCP", "DABUR", "MARICO", "COLPAL", "UBL", "UNITDSPR", "RADICO"],
    "COMMODITIES": ["RELIANCE", "ULTRACEMCO", "JSWSTEEL", "TATASTEEL", "HINDALCO", "VEDL", "JINDALSTEL", "COALINDIA", "GRASIM", "AMBUJACEM", "ACC", "SHREECEM", "SRF", "PIIND", "UPL", "ONGC", "NMDC", "NATIONALUM", "SAIL", "HINDZINC", "DALBHARAT", "RAMCOCEM", "JKCEMENT", "TATACHEM", "DEEPAKNTR", "NAVINFLUOR", "COROMANDEL", "CHAMBLFERT"],
    "HEALTHCARE": ["SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "APOLLOHOSP", "MAXHEALTH", "LUPIN", "AUROPHARMA", "TORNTPHARM", "ZYDUSLIFE", "ALKEM", "BIOCON", "GLENMARK", "LAURUSLABS", "SYNGENE", "FORTIS"],
    "DEFENCE": ["BHARATFORG", "SOLARINDS", "BEL", "HAL", "BDL", "MAZDOCK", "DATAPATTNS", "COCHINSHIP"],
    "CONSR DURBL": ["TITAN", "DIXON", "HAVELLS", "VOLTAS", "BLUESTARCO", "CROMPTON", "KALYANKJIL", "BATAINDIA", "AMBER", "KAYNES", "PGEL"],
    "ENERGY": ["RELIANCE", "NTPC", "ONGC", "POWERGRID", "COALINDIA", "BPCL", "IOC", "GAIL", "TATAPOWER", "ADANIGREEN", "ADANIENSOL", "JSWENERGY", "NHPC", "SJVN", "TORNTPOWER", "PETRONET", "HINDPETRO", "OIL"],
    "PHARMA": ["SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "AUROPHARMA", "TORNTPHARM", "ZYDUSLIFE", "ALKEM", "BIOCON", "GLENMARK", "LAURUSLABS", "IPCALAB", "GRANULES"],
    "CHEMICALS": ["COROMANDEL", "SRF", "SOLARINDS", "PIIND", "NAVINFLUOR", "PIDILITIND", "UPL"],
    "METAL": ["JSWSTEEL", "TATASTEEL", "HINDALCO", "VEDL", "JINDALSTEL", "ADANIENT", "NMDC", "NATIONALUM", "SAIL", "HINDZINC", "APLAPOLLO", "WELCORP"],
    "IT": ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM", "PERSISTENT", "COFORGE", "MPHASIS", "OFSS", "KPITTECH", "TATAELXSI", "CYIENT"]
}

@st.cache_data(ttl=86400)
def load_exact_fno_sectors():
    inst_url = "https://assets." + "upstox" + ".com/market-quote/instruments/exchange/NSE.json.gz"
    fno_symbols = set()
    try:
        res = requests.get(inst_url, timeout=20)
        data = json.loads(gzip.decompress(res.content))
        df = pd.DataFrame(data)
        fo_df = df[(df['segment'] == 'NSE_FO') & (df['instrument_type'].astype(str).str.startswith('FUT'))]
        clean_syms = fo_df['trading_symbol'].dropna().astype(str).str.split().str[0].str.strip().unique()
        fno_symbols = set(clean_syms)
    except Exception:
        pass

    csv_base = "https://www." + "niftyindices" + ".com/IndexConstituent/"
    hdrs = {"User-Agent": "Mozilla/5.0"}

    def fetch_one_sector(item):
        sec, csv_list = item
        syms = list()
        for csv_name in csv_list:
            try:
                r = requests.get(csv_base + csv_name, headers=hdrs, timeout=4)
                if r.status_code == 200 and "Symbol" in r.text:
                    df_idx = pd.read_csv(io.StringIO(r.text))
                    syms = [str(x).strip() for x in df_idx["Symbol"].dropna().tolist() if str(x).strip() != ""]
                    if syms:
                        break
            except Exception:
                pass
        raw_list = syms if syms else FALLBACK_SECTORS.get(sec, list())
        clean_list = [s for s in raw_list if s in fno_symbols] if fno_symbols else raw_list
        return sec, clean_list

    result = dict()
    with ThreadPoolExecutor(max_workers=10) as ex:
        for sec, clean_syms in ex.map(fetch_one_sector, NSE_INDEX_EXACT.items()):
            result[sec] = clean_syms
    covered_syms = set(s for syms in result.values() for s in syms)
    other_fno = sorted(list(fno_symbols - covered_syms))
    result["OTHER_FNO"] = other_fno
    return result

SECTORS_FNO = load_exact_fno_sectors()
def get_oi_interpretation(pct_chg, oi_chg_pct):
    if pct_chg > 0 and oi_chg_pct > 0:
        return "Long Buildup"
    elif pct_chg > 0 and oi_chg_pct < 0:
        return "Short Covering"
    elif pct_chg < 0 and oi_chg_pct > 0:
        return "Short Buildup"
    elif pct_chg < 0 and oi_chg_pct < 0:
        return "Long Unwinding"
    else:
        return "Neutral"

st.sidebar.header("⚙️ डेटा और API सेटिंग्स")
mode = st.sidebar.radio("डेटा मोड चुनें:", ["Live Upstox API", "Demo Mode (टेस्टिंग के लिए)"])
access_token = st.sidebar.text_input("Upstox Analytics Access Token डालें:", type="password")

if st.sidebar.button("🔄 डेटा रिफ्रेश करें"):
    st.cache_data.clear()
    st.rerun()

@st.cache_data(ttl=22500)
def get_upstox_futures_map():
    inst_url = "https://assets." + "upstox" + ".com/market-quote/instruments/exchange/NSE.json.gz"
    try:
        res = requests.get(inst_url, timeout=25)
        data = json.loads(gzip.decompress(res.content))
        df = pd.DataFrame(data)
        fo_df = df[df['segment'] == 'NSE_FO'].copy()
        fo_df = fo_df[fo_df['instrument_type'].astype(str).str.startswith('FUT')].copy()
        fo_df['clean_sym'] = fo_df['trading_symbol'].astype(str).str.split().str[0].str.strip()

        fut_map = dict()
        for sym, grp in fo_df.groupby('clean_sym'):
            exp_col = 'expiry' if 'expiry' in grp.columns else 'expire_at'
            real_futs = grp[~grp['trading_symbol'].astype(str).str.contains('!')].sort_values(by=exp_col, ascending=True)
            if real_futs.empty:
                continue
            near_row = real_futs.iloc[0]
            cont1 = grp[grp['trading_symbol'].astype(str).str.endswith('FUT 1!')]
            hist_key = cont1.iloc[0]['instrument_key'] if not cont1.empty else near_row['instrument_key']

            fut_map[sym] = {
                "near_key": near_row['instrument_key'],
                "near_tsym": near_row['trading_symbol'],
                "hist_key": hist_key
            }
        return fut_map
    except Exception:
        return dict()

@st.cache_data(ttl=22500)
def get_20d_futures_intraday_history(fut_map_tuple, token):
    headers = {"Authorization": f"Bearer {token.strip()}", "Accept": "application/json"}
    base_api = "https://api." + "upstox" + ".com/v2"
    end_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=28)).strftime("%Y-%m-%d")

    def fetch_single_symbol(item):
        sym, near_key, hist_key = item
        candles = list()
        for attempt in range(3):
            try:
                pytime.sleep(0.15)
                url1 = f"{base_api}/historical-candle/{near_key}/1minute/{end_date}/{start_date}"
                r1 = requests.get(url1, headers=headers, timeout=10)
                if r1.status_code == 429:
                    pytime.sleep(1.5)
                    continue
                c1 = r1.json().get("data", dict()).get("candles", list())
                if c1:
                    candles.extend(c1)
                break
            except Exception:
                pytime.sleep(0.5)
        if candles:
            df_h = pd.DataFrame(candles, columns=["dt", "o", "h", "l", "c", "vol", "oi"])
            df_h["dt"] = pd.to_datetime(df_h["dt"])
            df_h["date"] = df_h["dt"].dt.date
            df_h["time_only"] = df_h["dt"].dt.time
            df_h = df_h.groupby(["date", "time_only"], as_index=False)["vol"].sum()
            recent_20_dates = sorted(df_h["date"].unique())[-20:]
            df_h = df_h[df_h["date"].isin(recent_20_dates)]
            return sym, df_h
        return sym, None

    hist_dict = dict()
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = executor.map(fetch_single_symbol, fut_map_tuple)
        for sym, df_res in results:
            if df_res is not None:
                hist_dict[sym] = df_res
    return hist_dict

@st.cache_data(ttl=60)
def get_today_intraday_1min_candles(sym_key_tuple, token):
    headers = {"Authorization": f"Bearer {token.strip()}", "Accept": "application/json"}
    base_api = "https://api." + "upstox" + ".com/v2"

    def fetch_today_one(item):
        sym, near_key = item
        for attempt in range(2):
            try:
                pytime.sleep(0.08)
                url = f"{base_api}/historical-candle/intraday/{near_key}/1minute"
                r = requests.get(url, headers=headers, timeout=8)
                if r.status_code == 429:
                    pytime.sleep(1.0)
                    continue
                c = r.json().get("data", dict()).get("candles", list())
                if c:
                    df_t = pd.DataFrame(c, columns=["dt", "o", "h", "l", "c", "vol", "oi"])
                    df_t["dt"] = pd.to_datetime(df_t["dt"])
                    df_t = df_t.sort_values("dt").reset_index(drop=True)
                    df_t["time_only"] = df_t["dt"].dt.time
                    df_t["cum_vol"] = df_t["vol"].cumsum()
                    return sym, df_t
                break
            except Exception:
                pytime.sleep(0.3)
        return sym, None

    today_dict = dict()
    with ThreadPoolExecutor(max_workers=3) as ex:
        for sym, df_res in ex.map(fetch_today_one, sym_key_tuple):
            if df_res is not None:
                today_dict[sym] = df_res
    return today_dict

@st.cache_data(ttl=15)
def fetch_market_data(mode_selected, token):
    all_symbols = sorted(list(set(sym for syms in SECTORS_FNO.values() for sym in syms)))
    if mode_selected == "Demo Mode (टेस्टिंग के लिए)" or not token:
        np.random.seed(42)
        rows = list()
        for sym in all_symbols:
            pct_chg = round(np.random.uniform(-3.5, 4.5), 2)
            rvol = round(np.random.uniform(0.6, 5.2), 2)
            oi_chg = round(np.random.uniform(-6.0, 14.5), 2)
            net_rvol = round(pct_chg * rvol, 2)
            oi_action = get_oi_interpretation(pct_chg, oi_chg)
            rows.append({
                "Stock": sym,
                "Fut LTP": round(np.random.uniform(200, 4500), 1),
                "% Change": pct_chg,
                "Fut RVOL": rvol,
                "Fut OI %": oi_chg,
                "OI Action": oi_action,
                "Net RVOL": net_rvol,
                "Prev Close": 1000.0
            })
        return pd.DataFrame(rows), True, ""

    fut_map = get_upstox_futures_map()
    if not fut_map:
        return pd.DataFrame(), False, "Upstox से Futures की लिस्ट डाउनलोड नहीं हो पाई।"

    valid_symbols = [s for s in all_symbols if s in fut_map]
    headers = {"Authorization": f"Bearer {token.strip()}", "Accept": "application/json"}
    base_api = "https://api." + "upstox" + ".com/v2"

    fut_keys = [fut_map[s]["near_key"] for s in valid_symbols]
    live_fut_data = dict()
    api_err_msg = ""
    for i in range(0, len(fut_keys), 50):
        batch = ",".join(fut_keys[i:i+50])
        q_url = f"{base_api}/market-quote/quotes?instrument_key={batch}"
        try:
            r = requests.get(q_url, headers=headers, timeout=15).json()
            if r.get("status") == "success":
                live_fut_data.update(r.get("data", dict()))
            else:
                api_err_msg = str(r.get("errors") or r)
                break
        except Exception as e:
            api_err_msg = str(e)
            break

    if not live_fut_data:
        return pd.DataFrame(), False, f"Upstox API से डेटा नहीं मिला (Access Token जांचें)। विवरण: {api_err_msg}"

    fut_tuple = tuple((s, fut_map[s]["near_key"], fut_map[s]["hist_key"]) for s in valid_symbols)
    hist_20d_map = get_20d_futures_intraday_history(fut_tuple, token)

    ist_now = datetime.utcnow() + timedelta(hours=5, minutes=30)
    current_time_ist = ist_now.time()
    if current_time_ist > time(15, 30) or current_time_ist < time(9, 15):
        cutoff_time = time(15, 30)
    else:
        cutoff_time = current_time_ist

    rows = list()
    for sym in valid_symbols:
        f_info = fut_map[sym]
        fkey = f_info["near_key"]
        ftsym = f_info["near_tsym"]
        q_info = (
            live_fut_data.get(f"NSE_FO:{ftsym}")
            or live_fut_data.get(fkey)
            or live_fut_data.get(fkey.replace("|", ":"))
        )
        if not q_info:
            for k, v in live_fut_data.items():
                if v.get("instrument_token") == fkey:
                    q_info = v
                    break
        if not q_info:
            continue
        ltp = q_info.get("last_price", 0)
        prev_close = ltp - q_info.get("net_change", 0)
        today_fut_vol = q_info.get("volume", 0)
        curr_oi = q_info.get("oi", 0)
        prev_oi = q_info.get("prev_oi", 0) or q_info.get("oi_day_low", curr_oi)
        oi_chg_pct = round(((curr_oi - prev_oi) / prev_oi) * 100, 2) if prev_oi and prev_oi > 0 else 0.0
        pct_chg = round(((ltp - prev_close) / prev_close) * 100, 2) if prev_close else 0.0
        oi_action = get_oi_interpretation(pct_chg, oi_chg_pct)

        df_h = hist_20d_map.get(sym)
        if df_h is not None and not df_h.empty:
            df_tod = df_h[df_h["time_only"] <= cutoff_time]
            daily_tod_vols = df_tod.groupby("date")["vol"].sum()
            if len(daily_tod_vols) >= 3:
                avg_20d_tod_vol = daily_tod_vols.mean()
                rvol = round(today_fut_vol / avg_20d_tod_vol, 2) if avg_20d_tod_vol > 0 else 0.0
            else:
                rvol = 0.0
        else:
            rvol = 0.0

        net_rvol = round(pct_chg * rvol, 2)
        rows.append({
            "Stock": sym,
            "Fut LTP": ltp,
            "% Change": pct_chg,
            "Fut RVOL": rvol,
            "Fut OI %": oi_chg_pct,
            "OI Action": oi_action,
            "Net RVOL": net_rvol,
            "Prev Close": prev_close
        })
    return pd.DataFrame(rows), False, ""
def style_table(df):
    num_cols = [c for c in ["% Change", "Fut OI %", "Net RVOL", "5m Net RVOL Chg"] if c in df.columns]
    fmt_dict = {
        "Fut LTP": "₹{:.1f}",
        "% Change": "{:+.2f}%",
        "Fut RVOL": "{:.2f}x",
        "Fut OI %": "{:+.2f}%",
        "Net RVOL": "{:+.2f}",
        "5m Net RVOL Chg": "{:+.2f}"
    }
    active_fmt = {k: v for k, v in fmt_dict.items() if k in df.columns}

    def color_val(val):
        if isinstance(val, (int, float)):
            if val > 0:
                return "color: #00C853; font-weight: bold;"
            elif val < 0:
                return "color: #FF1744; font-weight: bold;"
        return ""

    def color_action(val):
        if val == "Long Buildup":
            return "color: #00C853; font-weight: bold;"
        elif val == "Short Covering":
            return "color: #29B6F6; font-weight: bold;"
        elif val == "Short Buildup":
            return "color: #FF1744; font-weight: bold;"
        elif val == "Long Unwinding":
            return "color: #FFA726; font-weight: bold;"
        return ""

    styler = df.style.map(color_val, subset=num_cols)
    if "OI Action" in df.columns:
        styler = styler.map(color_action, subset=["OI Action"])
    return styler.format(active_fmt)

def get_elapsed_5min_slots(ist_now, is_demo):
    slots = list()
    start_dt = ist_now.replace(hour=9, minute=15, second=0, microsecond=0)
    end_limit = ist_now.replace(hour=15, minute=25, second=0, microsecond=0)
    if is_demo or ist_now.time() > time(15, 30) or ist_now.time() < time(9, 15):
        curr = start_dt
        while curr <= end_limit:
            slots.append(curr.strftime("%H:%M"))
            curr += timedelta(minutes=5)
    else:
        curr = start_dt
        while (curr + timedelta(minutes=5)) <= ist_now and curr <= end_limit:
            slots.append(curr.strftime("%H:%M"))
            curr += timedelta(minutes=5)
    return list(reversed(slots))

ist_check = datetime.utcnow() + timedelta(hours=5, minutes=30)
is_live_hours = (mode == "Demo Mode (टेस्टिंग के लिए)") or (time(9, 15) <= ist_check.time() <= time(15, 30))
refresh_interval = 15 if is_live_hours else None

@st.fragment(run_every=refresh_interval)
def render_live_terminal():
    df_stocks, is_demo, err_msg = fetch_market_data(mode, access_token)

    st.title("📊 F&O Futures Time-of-Day RVOL Scanner (20-Day Engine)")
    if is_demo:
        st.warning("⚠️ अभी Demo Mode चल रहा है। असली लाइव Futures डेटा देखने के लिए बाईं ओर अपना Upstox Access Token डालें।")

    if df_stocks.empty:
        st.error(f"डेटा लोड नहीं हो पाया। {err_msg}")
        return

    ist_now = datetime.utcnow() + timedelta(hours=5, minutes=30)
    today_str = ist_now.strftime("%Y-%m-%d")
    market_open_now = is_demo or (time(9, 15) <= ist_now.time() <= time(15, 30))

    if "first_rank1_date" not in st.session_state or st.session_state.first_rank1_date != today_str:
        st.session_state.first_rank1_date = today_str
        st.session_state.first_rank1_times = dict()
        st.session_state.first_last_times = dict()

    if "first_last_times" not in st.session_state:
        st.session_state.first_last_times = dict()

    sector_records = list()
    for sec_name, sym_list in SECTORS_FNO.items():
        if sec_name == "OTHER_FNO":
            continue
        sec_df = df_stocks[df_stocks["Stock"].isin(sym_list)].sort_values(by="Net RVOL", ascending=False)
        if not sec_df.empty:
            if market_open_now:
                top_stock = sec_df.iloc[0]["Stock"]
                top_key = f"{sec_name}_{top_stock}"
                if top_key not in st.session_state.first_rank1_times:
                    st.session_state.first_rank1_times[top_key] = ist_now.strftime("%I:%M:%S %p")

                bottom_stock = sec_df.iloc[-1]["Stock"]
                bottom_key = f"{sec_name}_{bottom_stock}"
                if bottom_key not in st.session_state.first_last_times:
                    st.session_state.first_last_times[bottom_key] = ist_now.strftime("%I:%M:%S %p")

            avg_net_rvol = round(sec_df["Net RVOL"].mean(), 2)
            up_count = int((sec_df["% Change"] > 0).sum())
            down_count = int((sec_df["% Change"] < 0).sum())
            sector_records.append({"Sector": sec_name, "Avg Net RVOL": avg_net_rvol, "Up": up_count, "Down": down_count, "Total F&O": len(sec_df)})

    df_sectors = pd.DataFrame(sector_records).sort_values(by="Avg Net RVOL", ascending=False).reset_index(drop=True)
    colors = ["#00C853" if val >= 0 else "#FF1744" for val in df_sectors["Avg Net RVOL"]]

    if market_open_now and not is_demo:
        st.markdown(f"### 🕒 {ist_now.strftime('%d %b, %I:%M:%S %p')} 🟢 LIVE (9:15 AM - 3:30 PM)")
    else:
        st.markdown(f"### 🕒 {ist_now.strftime('%d %b, %I:%M:%S %p')} 🔴 MARKET CLOSED (डेटा फ्रीज़ है — एनालिसिस मोड)")

    fig_sec = go.Figure(data=[go.Bar(x=df_sectors["Sector"], y=df_sectors["Avg Net RVOL"], marker_color=colors, text=df_sectors["Avg Net RVOL"], textposition="outside")])
    fig_sec.update_layout(title="सभी 23 सेक्टर्स की रैंकिंग (Futures Time-of-Day Net RVOL के आधार पर)", xaxis_tickangle=-45, height=400)
    st.plotly_chart(fig_sec, use_container_width=True)

    st.markdown("---")
    st.subheader("🔍 सेक्टर के अंदर के शुद्ध F&O स्टॉक्स देखें")

    c_sel1, c_sel2 = st.columns(2)
    with c_sel1:
        selected_sector = st.selectbox("1️⃣ सेक्टर चुनें (सबसे मज़बूत सेक्टर सबसे ऊपर है):", options=df_sectors["Sector"].tolist(), index=0, key="sec_selector")
    with c_sel2:
        elapsed_slots = get_elapsed_5min_slots(ist_now, is_demo)
        time_options = ["🔴 LIVE (अभी का लाइव)"] + elapsed_slots
        selected_slot = st.selectbox("2️⃣ कैंडल टाइम चुनें (TradingView चार्ट के अनुसार):", options=time_options, index=0, key="slot_selector")

    sec_info = df_sectors[df_sectors["Sector"] == selected_sector].iloc[0]
    sec_symbols = SECTORS_FNO[selected_sector]
    sub_base = df_stocks[df_stocks["Stock"].isin(sec_symbols)].copy()

    if selected_slot == "🔴 LIVE (अभी का लाइव)":
        sub_df = sub_base.sort_values(by="Net RVOL", ascending=False).reset_index(drop=True)
        sub_df["First #1 Time"] = [st.session_state.first_rank1_times.get(f"{selected_sector}_{s}", "-") for s in sub_df["Stock"]]
        sub_df["Last Time"] = [st.session_state.first_last_times.get(f"{selected_sector}_{s}", "-") for s in sub_df["Stock"]]
        display_cols = ["Stock", "Fut LTP", "% Change", "Fut RVOL", "Fut OI %", "OI Action", "Net RVOL", "First #1 Time", "Last Time"]
        sub_df = sub_df[display_cols]
    else:
         time_mode = st.radio(
            "📊 तुलना का तरीका चुनें:",
            [
                "सिर्फ उस 5-मिनट कैंडल का बदलाव",
                "09:15 से उस समय तक का कुल Net RVOL",
                "🔥 डबल कन्फ़र्मेशन (सुबह से लीडर + ताज़ा 5m तेज़)"
            ],
            horizontal=True,
            key="time_calc_mode"
        )
         slot_h, slot_m = map(int, selected_slot.split(":"))
         candle_open_dt = datetime(2000, 1, 1, slot_h, slot_m)
         candle_close_dt = candle_open_dt + timedelta(minutes=5)
         t_start = candle_open_dt.time()
         t_end = candle_close_dt.time()

         if is_demo:
            np.random.seed(slot_h * 100 + slot_m)
            slot_rows = list()
            for _, r in sub_base.iterrows():
                delta_nr = round(np.random.uniform(-4.5, 5.5), 2)
                slot_nr = round(r["Net RVOL"] + delta_nr * 0.5, 2)
                slot_rows.append({
                    "Stock": r["Stock"],
                    "Fut LTP": r["Fut LTP"],
                    "% Change": r["% Change"],
                    "Fut RVOL": r["Fut RVOL"],
                    "Net RVOL": slot_nr,
                    "5m Net RVOL Chg": delta_nr
                })
            sub_df = pd.DataFrame(slot_rows)
         else:
            fut_map = get_upstox_futures_map()
            valid_sub = [s for s in sec_symbols if s in fut_map]
            fut_tuple = tuple((s, fut_map[s]["near_key"], fut_map[s]["hist_key"]) for s in valid_sub)
            hist_20d_map = get_20d_futures_intraday_history(fut_tuple, access_token)
            today_tuple = tuple((s, fut_map[s]["near_key"]) for s in valid_sub)
            today_1m_map = get_today_intraday_1min_candles(today_tuple, access_token)

            def calc_nr_at_time(sym, p_close, target_t):
                if target_t <= time(9, 15):
                    return 0.0, 0.0, 0.0, 0.0
                df_t = today_1m_map.get(sym)
                df_h = hist_20d_map.get(sym)
                if df_t is None or df_t.empty or df_h is None or df_h.empty:
                    return 0.0, 0.0, 0.0, 0.0
                df_t_sub = df_t[df_t["time_only"] < target_t]
                if df_t_sub.empty:
                    return 0.0, 0.0, 0.0, 0.0
                last_row = df_t_sub.iloc[-1]
                ltp_t = last_row["c"]
                vol_t = last_row["cum_vol"]
                pct_t = round(((ltp_t - p_close) / p_close) * 100, 2) if p_close else 0.0

                df_h_sub = df_h[df_h["time_only"] < target_t]
                daily_vols = df_h_sub.groupby("date")["vol"].sum()
                avg_vol = daily_vols.mean() if len(daily_vols) >= 3 else 0.0
                rvol_t = round(vol_t / avg_vol, 2) if avg_vol > 0 else 0.0
                nr_t = round(pct_t * rvol_t, 2)
                return ltp_t, pct_t, rvol_t, nr_t

            slot_rows = list()
            for _, r in sub_base.iterrows():
                sym = r["Stock"]
                p_close = r.get("Prev Close", r["Fut LTP"])
                ltp_c, pct_c, rvol_c, nr_c = calc_nr_at_time(sym, p_close, t_end)
                _, _, _, nr_p = calc_nr_at_time(sym, p_close, t_start)
                delta_5m = round(nr_c - nr_p, 2)
                slot_rows.append({
                    "Stock": sym,
                    "Fut LTP": ltp_c if ltp_c > 0 else r["Fut LTP"],
                    "% Change": pct_c,
                    "Fut RVOL": rvol_c,
                    "Net RVOL": nr_c,
                    "5m Net RVOL Chg": delta_5m
                })
            sub_df = pd.DataFrame(slot_rows)

         if not sub_df.empty:
            if time_mode == "सिर्फ उस 5-मिनट कैंडल का बदलाव":
                sub_df = sub_df.sort_values(by="5m Net RVOL Chg", ascending=False).reset_index(drop=True)
                top_5m = sub_df.iloc[0]
                bot_5m = sub_df.iloc[-1]
                b1, b2 = st.columns(2)
                b1.success(f"🚀 *{selected_slot} कैंडल (5-Min) में सबसे ज़्यादा बढ़ा:* {top_5m['Stock']} ({top_5m['5m Net RVOL Chg']:+.2f} बदलाव | कुल Net RVOL: {top_5m['Net RVOL']:+.2f})")
                b2.error(f"🔻 *{selected_slot} कैंडल (5-Min) में सबसे ज़्यादा घटा:* {bot_5m['Stock']} ({bot_5m['5m Net RVOL Chg']:+.2f} बदलाव | कुल Net RVOL: {bot_5m['Net RVOL']:+.2f})")
            elif time_mode == "09:15 से उस समय तक का कुल Net RVOL":
                sub_df = sub_df.sort_values(by="Net RVOL", ascending=False).reset_index(drop=True)
                top_5m = sub_df.iloc[0]
                bot_5m = sub_df.iloc[-1]
                b1, b2 = st.columns(2)
                b1.success(f"🏆 *09:15 से {selected_slot} कैंडल तक सबसे मज़बूत (Top Net RVOL):* {top_5m['Stock']} (कुल Net RVOL: {top_5m['Net RVOL']:+.2f} | इस 5m में: {top_5m['5m Net RVOL Chg']:+.2f})")
                b2.error(f"📉 *09:15 से {selected_slot} कैंडल तक सबसे कमज़ोर (Lowest Net RVOL):* {bot_5m['Stock']} (कुल Net RVOL: {bot_5m['Net RVOL']:+.2f} | इस 5m में: {bot_5m['5m Net RVOL Chg']:+.2f})")
            else:
                sub_df["Combo Rank Score"] = (
                    sub_df["Net RVOL"].rank(ascending=True) + sub_df["5m Net RVOL Chg"].rank(ascending=True)
                )
                sub_df = sub_df.sort_values(by=["Combo Rank Score", "5m Net RVOL Chg"], ascending=False).reset_index(drop=True)
                sub_df = sub_df.drop(columns=["Combo Rank Score"])
                top_5m = sub_df.iloc[0]
                bot_5m = sub_df.iloc[-1]
                b1, b2 = st.columns(2)
                b1.success(f"🔥 *डबल कन्फ़र्मेशन लीडर ({selected_slot}):* {top_5m['Stock']} (कुल Net RVOL: {top_5m['Net RVOL']:+.2f} + इस 5m में: {top_5m['5m Net RVOL Chg']:+.2f})")
                b2.error(f"🧊 *डबल कन्फ़र्मेशन सबसे कमज़ोर ({selected_slot}):* {bot_5m['Stock']} (कुल Net RVOL: {bot_5m['Net RVOL']:+.2f} + इस 5m में: {bot_5m['5m Net RVOL Chg']:+.2f})")
    sub_df.index = sub_df.index + 1

    col1, col2, col3 = st.columns(3)
    col1.metric("चुना गया सेक्टर", selected_sector)
    col2.metric("सेक्टर Avg Net RVOL", f"{sec_info['Avg Net RVOL']:+.2f}")
    col3.metric("F&O स्टॉक्स स्थिति", f"{sec_info['Up']} ↑  |  {sec_info['Down']} ↓  (कुल {sec_info['Total F&O']})")

    sub_sorted_chart = sub_df.sort_values(by="Net RVOL", ascending=True)
    bar_colors = ["#00C853" if v >= 0 else "#FF1744" for v in sub_sorted_chart["Net RVOL"]]

    if "OI Action" in sub_sorted_chart.columns:
        bar_texts = [f"{nr:+.2f} ({pc:+.2f}% | {rv}x | {act})" for nr, pc, rv, act in zip(sub_sorted_chart["Net RVOL"], sub_sorted_chart["% Change"], sub_sorted_chart["Fut RVOL"], sub_sorted_chart["OI Action"])]
    else:
        bar_texts = [f"{nr:+.2f} (5m: {d5:+.2f})" for nr, d5 in zip(sub_sorted_chart["Net RVOL"], sub_sorted_chart["5m Net RVOL Chg"])]

    fig_sub = go.Figure(data=[go.Bar(y=sub_sorted_chart["Stock"], x=sub_sorted_chart["Net RVOL"], orientation="h", marker_color=bar_colors, text=bar_texts, textposition="outside")])
    fig_sub.update_layout(title=f"{selected_sector} — शुद्ध F&O स्टॉक्स ({selected_slot})", xaxis_title="Net RVOL (% Change × Fut RVOL)", height=max(320, len(sub_df) * 28))
    st.plotly_chart(fig_sub, use_container_width=True)

    st.markdown(f"### 📋 {selected_sector} के शुद्ध F&O स्टॉक्स ({selected_slot})")
    st.dataframe(style_table(sub_df), use_container_width=True, height=min(600, max(250, len(sub_df) * 38 + 45)))

    other_syms = SECTORS_FNO.get("OTHER_FNO", list())
    if other_syms:
        other_df = df_stocks[df_stocks["Stock"].isin(other_syms)].sort_values(by="Net RVOL", ascending=False).reset_index(drop=True)
        if not other_df.empty:
            other_df = other_df[["Stock", "Fut LTP", "% Change", "Fut RVOL", "Net RVOL"]].copy()
            other_df.index = other_df.index + 1

            def style_other_table(df_o):
                def c_val(v):
                    if isinstance(v, (int, float)):
                        if v > 0:
                            return "color: #00C853; font-weight: bold;"
                        elif v < 0:
                            return "color: #FF1744; font-weight: bold;"
                    return ""
                return df_o.style.map(c_val, subset=["% Change", "Net RVOL"]).format({
                    "Fut LTP": "₹{:.1f}",
                    "% Change": "{:+.2f}%",
                    "Fut RVOL": "{:.2f}x",
                    "Net RVOL": "{:+.2f}"
                })

            st.markdown("---")
            st.subheader(f"📌 अन्य F&O स्टॉक्स (जो ऊपर के 23 सेक्टर्स में शामिल नहीं हैं — कुल {len(other_df)})")
            st.dataframe(style_other_table(other_df), use_container_width=True, height=min(500, max(220, len(other_df) * 38 + 45)))

render_live_terminal()
