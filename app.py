from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# PERSONALIZACIÓN: cambiá estos textos, colores y medidas a tu gusto.
TITULO = 'Dashboard Académico: Análisis de materias, cursadas y aprobación'
COLOR_ENCABEZADO = '#191a35'
COLOR_FONDO = '#f3f6f8'
COLOR_TARJETA = '#ffffff'
COLOR_TEXTO = '#20283a'
COLOR_GENERAL = '#f5a4a4'
COLOR_PRIMERA = '#58c99b'
COLOR_RECURSADA = '#7aaee8'
COLOR_LINEA_GENERAL = '#626ee9'
COLOR_LINEA_PRIMERA = '#ef805d'
COLOR_LINEA_RECURSADA = '#23ae91'
ALTURA_GRAFICOS = 355
LIMITE_DIFERENCIA = 8  # puntos porcentuales
CANTIDAD_MATERIAS = 9

st.set_page_config(page_title='Dashboard de materias', page_icon='📊', layout='wide', initial_sidebar_state='collapsed')
st.markdown(f'''<style>
.stApp {{background: {COLOR_FONDO}; color: {COLOR_TEXTO};}}
.block-container {{padding: 1.4rem 1.2rem 0.8rem; max-width: 1800px;}}
header[data-testid="stHeader"] {{background: transparent;}}
.dashboard-header {{background: {COLOR_ENCABEZADO}; color: white; text-align: center; padding: 0.7rem; border-radius: 8px; font-size: 1.35rem; font-weight: 700; margin-bottom: 0.6rem;}}
.kpi {{background: {COLOR_TARJETA}; border: 1px solid #e1e6eb; border-radius: 8px; padding: 0.75rem 0.85rem; min-height: 140px; height: 100%;}}
.kpi-label {{font-size: 0.79rem; color: #667085; line-height: 1.35;}}
.kpi-value {{font-size: 1.5rem; font-weight: 700; color: #168d83; margin-top: 0.2rem;}}
.kpi-detail {{font-size: 0.71rem; color: #667085;}}
.panel-title {{font-size: 0.98rem; font-weight: 700; color: {COLOR_TEXTO}; margin: 1rem 0 0.65rem; min-height: 1.5rem; line-height: 1.3;}}
[data-testid="stVerticalBlock"] {{gap: 0.55rem;}}
[data-testid="stHorizontalBlock"] {{gap: 0.7rem;}}
[data-testid="stPlotlyChart"] {{background: white; border: 1px solid #e5e9ed; border-radius: 8px;}}
</style>''', unsafe_allow_html=True)
BASE = Path(__file__).resolve().parent

@st.cache_data
def cargar_datos():
    return pd.read_csv(BASE / 'datos_agregados.csv'), pd.read_csv(BASE / 'materias_dashboard.csv')

def agrupar(datos, columnas):
    return datos.groupby(columnas, as_index=False, dropna=False)[['total', 'aprobadas', 'desaprobadas', 'suma_notas', 'cantidad_notas']].sum()

def porcentaje(datos):
    return 100 * datos['desaprobadas'] / datos['total'].where(datos['total'] > 0)

def tarjeta(titulo, valor, detalle, color="#168d83"):
    st.markdown(f'<div class="kpi"><div class="kpi-label">{titulo}</div><div class="kpi-value" style="color:{color}">{valor}</div><div class="kpi-detail">{detalle}</div></div>', unsafe_allow_html=True)

datos, materias = cargar_datos()
series = {}
for nombre, seleccionado in [('General', datos), ('1ra', datos[datos['convocatoria'] == '1ra']), ('Recursada', datos[datos['convocatoria'] == 'Recursada'])]:
    resumen = agrupar(seleccionado, ['materia_id']).set_index('materia_id')
    resumen['porcentaje'] = porcentaje(resumen)
    series[nombre] = resumen
comparacion = series['1ra'][['porcentaje']].rename(columns={'porcentaje':'primera'}).join(series['Recursada'][['porcentaje']].rename(columns={'porcentaje':'recursada'}), how='inner')
comparacion['diferencia'] = comparacion['recursada'] - comparacion['primera']
cumplen = comparacion[comparacion['diferencia'] > LIMITE_DIFERENCIA]
seleccion = cumplen.sort_values(['recursada', 'diferencia'], ascending=False).head(CANTIDAD_MATERIAS)

st.markdown(f'<div class="dashboard-header">{TITULO}</div>', unsafe_allow_html=True)

# Tarjetas de indicadores.
a, b, c, d = st.columns(4)
with a:
    tarjeta('Cantidad de materias con una diferencia significativa de desaprobación entre 1ra y Recursada', str(len(seleccion)), f'Materias mostradas con diferencia &gt; {LIMITE_DIFERENCIA} puntos porcentuales', color='#92a900')
with b:
    tarjeta('Porcentaje de disminución en la tasa de desaprobación explicada por el paso de los años.',
    '47,61%, '', color='#c49a00')
with c:
    st.markdown(f'''<div class="kpi"><div class="kpi-label">Materia más difícil según índice de dificultad</div>
    <div class="kpi-value" style="font-size:1.16rem; white-space:nowrap;">
    <span style="color:{COLOR_GENERAL}">M0248</span> · <span style="color:{COLOR_PRIMERA}">M0153</span> · <span style="color:{COLOR_RECURSADA}">M0232</span></div>
    <div class="kpi-detail">General · 1ra · Recursada</div></div>''', unsafe_allow_html=True)
with d:
    tarjeta('Tasa de aprobación', '92,69%', '', color='#d43b3b')

# En la parte inferior: dos gráficos y la tabla, uno al lado del otro.
izquierda, centro, derecha = st.columns([1.12, 1.12, 1])
with izquierda:
    st.markdown('<div class="panel-title">Desaprobación por materia</div>', unsafe_allow_html=True)
    if seleccion.empty:
        st.info('No hay materias que cumplan la condición.')
    else:
        fig = go.Figure()
        for nombre, color in [('General', COLOR_GENERAL), ('1ra', COLOR_PRIMERA), ('Recursada', COLOR_RECURSADA)]:
            valores = series[nombre].reindex(seleccion.index)
            fig.add_bar(x=seleccion.index, y=valores['porcentaje'], name=nombre, marker_color=color, customdata=valores[['desaprobadas', 'total']].to_numpy(), hovertemplate='Materia: %{x}<br>Desaprobadas / cursadas: %{customdata[0]:.0f} / %{customdata[1]:.0f}<br>Desaprobación: %{y:.1f}%<extra>%{fullData.name}</extra>')
        fig.update_layout(barmode='group', height=ALTURA_GRAFICOS, margin=dict(l=45,r=15,t=55,b=65), yaxis_title='Desaprobación', yaxis_ticksuffix='%', xaxis={'categoryorder':'array','categoryarray':seleccion.index.tolist(), 'tickangle':-45}, legend=dict(orientation='h', y=1.12, x=0), font=dict(size=10))
        st.plotly_chart(fig, use_container_width=True)
with centro:
    st.markdown('<div class="panel-title">Desaprobación por año y convocatoria</div>', unsafe_allow_html=True)
    fig = go.Figure()
    for nombre, seleccionado, color in [('General', datos, COLOR_LINEA_GENERAL), ('1ra', datos[datos['convocatoria'] == '1ra'], COLOR_LINEA_PRIMERA), ('Recursada', datos[datos['convocatoria'] == 'Recursada'], COLOR_LINEA_RECURSADA)]:
        resumen_anual = agrupar(seleccionado[seleccionado['anio_cursada'].between(2010, 2017)], ['anio_cursada']).sort_values('anio_cursada')
        fig.add_trace(go.Scatter(x=resumen_anual['anio_cursada'], y=porcentaje(resumen_anual), mode='lines+markers', name=nombre, line={'color':color}, customdata=resumen_anual[['desaprobadas', 'total']].to_numpy(), hovertemplate='Año: %{x:.0f}<br>Desaprobación: %{y:.1f}%<br>Desaprobadas: %{customdata[0]:.0f} de %{customdata[1]:.0f}<extra>%{fullData.name}</extra>'))
    fig.update_layout(height=ALTURA_GRAFICOS, margin=dict(l=45,r=15,t=55,b=50), xaxis_title='Año de cursada', xaxis=dict(tickmode='linear', tick0=2010, dtick=1), yaxis_title='Desaprobación', yaxis_ticksuffix='%', hovermode='x unified', legend=dict(orientation='h', y=1.12, x=0), font=dict(size=10))
    st.plotly_chart(fig, use_container_width=True)
with derecha:
    st.markdown('<div class="panel-title">Ranking de dificultad</div>', unsafe_allow_html=True)
    convocatoria = st.selectbox('Elegí la convocatoria del ranking', ['General', '1ra', 'Recursada'], key='convocatoria_ranking')
    seleccionados = datos if convocatoria == 'General' else datos[datos['convocatoria'] == convocatoria]
    resumen = agrupar(seleccionados, ['materia_id'])
    resumen['proporcion_aprobados'] = resumen['aprobadas'] / resumen['total'].where(resumen['total'] > 0)
    resumen['promedio'] = resumen['suma_notas'] / resumen['cantidad_notas'].where(resumen['cantidad_notas'] > 0)
    ranking = resumen.merge(materias, on='materia_id', how='inner')
    ranking['indice'] = (ranking['proporcion_aprobados'].rank(method='average', ascending=True, pct=True) + ranking['promedio'].rank(method='average', ascending=True, pct=True)) / 2
    ranking['aprobacion'] = ranking['proporcion_aprobados'] * 100
    ranking = ranking.sort_values('indice').head(5)
    tabla = ranking[['materia_id', 'aprobacion', 'promedio', 'total', 'indice']].rename(columns={'materia_id':'Materia', 'aprobacion':'Aprob. %', 'promedio':'Nota', 'total':'Cursadas', 'indice':'Índice'})
    st.dataframe(tabla.round({'Aprob. %':1, 'Nota':2, 'Índice':3}), hide_index=True, height=215, use_container_width=True)
    st.caption('Índice menor = mayor dificultad relativa.')
st.caption('Cursadas válidas, año válido y fecha en término. La convocatoria 2da se considera recursada. El selector modifica el ranking.')
