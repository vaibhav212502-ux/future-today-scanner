import streamlit as st
import pandas as pd
import numpy as np
import requests
import gzip
import io
import json
import time
import math
from datetime import datetime, timedelta
import pytz
import plotly.graph_objects as go

st.set_page_config(page_title="F&O Cash-Driven Sector & Correlation Terminal", layout="wide")

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.markdown("### 🔒 F&O Live Sector Terminal — लॉगिन")
    pwd = st.text_input("पासवर्ड दर्ज करें:", type="password")
    if st.button("अंदर जाएं"):
        if pwd == "trading2026":
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("गलत पासवर्ड! कृपया सही पासवर्ड डालें।")
    st.stop()

IST = pytz.timezone("Asia/Kolkata")

def get_ist_now():
    return datetime.now(IST)

def is_market_open(now_dt):
    if now_dt.weekday() >= 5:
        return False
    t = now_dt.time()
    return (t >= datetime.strptime("09:15", "%H:%M").time()) and (t <= datetime.strptime("15:30", "%H:%M").time())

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
    "FMCG": ["ind_niftyfmcglist.csv"],
    "COMMODITIES": ["ind_niftycommoditieslist.csv"],
    "HEALTHCARE": ["ind_niftyhealthcarelist.csv"],
    "CONSR DURBL": ["ind_niftyconsumerdurableslist.csv"],
    "ENERGY": ["ind_niftyenergylist.csv"],
    "PHARMA": ["ind_niftypharmalist.csv"],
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
    "CHEMICALS": ["PIDILITIND", "SRF", "SOLARINDS", "LINDEINDIA", "PIIND", "FLUOROCHEM", "UPL", "COROMANDEL", "DEEPAKNTR", "NAVINFLUOR", "TATACHEM", "ATUL", "SUMICHEM", "BAYERCROP", "CHAMBLFERT", "AARTIIND", "CLEAN", "ALKYLAMINE", "FINEORG", "GNFC", "GSFC", "RCF", "FACT", "DEEPAKFERT", "CASTROLIND", "PCBL", "VINATIORGA", "GALAXYSURF", "BASF"],
    "METAL": ["JSWSTEEL", "TATASTEEL", "HINDALCO", "VEDL", "JINDALSTEL", "ADANIENT", "NMDC", "NATIONALUM", "SAIL", "HINDZINC", "APLAPOLLO", "WELCORP"],
    "IT": ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM", "PERSISTENT", "COFORGE", "MPHASIS", "OFSS", "KPITTECH", "TATAELXSI", "CYIENT"]
}

@st.cache_data(ttl=86400)
def load_live_nse_sectors():
    csv_base = "https://www.niftyindices" + ".com/IndexConstituent/"
    hdrs = {"User-Agent": "Mozilla/5.0"}
    result = dict()
    for sec, fb_list in FALLBACK_SECTORS.items():
        merged = list(fb_list)
        if sec in NSE_INDEX_EXACT:
            for csv_name in NSE_INDEX_EXACT[sec]:
                try:
                    r = requests.get(csv_base + csv_name, headers=hdrs, timeout=8)
                    if r.status_code == 200 and "Symbol" in r.text:
                        df_idx = pd.read_csv(io.StringIO(r.text))
                        for x in df_idx["Symbol"].dropna().tolist():
                            s_clean = str(x).strip()
                            if s_clean and s_clean not in merged:
                                merged.append(s_clean)
                        break
                except Exception:
                    pass
        result[sec] = merged
    return result

SECTORS_FNO = load_live_nse_sectors()
st.sidebar.header("⚙️ डेटा मोड और सेटिंग्स")
data_mode = st.sidebar.radio(
    "डेटा मोड चुनें:",
    ["🔴 Live Upstox API", "🧪 Demo Mode (सिम्युलेटेड)"],
    index=0
)

access_token = ""
if data_mode == "🔴 Live Upstox API":
    access_token = st.sidebar.text_input("Upstox Analytics Token डालें:", type="password")

if st.sidebar.button("🔄 डेटा रिफ्रेश करें"):
    st.cache_data.clear()
    st.rerun()

if data_mode == "🔴 Live Upstox API" and not access_token:
    st.info("👈 कृपया बाईं तरफ़ अपना *Upstox Analytics Token* डालें, या बिना टोकन के देखने के लिए *Demo Mode* चुनें।")
    st.stop()

HEADERS = {
    "Accept": "application/json",
    "Authorization": f"Bearer {access_token.strip()}"
}

@st.cache_data(ttl=43200)
def get_upstox_instruments():
    u_host = "https://assets.upstox" + ".com"
    u_path = "/market-quote/instruments/exchange/NSE.json.gz"
    r = requests.get(u_host + u_path, headers={"User-Agent": "Mozilla/5.0"}, timeout=25)
    data = json.loads(gzip.decompress(r.content).decode("utf-8"))
    df = pd.DataFrame(data)

    fut_df = df[(df["segment"] == "NSE_FO") & (df["instrument_type"] == "FUT")].copy()
    fut_df = fut_df.sort_values("expiry")
    nearest_fut = fut_df.groupby("underlying_symbol", as_index=False).first()

    fno_symbols = sorted(nearest_fut["underlying_symbol"].dropna().unique().tolist())
    fut_key_map = dict(zip(nearest_fut["underlying_symbol"], nearest_fut["instrument_key"]))
    fut_tsym_map = dict(zip(nearest_fut["underlying_symbol"], nearest_fut["trading_symbol"]))

    eq_df = df[(df["segment"] == "NSE_EQ") & (df["instrument_type"] == "EQ")].copy()
    eq_df = eq_df[eq_df["trading_symbol"].isin(fno_symbols)]
    cash_key_map = dict(zip(eq_df["trading_symbol"], eq_df["instrument_key"]))

    valid_fno = [s for s in fno_symbols if s in cash_key_map and s in fut_key_map]
    return valid_fno, cash_key_map, fut_key_map, fut_tsym_map

@st.cache_data(ttl=43200)
def build_cash_20d_profile(symbols_tuple, cash_map_items, date_str, tok_prefix):
    cash_map = dict(cash_map_items)
    end_dt = datetime.strptime(date_str, "%Y-%m-%d")
    to_date = end_dt.strftime("%Y-%m-%d")
    from_date = (end_dt - timedelta(days=40)).strftime("%Y-%m-%d")
    api_host = "https://api.upstox" + ".com"

    profile = dict()
    last_day_5m = dict()
    prog = st.progress(0, text="कैश मार्केट (NSE_EQ) का 20-दिन Time-of-Day वॉल्यूम इतिहास लोड हो रहा है...")
    total = len(symbols_tuple)

    for idx, sym in enumerate(symbols_tuple):
        ikey = cash_map.get(sym)
        if not ikey:
            continue
        enc_key = requests.utils.quote(ikey, safe="")
        url = api_host + f"/v2/historical-candle/{enc_key}/1minute/{to_date}/{from_date}"
        try:
            res = requests.get(url, headers=HEADERS, timeout=8)
            if res.status_code == 200:
                candles = res.json().get("data", {}).get("candles", list())
                if candles:
                    cdf = pd.DataFrame(candles, columns=["ts", "o", "h", "l", "c", "v", "oi"])
                    cdf["dt"] = pd.to_datetime(cdf["ts"])
                    cdf["d"] = cdf["dt"].dt.date
                    all_dates = sorted(cdf["d"].unique())
                    hist_dates = all_dates[:-1][-20:] if len(all_dates) >= 2 else all_dates
                    hdf = cdf[cdf["d"].isin(hist_dates)].copy()
                    hdf["hhmm"] = hdf["dt"].dt.strftime("%H:%M")
                    hdf = hdf.sort_values(["d", "hhmm"])
                    hdf["cum_v"] = hdf.groupby("d")["v"].cumsum()
                    profile[sym] = hdf.groupby("hhmm")["cum_v"].mean().to_dict()

                    latest_d = all_dates[-1]
                    ldf = cdf[cdf["d"] == latest_d].sort_values("dt").copy()
                    ldf["hhmm"] = ldf["dt"].dt.strftime("%H:%M")
                    ldf["cum_v"] = ldf["v"].cumsum()
                    last_day_5m[sym] = ldf
        except Exception:
            pass
        if (idx + 1) % 15 == 0 or (idx + 1) == total:
            prog.progress((idx + 1) / total, text=f"कैश 20-दिन वॉल्यूम लोड हो रहा है: {idx + 1}/{total} स्टॉक्स...")
        time.sleep(0.03)
    prog.empty()
    return profile, last_day_5m

def fetch_live_quotes(ikeys):
    out = dict()
    batch_size = 150
    api_host = "https://api.upstox" + ".com"
    for i in range(0, len(ikeys), batch_size):
        batch = ikeys[i:i + batch_size]
        q_str = ",".join(batch)
        url = api_host + f"/v2/market-quote/quotes?instrument_key={requests.utils.quote(q_str, safe=',')}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=10)
            if r.status_code == 200:
                data = r.json().get("data", dict())
                for k, v in data.items():
                    ik = v.get("instrument_token", k)
                    out[ik] = v
        except Exception:
            pass
    return out

@st.cache_data(ttl=15)
def fetch_today_intraday_cash(symbols_tuple, cash_map_items, cache_bucket):
    cash_map = dict(cash_map_items)
    intraday_map = dict()
    api_host = "https://api.upstox" + ".com"
    for sym in symbols_tuple:
        ikey = cash_map.get(sym)
        if not ikey:
            continue
        enc_key = requests.utils.quote(ikey, safe="")
        url = api_host + f"/v2/historical-candle/intraday/{enc_key}/1minute"
        try:
            r = requests.get(url, headers=HEADERS, timeout=6)
            if r.status_code == 200:
                candles = r.json().get("data", {}).get("candles", list())
                if candles:
                    cdf = pd.DataFrame(candles, columns=["ts", "o", "h", "l", "c", "v", "oi"])
                    cdf["dt"] = pd.to_datetime(cdf["ts"])
                    cdf = cdf.sort_values("dt").reset_index(drop=True)
                    cdf["hhmm"] = cdf["dt"].dt.strftime("%H:%M")
                    cdf["cum_v"] = cdf["v"].cumsum()
                    intraday_map[sym] = cdf
        except Exception:
            pass
    return intraday_map

def get_nearest_hist_avg(avg_dict, hhmm_str):
    if not avg_dict:
        return 0.0
    if hhmm_str in avg_dict:
        return avg_dict[hhmm_str]
    keys = sorted(avg_dict.keys())
    le_keys = [k for k in keys if k <= hhmm_str]
    return avg_dict[le_keys[-1]] if le_keys else avg_dict[keys[0]]
def generate_demo_data():
    rng = np.random.default_rng(42)
    all_syms = sorted(list({s for sl in SECTORS_FNO.values() for s in sl} | {"LTF", "POLICYBZR", "GMRAIRPORT", "KAYNES", "PAYTM", "IDEA", "WAAREEENER", "FORCEMOT"}))
    sec_bias = {"PVT BANK": 1.6, "BANKNIFTY": 1.2, "FINNIFTY": 0.9, "METAL": 0.6, "IT": -1.8, "REALTY": -1.4, "AUTO": -0.8}
    sym_sec = {}
    for sec, sl in SECTORS_FNO.items():
        for s in sl:
            if s not in sym_sec:
                sym_sec[s] = sec

    rows = []
    demo_intraday = {}
    times = pd.date_range("09:15", "15:29", freq="1min").strftime("%H:%M").tolist()
    for sym in all_syms:
        bias = sec_bias.get(sym_sec.get(sym, ""), rng.uniform(-0.8, 0.8))
        c_open = round(float(rng.uniform(120, 3200)), 2)
        pct = round(bias + float(rng.normal(0, 1.1)), 2)
        c_ltp = round(c_open * (1 + pct / 100.0), 2)
        rvol = round(float(rng.uniform(0.75, 2.85)), 2)
        nrvol = round(pct * rvol, 2)
        oi_pct = round(float(rng.uniform(-4.5, 8.5)), 2)
        if pct > 0 and oi_pct > 0:
            act = "Long Buildup"
        elif pct > 0:
            act = "Short Covering"
        elif pct < 0 and oi_pct > 0:
            act = "Short Buildup"
        else:
            act = "Long Unwinding"
        rows.append({"Symbol": sym, "Cash Open": c_open, "Cash LTP": c_ltp, "% Chg (Open)": pct, "Cash RVOL": rvol, "Net RVOL": nrvol, "Fut OI %": oi_pct, "OI Action": act, "_turnover": c_ltp * float(rng.uniform(1e5, 9e6))})
        steps = rng.normal(pct / len(times), 0.08, size=len(times))
        closes = c_open * (1 + np.cumsum(steps) / 100.0)
        vols = rng.integers(1000, 15000, size=len(times))
        demo_intraday[sym] = pd.DataFrame({"hhmm": times, "c": closes, "cum_v": np.cumsum(vols)})
    return pd.DataFrame(rows), demo_intraday
def render_dashboard():
    now_ist = get_ist_now()
    mkt_live = is_market_open(now_ist) if data_mode == "🔴 Live Upstox API" else False

    if data_mode == "🧪 Demo Mode (सिम्युलेटेड)":
        st.info("🧪 *Demo Mode चालू है* — सभी 23 सेक्टर्स, 5m कैंडल और Correlation ग्राफ़ सिम्युलेटेड डेटा पर चल रहे हैं।")
        df_live, fallback_intraday = generate_demo_data()
        cash_20d_profile = {}
    else:
        if mkt_live:
            st.success(f"🟢 LIVE मार्केट चालू (शुद्ध कैश + Today Open से गणना) — समय: {now_ist.strftime('%H:%M:%S')} IST")
        else:
            st.warning(f"🔒 मार्केट बंद (3:30 PM Auto-Freeze डेटा) — समय: {now_ist.strftime('%H:%M:%S')} IST")

        valid_fno, cash_key_map, fut_key_map, _ = get_upstox_instruments()
        cash_20d_profile, fallback_intraday = build_cash_20d_profile(tuple(valid_fno), tuple(cash_key_map.items()), now_ist.strftime("%Y-%m-%d"), access_token[:10])
        cash_quotes = fetch_live_quotes([cash_key_map[s] for s in valid_fno])
        fut_quotes = fetch_live_quotes([fut_key_map[s] for s in valid_fno])
        cur_hhmm = now_ist.strftime("%H:%M") if mkt_live else "15:29"
        cur_hhmm = "09:15" if cur_hhmm < "09:15" else ("15:29" if cur_hhmm > "15:29" else cur_hhmm)

        rows = []
        for sym in valid_fno:
            cq = cash_quotes.get(cash_key_map[sym], dict())
            fq = fut_quotes.get(fut_key_map[sym], dict())
            ohlc = cq.get("ohlc", dict())
            cash_open = float(ohlc.get("open", 0.0) or 0.0)
            cash_ltp = float(cq.get("last_price", 0.0) or 0.0)
            cash_vol = float(cq.get("volume", 0.0) or 0.0)
            if cash_open <= 0:
                cash_open = cash_ltp
            pct_from_open = ((cash_ltp - cash_open) / cash_open * 100.0) if cash_open > 0 else 0.0
            hist_avg = get_nearest_hist_avg(cash_20d_profile.get(sym, dict()), cur_hhmm)
            cash_rvol = (cash_vol / hist_avg) if hist_avg > 0 else 1.0
            net_rvol = pct_from_open * cash_rvol

            curr_oi = float(fq.get("oi", 0.0) or 0.0)
            prev_oi = float(fq.get("prev_oi", 0.0) or 0.0)
            if prev_oi <= 0:
                prev_oi = float(fq.get("oi_day_low", 0.0) or 0.0)
            fut_oi_pct = ((curr_oi - prev_oi) / prev_oi * 100.0) if prev_oi > 0 else 0.0
            oi_action = "Long Buildup" if (pct_from_open > 0 and fut_oi_pct > 0) else ("Short Covering" if pct_from_open > 0 else ("Short Buildup" if (pct_from_open < 0 and fut_oi_pct > 0) else ("Long Unwinding" if pct_from_open < 0 else "Neutral")))
            rows.append({"Symbol": sym, "Cash Open": round(cash_open, 2), "Cash LTP": round(cash_ltp, 2), "% Chg (Open)": round(pct_from_open, 2), "Cash RVOL": round(cash_rvol, 2), "Net RVOL": round(net_rvol, 2), "Fut OI %": round(fut_oi_pct, 2), "OI Action": oi_action, "_turnover": cash_ltp * cash_vol})
        df_live = pd.DataFrame(rows)
        sector_stats = []
    sector_fno_clean = {}
    sector_stats = []
    valid_set = set(df_live["Symbol"])
    sec =""
    sectors_map = SECTORS_FNO if (isinstance(SECTORS_FNO, dict) and len(SECTORS_FNO) > 0) else {"NIFTY": list(valid_set)}
    for sec, sym_list in sectors_map.items():
        clean_syms = [s for s in sym_list if s in valid_set]
        sector_fno_clean[sec] = clean_syms
        sub = df_live[df_live["Symbol"].isin(clean_syms)]
        avg_nr = round(float(sub["Net RVOL"].mean()), 2) if not sub.empty else 0.0
        avg_pc = round(float(sub["% Chg (Open)"].mean()), 2) if not sub.empty else 0.0
        sector_stats.append({"Sector": sec, "Avg Net RVOL": avg_nr, "Avg % Chg": avg_pc, "Count": len(clean_syms)})
        sec_df = pd.DataFrame(sector_stats).sort_values("Avg Net RVOL", ascending=False).reset_index(drop=True)
        st.subheader(f"📊 सभी {len(sec_df)} सेक्टर्स रैंकिंग (Today Open से Cash Net RVOL के आधार पर)")
        fig_bar = go.Figure(go.Bar(x=sec_df["Sector"], y=sec_df["Avg Net RVOL"], marker_color=["#00C853" if x >= 0 else "#FF1744" for x in sec_df["Avg Net RVOL"]], text=sec_df["Avg Net RVOL"].apply(lambda v: f"{v:+.2f}x"), textposition="outside"))
        fig_bar.update_layout(height=360, margin=dict(l=10, r=10, t=25, b=40), plot_bgcolor="#131722", paper_bgcolor="#131722", font=dict(color="#E0E0E0"), xaxis_tickangle=-35)
        st.plotly_chart(fig_bar, use_container_width=True)
        st.divider()
    
        col_s1, col_s2 = st.columns([1.2, 2.8])
        with col_s1:
            selected_sector = st.selectbox("🔍 सेक्टर चुनें:", sec_df["Sector"].tolist(), index=0)
    
        sec_syms = sector_fno_clean.get(selected_sector, [])
        sub_sec = df_live[df_live["Symbol"].isin(sec_syms)].copy()
        total_sec_turn = sub_sec["_turnover"].sum()
        sub_sec["Weightage %"] = (sub_sec["_turnover"] / total_sec_turn * 100.0).round(2) if total_sec_turn > 0 else (round(100.0 / len(sub_sec), 2) if len(sub_sec) > 0 else 0.0)
    
        with col_s2:
            slot_options = ["🔴 LIVE (अभी तक का कुल)"]
            t_cur = datetime.strptime("09:15", "%H:%M")
            while t_cur <= datetime.strptime("15:25", "%H:%M"):
                slot_options.append(t_cur.strftime("%H:%M"))
                t_cur += timedelta(minutes=5)
            selected_slot = st.selectbox("⏱️ समय स्लॉट चुनें (5-मिनट कैंडल विश्लेषण):", slot_options, index=0,key="main_slot_select")
    
        def style_table(df_show):
            def color_val(val):
                if isinstance(val, (int, float)):
                    return "color: #00E676; font-weight: bold;" if val > 0 else ("color: #FF5252; font-weight: bold;" if val < 0 else "")
                return ""
            def color_oi(val):
                return {"Long Buildup": "color: #00E676; font-weight: bold;", "Short Buildup": "color: #FF5252; font-weight: bold;", "Short Covering": "color: #69F0AE;", "Long Unwinding": "color: #FF8A80;"}.get(val, "")
            fmt_dict = {"Cash Open": "₹{:.2f}", "Cash LTP": "₹{:.2f}", "Slot Price": "₹{:.2f}", "% Chg (Open)": "{:+.2f}%", "Cash RVOL": "{:.2f}x", "Net RVOL": "{:+.2f}x", "5m Net RVOL Chg": "{:+.2f}x", "Weightage %": "{:.2f}%", "Fut OI %": "{:+.2f}%"}
            active_fmt = {k: v for k, v in fmt_dict.items() if k in df_show.columns}
            num_cols = [c for c in ["% Chg (Open)", "Cash RVOL", "Net RVOL", "5m Net RVOL Chg", "Fut OI %"] if c in df_show.columns]
            styler = df_show.style.format(active_fmt).map(color_val, subset=num_cols)
            return styler.map(color_oi, subset=["OI Action"]) if "OI Action" in df_show.columns else styler
    
        if selected_slot == "🔴 LIVE (अभी तक का कुल)":
            sub_sec = sub_sec.sort_values("Net RVOL", ascending=False).reset_index(drop=True)
            disp_cols = ["Symbol", "Cash Open", "Cash LTP", "% Chg (Open)", "Cash RVOL", "Net RVOL", "Weightage %", "Fut OI %", "OI Action"]
            st.markdown(f"### 📋 {selected_sector} सेक्टर के सभी {len(sub_sec)} F&O स्टॉक्स (Net RVOL के अनुसार रैंक)")
            st.dataframe(style_table(sub_sec[disp_cols]), use_container_width=True, height=420)
        else:
            radio_mode = st.radio("📊 5-मिनट कैंडल मोड चुनें:", ["सिर्फ उस 5-मिनट कैंडल का बदलाव", "09:15 से उस समय तक का कुल Net RVOL", "🔥 डबल कन्फ़र्मेशन (सुबह से लीडर + ताज़ा 5m तेज़)"], horizontal=True)
            if data_mode == "🔴 Live Upstox API":
                _, cash_key_map, _, _ = get_upstox_instruments()
                intraday_map = fetch_today_intraday_cash(tuple(sec_syms), tuple(cash_key_map.items()), int(time.time() // 15) if mkt_live else 0)
                if not intraday_map:
                    intraday_map = fallback_intraday
            else:
                intraday_map = fallback_intraday
    
            slot_end_str = (datetime.strptime(selected_slot, "%H:%M") + timedelta(minutes=4)).strftime("%H:%M")
            prev_end_str = (datetime.strptime(selected_slot, "%H:%M") - timedelta(minutes=1)).strftime("%H:%M")
            slot_rows = []
            for _, r in sub_sec.iterrows():
                sym = r["Symbol"]
                cdf = intraday_map.get(sym, pd.DataFrame())
                c_open, c_price, c_rvol, cum_nrvol, prev_nrvol = r["Cash Open"], r["Cash LTP"], 1.0, 0.0, 0.0
                if not cdf.empty:
                    sub_c = cdf[cdf["hhmm"] <= slot_end_str]
                    if not sub_c.empty:
                        lr = sub_c.iloc[-1]
                        c_price, c_vol = float(lr["c"]), float(lr["cum_v"])
                        pct_o = ((c_price - c_open) / c_open * 100.0) if c_open > 0 else 0.0
                        h_avg = get_nearest_hist_avg(cash_20d_profile.get(sym, {}), slot_end_str)
                        c_rvol = (c_vol / h_avg) if h_avg > 0 else r["Cash RVOL"]
                        cum_nrvol = pct_o * c_rvol
                    if selected_slot > "09:15":
                        sub_p = cdf[cdf["hhmm"] <= prev_end_str]
                        if not sub_p.empty:
                            pr = sub_p.iloc[-1]
                            p_price, p_vol = float(pr["c"]), float(pr["cum_v"])
                            p_pct = ((p_price - c_open) / c_open * 100.0) if c_open > 0 else 0.0
                            p_avg = get_nearest_hist_avg(cash_20d_profile.get(sym, {}), prev_end_str)
                            p_rvol = (p_vol / p_avg) if p_avg > 0 else r["Cash RVOL"]
                            prev_nrvol = p_pct * p_rvol
                slot_rows.append({"Symbol": sym, "Cash Open": c_open, "Slot Price": round(c_price, 2), "% Chg (Open)": round(((c_price - c_open) / c_open * 100.0) if c_open > 0 else 0.0, 2), "Cash RVOL": round(c_rvol, 2), "Net RVOL": round(cum_nrvol, 2), "5m Net RVOL Chg": round(cum_nrvol - prev_nrvol, 2), "Weightage %": r["Weightage %"], "Fut OI %": r["Fut OI %"], "OI Action": r["OI Action"]})
            sdf = pd.DataFrame(slot_rows)
            if radio_mode == "सिर्फ उस 5-मिनट कैंडल का बदलाव":
                sdf = sdf.sort_values("5m Net RVOL Chg", ascending=False).reset_index(drop=True)
            elif radio_mode == "09:15 से उस समय तक का कुल Net RVOL":
                sdf = sdf.sort_values("Net RVOL", ascending=False).reset_index(drop=True)
            else:
                sdf["Combo"] = sdf["Net RVOL"].rank(ascending=True) + sdf["5m Net RVOL Chg"].rank(ascending=True)
                sdf = sdf.sort_values(["Combo", "5m Net RVOL Chg"], ascending=[False, False]).reset_index(drop=True).drop(columns=["Combo"])
            st.dataframe(style_table(sdf[["Symbol", "Cash Open", "Slot Price", "% Chg (Open)", "Cash RVOL", "Net RVOL", "5m Net RVOL Chg", "Weightage %", "Fut OI %", "OI Action"]]), use_container_width=True, height=420)
    
        st.divider()
        all_sector_syms = {s for sl in sector_fno_clean.values() for s in sl}
        other_df = df_live[~df_live["Symbol"].isin(all_sector_syms)].sort_values("Net RVOL", ascending=False).reset_index(drop=True)
        st.subheader(f"📦 अन्य F&O स्टॉक्स — जो किसी भी 23 सेक्टर में नहीं आते ({len(other_df)} स्टॉक्स)")
        st.dataframe(style_table(other_df[["Symbol", "Cash Open", "Cash LTP", "% Chg (Open)", "Cash RVOL", "Net RVOL", "Fut OI %", "OI Action"]]), use_container_width=True, height=340)
    
        st.divider()
        st.subheader("🕸️ Sector Correlation — साथ चलने वाले और उल्टे चलने वाले सेक्टर्स (0.45+ Strong Links)")
        c_mode1, c_mode2 = st.columns([1.2, 2.8])
        with c_mode1:
            corr_mode = st.radio("Correlation मोड:", ["vs Nifty (शुद्ध रिश्तेदारी)", "Raw (सीधी चाल)"], horizontal=True)
        with c_mode2:
            min_corr = st.slider("न्यूनतम Correlation फ़िल्टर (डिफ़ॉल्ट 0.45):", 0.30, 0.80, 0.45, 0.05)
    
        sec_names = sec_df["Sector"].tolist()
        sec_pct_map = dict(zip(sec_df["Sector"], sec_df["Avg % Chg"]))
        rep_syms = sorted(list({sector_fno_clean[s][0] for s in sec_names if len(sector_fno_clean.get(s, [])) > 0}))
        if data_mode == "🔴 Live Upstox API":
            _, cash_key_map, _, _ = get_upstox_instruments()
            rep_intraday = fetch_today_intraday_cash(tuple(rep_syms), tuple(cash_key_map.items()), int(time.time() // 30) if mkt_live else 0)
            if not rep_intraday:
                rep_intraday = fallback_intraday
        else:
            rep_intraday = fallback_intraday
    
        ret_dict = {}
        for sec in sec_names:
            s_list = sector_fno_clean.get(sec, [])
            if s_list:
                cdf = rep_intraday.get(s_list[0], pd.DataFrame())
                if not cdf.empty and len(cdf) >= 10:
                    ret_dict[sec] = cdf.iloc[::5]["c"].pct_change().fillna(0.0).values
    
        valid_secs = [s for s in sec_names if s in ret_dict]
        links = []
        if len(valid_secs) >= 4:
            min_len = min(len(ret_dict[s]) for s in valid_secs)
            if min_len >= 3:
                mat = pd.DataFrame({s: ret_dict[s][-min_len:] for s in valid_secs})
                if corr_mode.startswith("vs Nifty") and "NIFTY" in mat.columns:
                    n_col = mat["NIFTY"].values
                    for c in mat.columns:
                        if c != "NIFTY":
                            mat[c] = mat[c].values - n_col
                corr_mat = mat.corr().fillna(0.0)
                for i in range(len(valid_secs)):
                    for j in range(i + 1, len(valid_secs)):
                        val = float(corr_mat.loc[valid_secs[i], valid_secs[j]])
                        if abs(val) >= min_corr and not math.isnan(val):
                            links.append((valid_secs[i], valid_secs[j], round(val, 2)))
    
        links = sorted(links, key=lambda x: abs(x[2]), reverse=True)[:36]
        n_nodes = len(sec_names)
        angles = np.linspace(0, 2 * np.pi, n_nodes, endpoint=False)
        node_x, node_y = np.cos(angles), np.sin(angles)
        pos_map = {sec_names[i]: (node_x[i], node_y[i]) for i in range(n_nodes)}
    
        fig_chord = go.Figure()
        for s1, s2, val in links:
            if s1 in pos_map and s2 in pos_map:
                x0, y0 = pos_map[s1]
                x1, y1 = pos_map[s2]
                t_vals = np.linspace(0, 1, 25)
                bx = (1 - t_vals) * 2 * x0 + t_vals * 2 * x1
                by = (1 - t_vals) * 2 * y0 + t_vals * 2 * y1
                line_col = "rgba(41, 121, 255, 0.55)" if val > 0 else "rgba(255, 110, 64, 0.60)"
                fig_chord.add_trace(go.Scatter(x=bx, y=by, mode="lines", line=dict(color=line_col, width=max(1.5, abs(val) * 6.0)), hoverinfo="text", text=f"{s1} ↔️ {s2}: {val:+.2f}", showlegend=False))
    
        fig_chord.add_trace(go.Scatter(x=node_x, y=node_y, mode="markers+text", marker=dict(size=14, color=["#00C853" if sec_pct_map.get(s, 0.0) >= 0 else "#FF5252" for s in sec_names], line=dict(width=1.5, color="#FFFFFF")), text=[f"{s} ({sec_pct_map.get(s, 0.0):+.2f}%)" for s in sec_names], textposition="top center", textfont=dict(size=10, color="#E0E0E0"), hoverinfo="text", showlegend=False))
        fig_chord.update_layout(height=540, margin=dict(l=40, r=40, t=30, b=30), plot_bgcolor="#131722", paper_bgcolor="#131722", xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-1.35, 1.35]), yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-1.25, 1.25]))
        st.plotly_chart(fig_chord, use_container_width=True)
    
        col_l1, col_l2 = st.columns(2)
        with col_l1:
            st.markdown("#### 🔵 MOVING TOGETHER (साथ चलने वाले)")
            pos_links = [x for x in links if x[2] > 0]
            for s1, s2, v in pos_links[:12]:
                st.markdown(f"- *{s1}* : *{s2}* ➔ {v:+.2f}")
            if not pos_links:
                st.caption("अभी 0.45+ वाला कोई पॉजिटिव लिंक नहीं है।")
        with col_l2:
            st.markdown("#### 🟠 MOVING APART (उल्टी दिशा में चलने वाले)")
            neg_links = [x for x in links if x[2] < 0]
            for s1, s2, v in neg_links[:12]:
                st.markdown(f"- *{s1}* : *{s2}* ➔ {v:+.2f}")
            if not neg_links:
                st.caption("अभी -0.45 से ज़्यादा नेगेटिव लिंक नहीं है।")
    
        if mkt_live:
            time.sleep(15)
            st.rerun()

render_dashboard()
