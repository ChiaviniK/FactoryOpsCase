import streamlit as st
import pandas as pd
import numpy as np
import time
import plotly.graph_objects as go
from datetime import datetime

# --- Configuração "Industrial SCADA" ---
st.set_page_config(page_title="FactoryOps 4.0", page_icon="🏭", layout="wide")

st.markdown("""
<style>
    /* Tema Industrial Dark/Warning */
    .stApp { background-color: #121212; color: #e0e0e0; }
    h1, h2, h3 { color: #ffa500 !important; font-family: 'Roboto Condensed', sans-serif; text-transform: uppercase; }
    
    /* Metrics estilo CLP */
    div[data-testid="stMetric"] {
        background-color: #1e1e1e;
        border-left: 5px solid #ffa500;
        padding: 10px;
    }
    div[data-testid="stMetricValue"] { font-family: 'Courier New', monospace; color: #00ff00; }
    
    /* Botão de Emergência */
    .stButton>button {
        border-radius: 0px; font-weight: bold; text-transform: uppercase;
    }
</style>
""", unsafe_allow_html=True)

# --- ENGINE FÍSICA (SIMULADOR DE DIGITAL TWIN) ---

if 'maquina_state' not in st.session_state:
    st.session_state['maquina_state'] = {
        'health': 100.0,      # 100% = Nova, 0% = Quebrada
        'cycles': 0,
        'degradation_rate': 0.0, # Começa saudável
        'history': pd.DataFrame(columns=['timestamp', 'vibration', 'temperature', 'rpm', 'status'])
    }

def gerar_telemetria():
    state = st.session_state['maquina_state']
    
    # Degradação da saúde se houver falha injetada
    state['health'] -= state['degradation_rate']
    if state['health'] < 0: state['health'] = 0
    
    # FÍSICA DO MOTOR:
    # Quanto menor a saúde, maior a vibração (Exponencial) e temperatura
    inv_health = (100 - state['health'])
    
    # Vibração Base (20Hz) + Ruído + Fator de Dano (Cresce exponencialmente)
    vibration = 20 + np.random.normal(0, 2) + (inv_health ** 1.5) * 0.05
    
    # Temperatura Base (60°C) + Aquecimento por atrito (Linear inverso à saúde)
    temperature = 60 + np.random.normal(0, 1) + (inv_health * 0.8)
    
    # RPM (Cai levemente quando a máquina está "pesada/quebrando")
    rpm = 3500 + np.random.normal(0, 50) - (inv_health * 5)
    
    # Status Label
    if state['health'] > 80: status = "NORMAL"
    elif state['health'] > 40: status = "WARNING"
    else: status = "CRITICAL"
    
    new_data = {
        'timestamp': datetime.now(),
        'vibration': vibration,
        'temperature': temperature,
        'rpm': rpm,
        'status': status
    }
    
    # Mantém histórico curto para o gráfico (últimos 200 pontos)
    state['history'] = pd.concat([state['history'], pd.DataFrame([new_data])], ignore_index=True).tail(200)
    state['cycles'] += 1
    
    return new_data

# --- INTERFACE GRÁFICA ---

with st.sidebar:
    st.title("🏭 KUKA ROBOTICS #04")
    st.image("https://img.icons8.com/dusk/96/industrial-robot.png", width=80)
    st.markdown("---")
    st.header("CONTROLE DE OPERAÇÃO")
    
    # Botões de Simulação
    if st.button("🟢 INICIAR CICLO NORMAL"):
        st.session_state['maquina_state']['health'] = 100.0
        st.session_state['maquina_state']['degradation_rate'] = 0.0
        st.toast("Máquina Resetada. Operação Normal.")
        
    if st.button("🔴 INJETAR FALHA DE ROLAMENTO"):
        st.session_state['maquina_state']['degradation_rate'] = 0.5 # Perde 0.5% de saúde por tick
        st.toast("⚠️ ALERTA: Rolamento danificado! Degradação iniciada.", icon="🔥")
    
    st.markdown("---")
    st.info("O objetivo é detectar a anomalia na vibração ANTES que a saúde chegue a 0%.")

# Loop de Atualização Automática (Simula Real-Time)
telemetria = gerar_telemetria()
df = st.session_state['maquina_state']['history']
health = st.session_state['maquina_state']['health']

# --- HEADER DASHBOARD ---
st.title("PAINEL DE MANUTENÇÃO PREDITIVA")
c1, c2, c3, c4 = st.columns(4)

c1.metric("SAÚDE DA MÁQUINA", f"{health:.1f}%", f"{-st.session_state['maquina_state']['degradation_rate']}%")
c2.metric("VIBRAÇÃO (Eixo Z)", f"{telemetria['vibration']:.2f} Hz", delta_color="inverse")
c3.metric("TEMPERATURA (Núcleo)", f"{telemetria['temperature']:.1f} °C", delta_color="inverse")
c4.metric("ROTAÇÃO", f"{int(telemetria['rpm'])} RPM")

# --- VISUALIZAÇÃO AVANÇADA ---

# 1. Gráfico de Gauge (Velocímetro de Saúde)
fig_gauge = go.Figure(go.Indicator(
    mode = "gauge+number",
    value = health,
    domain = {'x': [0, 1], 'y': [0, 1]},
    title = {'text': "INTEGRIDADE DO SISTEMA"},
    gauge = {
        'axis': {'range': [None, 100]},
        'bar': {'color': "darkblue"},
        'steps': [
            {'range': [0, 40], 'color': "red"},
            {'range': [40, 80], 'color': "orange"},
            {'range': [80, 100], 'color': "green"}],
    }
))
fig_gauge.update_layout(height=250, margin={'t':0,'b':0}, paper_bgcolor="#121212", font={'color': "white"})

# 2. Gráfico de Anomalia (Linha do Tempo) - CORRIGIDO AQUI
fig_line = go.Figure()
fig_line.add_trace(go.Scatter(x=df['timestamp'], y=df['vibration'], name='Vibração (Hz)', line=dict(color='#00ff00')))
fig_line.add_trace(go.Scatter(x=df['timestamp'], y=df['temperature'], name='Temperatura (°C)', line=dict(color='#ff5500'), yaxis='y2'))

# Layout Corrigido (Sintaxe segura para Eixo Duplo)
fig_line.update_layout(
    title="Análise Espectral (Vibração x Temperatura)",
    xaxis_title="Tempo Real",
    # Eixo Y Principal (Vibração)
    yaxis=dict(
        title=dict(text="Vibração (Hz)", font=dict(color="#00ff00"))
    ),
    # Eixo Y Secundário (Temperatura)
    yaxis2=dict(
        title=dict(text="Temperatura (°C)", font=dict(color="#ff5500")),
        overlaying='y',
        side='right'
    ),
    template="plotly_dark",
    height=400
)

# Layout de Colunas
col_g1, col_g2 = st.columns([1, 3])
with col_g1:
    st.plotly_chart(fig_gauge, use_container_width=True)
with col_g2:
    st.plotly_chart(fig_line, use_container_width=True)

# --- ÁREA DE DOWNLOAD (INTEGRAÇÃO) ---
st.markdown("---")
st.subheader("📡 CONECTIVIDADE SCADA")
st.caption("Acesse os dados brutos para alimentar o modelo de Machine Learning.")
st.download_button("📥 BAIXAR LOG JSON (ETL)", df.to_json(orient='records'), "sensor_log.json", "application/json")

# Auto-Refresh (Hack para simular loop infinito no Streamlit)
time.sleep(1) 
st.rerun()
