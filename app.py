import streamlit as st
import json
import os
import pandas as pd
from datetime import datetime

# --- KONFIGURACE A DATA ---
DB_FILE = "finance_db.json"

def nacti_data():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"nastaveni": {}, "zustatky": {}, "historie": []}

def uloz_data(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

if 'data' not in st.session_state:
    st.session_state.data = nacti_data()

data = st.session_state.data

# --- HLAVNÍ ROZHRANÍ ---
st.set_page_config(page_title="Moje Finance", layout="wide")
st.title("💰 Osobní Pokladník")

# Sidebar pro nastavení
st.sidebar.header("⚙️ Nastavení složek")
with st.sidebar.expander("Editovat složky a %"):
    st.write("Formát: Název:Procenta")
    aktualni_nastaveni = "\n".join([f"{s}:{p}" for s, p in data["nastaveni"].items()])
    nove_text = st.text_area("Seznam složek", value=aktualni_nastaveni, height=200)
    
    if st.button("Uložit nastavení"):
        nove_nastaveni = {}
        nove_zustatky = data["zustatky"]
        try:
            for radek in nove_text.strip().split("\n"):
                if ":" in radek:
                    n, p = radek.split(":")
                    n, p = n.strip(), float(p.strip())
                    nove_nastaveni[n] = p
                    if n not in nove_zustatky: nove_zustatky[n] = 0.0
            
            data["nastaveni"] = nove_nastaveni
            data["zustatky"] = {s: nove_zustatky[s] for s in nove_nastaveni}
            uloz_data(data)
            st.success("Nastavení uloženo!")
            st.rerun()
        except:
            st.error("Chybný formát!")

# --- HLAVNÍ PANEL ---
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("🏦 Celkový příjem (Automaticky)")
    prijem_castka = st.number_input("Zadej částku k rozdělení", min_value=0.0, step=100.0, key="auto_prijem")
    if st.button("Rozdělit podle procent"):
        if data["nastaveni"]:
            for s, p in data["nastaveni"].items():
                pridavek = prijem_castka * (p / 100)
                data["zustatky"][s] += pridavek
            
            zaznam = {"datum": datetime.now().strftime("%d.%m.%Y %H:%M"), "typ": "AUTO-PŘÍJEM", "slozka": "Všechny", "castka": prijem_castka}
            data["historie"].append(zaznam)
            uloz_data(data)
            st.success(f"Rozděleno {prijem_castka} Kč")
            st.rerun()
        else:
            st.warning("Nejdříve nastav složky.")

with col2:
    st.subheader("⚖️ Manuální úprava (Jedna složka)")
    if data["zustatky"]:
        vybrana_slozka = st.selectbox("Vyber složku", list(data["zustatky"].keys()))
        uprava_castka = st.number_input("Částka", min_value=0.0, step=10.0, key="manual_uprava")
        
        c1, c2 = st.columns(2)
        with c1:
            if st.button("➕ Přidat do složky", use_container_width=True):
                data["zustatky"][vybrana_slozka] += uprava_castka
                zaznam = {"datum": datetime.now().strftime("%d.%m.%Y %H:%M"), "typ": "MANUÁL-PŘÍJEM", "slozka": vybrana_slozka, "castka": uprava_castka}
                data["historie"].append(zaznam)
                uloz_data(data)
                st.rerun()
        with c2:
            if st.button("➖ Odečíst (Výdaj)", use_container_width=True):
                data["zustatky"][vybrana_slozka] -= uprava_castka
                zaznam = {"datum": datetime.now().strftime("%d.%m.%Y %H:%M"), "typ": "VÝDAJ", "slozka": vybrana_slozka, "castka": -uprava_castka}
                data["historie"].append(zaznam)
                uloz_data(data)
                st.rerun()
    else:
        st.info("Zatím nemáš žádné složky.")

st.divider()

# Zobrazení stavů
st.subheader("📊 Aktuální zůstatky")
if data["zustatky"]:
    # Vytvoříme mřížku pro metriky
    mrizka = st.columns(min(len(data["zustatky"]), 4))
    for i, (slozka, zustatek) in enumerate(data["zustatky"].items()):
        mrizka[i % 4].metric(
            label=f"{slozka} ({data['nastaveni'].get(slozka, 0)}%)", 
            value=f"{zustatek:,.2f} Kč"
        )
else:
    st.write("Nastav složky v bočním panelu ⬅️")

# Historie
st.divider()
st.subheader("📜 Historie transakcí")
if data["historie"]:
    df = pd.DataFrame(data["historie"]).iloc[::-1]
    st.dataframe(df, use_container_width=True, hide_index=True)
    if st.button("🗑️ Vymazat historii"):
        if st.checkbox("Opravdu smazat vše?"):
            data["historie"] = []
            uloz_data(data)
            st.rerun()
