import streamlit as st
import simpy
import random
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from dataclasses import dataclass

# ============================
# 💜 DARK PURPLE THEME
# ============================
st.set_page_config(page_title="💜 Purple Piket Dashboard", layout="wide")

st.markdown("""
<style>
    .main {
        background-color: #1E1B2E;
        color: white;
    }
    h1, h2, h3 {
        color: #C084FC;
        font-weight: 700;
    }
    div[data-testid="metric-container"] {
        background: linear-gradient(145deg,#2A2140,#32285C);
        border: 1px solid #6D28D9;
        padding: 15px;
        border-radius: 18px;
        text-align: center;
        box-shadow: 0px 4px 20px rgba(139,92,246,0.4);
    }
    div[data-testid="stSidebar"] {
        background-color: #2A2140;
    }
    .stButton>button {
        border-radius: 12px;
        background: linear-gradient(90deg,#7C3AED,#C084FC);
        color: white;
        font-weight: bold;
        border: none;
    }
    .stButton>button:hover {
        background: linear-gradient(90deg,#6D28D9,#A855F7);
    }
</style>
""", unsafe_allow_html=True)


# ============================
# ⚙️ CONFIG
# ============================
@dataclass
class Config:
    JUMLAH_MEJA: int = 60
    LAUK_SPEED: float = 0.8
    ANGKUT_SPEED: float = 0.5
    NASI_SPEED: float = 0.8
    START_TIME: str = "07:00"


# ============================
# 🔁 SIMULATION MODEL
# ============================
class PiketSimulasi:
    def __init__(self, config: Config):
        self.config = config
        self.env = simpy.Environment()

        self.petugas_lauk = simpy.Resource(self.env, capacity=2)
        self.petugas_angkut = simpy.Resource(self.env, capacity=3)
        self.petugas_nasi = simpy.Resource(self.env, capacity=2)

        self.data_hasil = []
        jam_split = self.config.START_TIME.split(":")
        self.start_dt = datetime(2024, 1, 1, int(jam_split[0]), int(jam_split[1]))

    def proses_meja(self, meja_id):
        with self.petugas_lauk.request() as req:
            yield req
            yield self.env.timeout(random.uniform(self.config.LAUK_SPEED - 0.2,
                                                  self.config.LAUK_SPEED + 0.2))

        with self.petugas_angkut.request() as req:
            yield req
            yield self.env.timeout(random.uniform(self.config.ANGKUT_SPEED - 0.1,
                                                  self.config.ANGKUT_SPEED + 0.1))

        with self.petugas_nasi.request() as req:
            yield req
            yield self.env.timeout(random.uniform(self.config.NASI_SPEED - 0.2,
                                                  self.config.NASI_SPEED + 0.2))

        self.data_hasil.append({
            "Meja": meja_id,
            "Waktu Selesai": self.env.now,
            "Jam Selesai": (self.start_dt + timedelta(
                minutes=self.env.now)).strftime("%H:%M:%S")
        })

    def run(self):
        for i in range(1, self.config.JUMLAH_MEJA + 1):
            self.env.process(self.proses_meja(i))
        self.env.run()
        return pd.DataFrame(self.data_hasil)


# ============================
# 🎛️ SIDEBAR
# ============================
with st.sidebar:
    st.header("💜 Kontrol Simulasi")
    target_durasi = st.slider("Target Durasi (Menit)", 15, 60, 25)
    st.caption("7 Petugas (2 Lauk, 3 Angkut, 2 Nasi)")
    run_btn = st.button("✨ Jalankan Simulasi")


# ============================
# 🖥️ DASHBOARD
# ============================
st.title("💜 Purple Monitoring Dashboard Piket")
st.write("Simulasi sistem piket dengan visual modern dark purple aesthetic.")

if run_btn:

    cfg = Config()
    sim = PiketSimulasi(cfg)
    df = sim.run().sort_values("Waktu Selesai")

    realisasi = df["Waktu Selesai"].max()
    selisih = target_durasi - realisasi

    # =======================
    # 📊 METRICS
    # =======================
    st.divider()
    m1, m2, m3, m4 = st.columns(4)

    m1.metric("🎯 Target", f"{target_durasi} Min")
    m2.metric("⏱ Realisasi", f"{realisasi:.2f} Min", f"{selisih:.2f}")
    m3.metric("📌 Status", "✅ TERPENUHI" if selisih >= 0 else "❌ MELAMPAUI")
    m4.metric("🍽 Total Meja", len(df))

    df["Interval"] = (df["Waktu Selesai"] // 5 * 5).astype(int)

    # =======================
    # 📈 ROW 1
    # =======================
    col1, col2 = st.columns(2)

    with col1:
        fig_line = px.line(
            df,
            x="Waktu Selesai",
            y="Meja",
            color_discrete_sequence=["#A855F7"],
            markers=True
        )
        fig_line.add_vline(x=target_durasi,
                           line_dash="dash",
                           line_color="red",
                           annotation_text="Target")
        st.plotly_chart(fig_line, use_container_width=True)

    with col2:
        dist_df = df.groupby("Interval").size().reset_index(name="Jumlah")
        fig_bar = px.bar(
            dist_df,
            x="Interval",
            y="Jumlah",
            color_discrete_sequence=["#7C3AED"]
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # =======================
    # 📊 ROW 2
    # =======================
    col3, col4 = st.columns(2)

    with col3:
        heatmap_matrix = np.array([dist_df["Jumlah"].values])
        fig_heatmap = px.imshow(
            heatmap_matrix,
            x=dist_df["Interval"],
            color_continuous_scale="Purples",
            aspect="auto"
        )
        st.plotly_chart(fig_heatmap, use_container_width=True)

    with col4:
        fig_pie = px.pie(
            dist_df,
            names="Interval",
            values="Jumlah",
            color_discrete_sequence=px.colors.sequential.Purples_r
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # =======================
    # 🎯 GAUGE
    # =======================
    st.subheader("Efisiensi Waktu")
    fig_gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=realisasi,
        gauge={
            "axis": {"range": [0, 80]},
            "bar": {"color": "#A855F7"},
            "steps": [
                {"range": [0, target_durasi], "color": "#312E81"},
                {"range": [target_durasi, 80], "color": "#4C1D95"},
            ]
        }
    ))
    st.plotly_chart(fig_gauge, use_container_width=True)

    with st.expander("📋 Detail Data Meja"):
        st.dataframe(df, use_container_width=True)

else:
    st.info("Klik tombol di sidebar untuk menjalankan simulasi 💜")
