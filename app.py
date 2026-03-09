import streamlit as st
import pandas as pd
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# CONFIGURACIÓN
SHEET_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vS7__Fygb4SSYsRgKr3skHRNTbEQk5Xsqg8iLma5zR4z-Ze2i5B7Wf_xF8AIVGLcZyGbm8Pu1J_hwG0/pub?gid=390973669&single=true&output=csv"

def limpiar_dinero(valor):
    if pd.isna(valor): return 0.0
    s = str(valor).replace('$', '').replace(',', '').strip()
    try:
        return float(s)
    except:
        return 0.0

@st.cache_data(ttl=300)
def cargar_y_limpiar_datos():
    # 1. Leer el CSV
    df = pd.read_csv(SHEET_URL)
    
    # 2. Si la primera fila es "Marca temporal" o similar, re-asignamos columnas
    if 'Marca temporal' in df.columns or df.iloc[0,0] == 'Marca temporal':
        # Buscamos la fila que contiene "Nombre del Cliente" para que sea el nuevo header
        for i in range(len(df)):
            if "Nombre del Cliente" in str(df.iloc[i].values):
                df.columns = df.iloc[i]
                df = df.iloc[i+1:].reset_index(drop=True)
                break

    # 3. Limpiar nombres de columnas (quitar espacios raros)
    df.columns = [str(c).strip() for c in df.columns]
    
    # 4. Convertir Fechas (manejando el formato con hora y sin hora)
    for col_fecha in ['Fecha de la Sesión', 'Fecha de entrega']:
        if col_fecha in df.columns:
            df[col_fecha] = pd.to_datetime(df[col_fecha], dayfirst=True, errors='coerce')

    # 5. Limpiar Montos
    cols_money = ['Monto Total de la Sesión', 'Monto Seña Pagada', 'Saldo a Pagar']
    for col in cols_money:
        if col in df.columns:
            df[col] = df[col].apply(limpiar_dinero)
            
    # 6. Eliminar filas vacías o de decoración
    df = df.dropna(subset=['Nombre del Cliente'])
    df = df[df['Nombre del Cliente'].str.contains('VER TABLERO', case=False) == False]
    
    return df

st.set_page_config(page_title="Gestión Estudio Fotografía", layout="wide", page_icon="📸")

try:
    df = cargar_y_limpiar_datos()
    hoy = datetime.now()
    
    st.title("📸 Control de Producción y Entregas")

    # --- MÉTRICAS ESTRATÉGICAS ---
    # Filtramos: Solo lo que NO esté entregado
    pendientes_df = df[df['Estado de la sesión'].str.contains('Pendiente|Reservado|Dar Fecha', na=False, case=False)]
    
    # Entregas para esta semana (vencen en los próximos 7 días)
    vencen_pronto = pendientes_df[
        (pendientes_df['Fecha de entrega'] <= hoy + timedelta(days=7)) & 
        (pendientes_df['Fecha de entrega'] >= hoy - timedelta(days=1))
    ]

    m1, m2, m3 = st.columns(3)
    m1.metric("Sesiones Pendientes", len(pendientes_df))
    m2.metric("Entregas esta semana ⚠️", len(vencen_pronto))
    m3.metric("Saldo por cobrar total", f"${pendientes_df['Saldo a Pagar'].sum():,.0f}")

    # --- SECCIÓN 1: ALERTAS DE VENCIMIENTO ---
    st.divider()
    st.subheader("⚠️ Próximos Vencimientos (7 días)")
    if not vencen_pronto.empty:
        # Formatear fecha para mostrar
        vencen_show = vencen_pronto.copy()
        vencen_show['Fecha de entrega'] = vencen_show['Fecha de entrega'].dt.strftime('%d/%m/%Y')
        st.dataframe(vencen_show[['Nombre del Cliente', 'Fecha de entrega', 'Tipo de Sesión', 'Saldo a Pagar']], use_container_width=True)
    else:
        st.success("No hay entregas urgentes registradas para los próximos 7 días.")

    # --- SECCIÓN 2: TODOS LOS PENDIENTES ---
    st.divider()
    st.subheader("🔎 Listado Completo de Sesiones Sin Entregar")
    
    # Filtro por tipo de sesión
    tipos = ['Todos'] + list(pendientes_df['Tipo de Sesión'].unique())
    seleccion = st.selectbox("Filtrar por tipo de sesión:", tipos)
    
    df_lista = pendientes_df.copy()
    if seleccion != 'Todos':
        df_lista = df_lista[df_lista['Tipo de Sesión'] == seleccion]
        
    df_lista['Fecha de entrega'] = df_lista['Fecha de entrega'].dt.strftime('%d/%m/%Y')
    st.dataframe(df_lista[['Nombre del Cliente', 'Tipo de Sesión', 'Fecha de entrega', 'Saldo a Pagar', 'Estado de la sesión', 'Observaciones']], use_container_width=True)

except Exception as e:
    st.error(f"Error en el procesamiento: {e}")
    st.info("Revisa que los encabezados del Google Sheets no tengan filas vacías arriba.")