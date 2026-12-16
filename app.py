import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import requests
import gzip
import json
import io
import plotly.graph_objects as go
from datetime import datetime, timedelta, time
from concurrent.futures import ThreadPoolExecutor

st.set_page_config(page_title="F&O Futures Time-of-Day RVOL Scanner", layout="wide")

st.markdown("""
<style>
[data-testid="stAppViewContainer"] * { opacity: 1 !important; transition: none !important; }
[data-testid="stStatusWidget"] { visibility: hidden !important; }
</style>
""", unsafe_allow_html=True)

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

def get_oi_interpretation(pct_chg, oi_chg_pct):
    if pct_chg > 0 and oi_chg_pct > 0:
        return "Long Buildup", "#00C853"
    elif pct_chg > 0 and oi_chg_pct < 0:
        return "Short Covering", "#29B6F6"
    elif pct_chg < 0 and oi_chg_pct > 0:
        return "Short Buildup", "#FF1744"
    elif pct_chg < 0 and oi_chg_pct < 0:
        return "Long Unwinding", "#FFA726"
    else:
        return "Neutral", "#9E9E9E"

@st.cache_data(ttl=86400)
def load_live_nse_sectors():
    csv_base = "https://www." + "niftyindices" + ".com/IndexConstituent/"
    hdrs = {"User-Agent": "Mozilla/5.0"}
    result = dict()
    for sec, csv_list in NSE_INDEX_EXACT.items():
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
        result[sec] = syms if syms else FALLBACK_SECTORS.get(sec, list())
    return result

SECTORS_FNO = load_live_nse_sectors()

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
        sym_col = 'asset_symbol' if 'asset_symbol' in fo_df.columns else 'underlying_symbol'
        exp_col = 'expiry' if 'expiry' in fo_df.columns else 'expire_at'
        fo_df = fo_df.sort_values(by=exp_col, ascending=True)
        fut_map = {}
        for sym, grp in fo_df.groupby(sym_col):
            keys = grp['instrument_key'].tolist()
            tsyms = grp['trading_symbol'].tolist()
            fut_map[str(sym).strip()] = {
                "near_key": keys[0],
                "near_tsym": tsyms[0],
                "next_key": keys[1] if len(keys) > 1 else None
            }
        return fut_map
    except Exception:
        return {}

@st.cache_data(ttl=22500)
def get_20d_futures_intraday_history(fut_map_tuple, token):
    headers = {"Authorization": f"Bearer {token.strip()}", "Accept": "application/json"}
    base_api = "https://api." + "upstox" + ".com/v2"
    end_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=35)).strftime("%Y-%m-%d")

    def fetch_single_symbol(item):
        sym, near_key, next_key = item
        candles = []
