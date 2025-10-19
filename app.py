
import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path

# Optional deps
try:
    import plotly.express as px
    PLOTLY_OK = True
except Exception:
    PLOTLY_OK = False

st.set_page_config(page_title="Super Bowl — EDA interactivo", page_icon="🏈", layout="wide")

st.title("🏈 Super Bowl — EDA interactivo (Deporte · TV · Halftime)")

with st.sidebar:
    st.header("⚙️ Configuración de datos")
    st.caption("Filtros")
    min_year = st.number_input("Año mínimo (opcional)", min_value=1900, max_value=2100, value=1967, step=1)
    max_year = st.number_input("Año máximo (opcional)", min_value=1900, max_value=2100, value=2025, step=1)
    show_map = st.checkbox("Mostrar mapa de sedes", value=True)
    show_tv = st.checkbox("Mostrar gráficos de TV/ads", value=True)
    show_halftime = st.checkbox("Mostrar análisis de halftime", value=True)
    st.markdown("---")
    st.markdown("Sube tus CSVs o usa los nombres por defecto si están en el mismo directorio.")
    sb_file = st.file_uploader("super_bowls.csv", type=["csv"], key="sb")
    tv_file = st.file_uploader("tv.csv", type=["csv"], key="tv")
    ht_file = st.file_uploader("halftime_musicians.csv", type=["csv"], key="ht")

# ---- Loaders ----
def load_csv(default_name: str, uploaded):
    if uploaded is not None:
        return pd.read_csv(uploaded)
    p = Path(default_name)
    if p.exists():
        return pd.read_csv(p)
    return None

sb = load_csv("super_bowls.csv", sb_file)
tv = load_csv("tv.csv", tv_file)
ht = load_csv("halftime_musicians.csv", ht_file)

if sb is None:
    st.warning("Sube **super_bowls.csv** (obligatorio).")
    st.stop()

# ---- Cleaning ----
sb = sb.copy()
sb['date'] = pd.to_datetime(sb['date'], errors='coerce')
sb['year'] = sb['date'].dt.year
num_cols_sb = ['attendance','winning_pts','losing_pts','combined_pts','difference_pts']
for col in num_cols_sb:
    if col in sb.columns:
        sb[col] = pd.to_numeric(sb[col], errors='coerce')
sb['super_bowl'] = pd.to_numeric(sb['super_bowl'], errors='coerce').astype('Int64')
sb['decade'] = (sb['year']//10)*10
sb['era'] = np.where(sb['year'] < 1970, 'Pre-fusión', 'Post-fusión')

if tv is not None:
    tv = tv.copy()
    for col in ['super_bowl','avg_us_viewers','total_us_viewers','rating_household','share_household','rating_18_49','share_18_49','ad_cost']:
        if col in tv.columns:
            tv[col] = pd.to_numeric(tv[col], errors='coerce')
    tv['super_bowl'] = tv['super_bowl'].astype('Int64')

if ht is not None:
    ht = ht.copy()
    ht['super_bowl'] = pd.to_numeric(ht['super_bowl'], errors='coerce').astype('Int64')
    ht['num_songs'] = pd.to_numeric(ht['num_songs'], errors='coerce')
    ht_agg = ht.groupby('super_bowl').agg(
        halftime_artists=('musician','nunique'),
        halftime_total_songs=('num_songs','sum')
    ).reset_index()
else:
    ht_agg = None

# ---- Merge ----
df = sb.merge(tv, on='super_bowl', how='left') if tv is not None else sb.copy()
if ht_agg is not None:
    df = df.merge(ht_agg, on='super_bowl', how='left')

# ---- Filters ----
df = df[(df['year'] >= min_year) & (df['year'] <= max_year)] if 'year' in df.columns else df

# ---- KPIs ----
kpi_cols = st.columns(4)
with kpi_cols[0]:
    st.metric("Nº Super Bowls", int(df['super_bowl'].nunique()))
with kpi_cols[1]:
    st.metric("Media asistencia", f"{int(df['attendance'].mean()) if 'attendance' in df.columns and df['attendance'].notna().any() else '—'}")
with kpi_cols[2]:
    st.metric("Media diferencia de pts", f"{df['difference_pts'].mean():.1f}" if 'difference_pts' in df.columns else "—")
with kpi_cols[3]:
    if 'avg_us_viewers' in df.columns and df['avg_us_viewers'].notna().any():
        st.metric("Avg US viewers (media)", f"{int(df['avg_us_viewers'].mean()):,}")
    else:
        st.metric("Avg US viewers (media)", "—")

st.markdown("---")

# ---- Tabs ----
tab1, tab2, tab3, tab4, tab5 = st.tabs(["Asistencia & TV", "Competitividad",  "Franquicias", "Halftime", "Sedes (Mapa)"])

# Tab 1: Asistencias
with tab1:
    st.subheader("Datos sobre los Asistencias y TV")
    if not show_tv:
        st.info("Activa 'mostrar graficos de tv/ads' en la barra lateral.")
    else:
        left, right = st.columns(2)
        with left:
            st.caption("Asistencia por año")
            if {'year','attendance'}.issubset(df.columns):
                if PLOTLY_OK:
                    fig = px.line(df.sort_values('year'), x='year', y='attendance', markers=True, title="Evolución de la asistencia")
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.line_chart(df.set_index('year')['attendance'])

        with right:
            st.caption("Audiencia media")
            if {'year','avg_us_viewers'}.issubset(df.columns) and df['avg_us_viewers'].notna().any():
                if PLOTLY_OK:
                    fig = px.line(df.sort_values('year'), x='year', y='avg_us_viewers', markers=True, title="Evolución de la audiencia (avg_us_viewers)")
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.line_chart(df.set_index('year')['avg_us_viewers'])

        st.caption("Coste de anuncios (30s)")
        if {'year','ad_cost'}.issubset(df.columns) and df['ad_cost'].notna().any():
            if PLOTLY_OK:
                fig = px.line(df.sort_values('year'), x='year', y='ad_cost', markers=True, title="Evolución del coste de anuncios (USD nominal)")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.line_chart(df.set_index('year')['ad_cost'])

        st.caption("Emoción vs Audiencia")
        if {'difference_pts','avg_us_viewers'}.issubset(df.columns) and df[['difference_pts','avg_us_viewers']].dropna().shape[0] >= 3:
            if PLOTLY_OK:
                fig = px.scatter(df, x='difference_pts', y='avg_us_viewers', trendline='ols', title="Diferencia de puntos vs audiencia media")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.scatter_chart(df[['difference_pts','avg_us_viewers']].dropna())

# Tab 2: Competitividad
with tab2:
    st.subheader("Distribución de márgenes de victoria")
    if 'difference_pts' in df.columns:
        if PLOTLY_OK:
            fig = px.histogram(df, x='difference_pts', nbins=12, marginal="box", title="Distribución de difference_pts (Este es un mierdón)")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.bar_chart(df['difference_pts'].dropna().value_counts().sort_index())

    st.subheader("Márgenes por década")
    if {'difference_pts','decade'}.issubset(df.columns):
        if PLOTLY_OK:
            fig = px.box(df, x='decade', y='difference_pts', points='all', title="Márgenes por década")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.line_chart(df.groupby('decade')['difference_pts'].mean())


# Tab 3: Franquicias
with tab3:
    st.subheader("Franquicias con más títulos")
    if 'team_winner' in df.columns:
        top_winners = df['team_winner'].value_counts().reset_index()
        top_winners.columns = ['team','wins']
        if PLOTLY_OK:
            fig = px.bar(top_winners.head(20), x='wins', y='team', orientation='h', title="Top franquicias ganadoras")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.bar_chart(top_winners.set_index('team')['wins'].head(20))

# Tab 4: Halftime
with tab4:
    if not show_halftime:
        st.info("Activa 'mostrar análisis de halftime' en la barra lateral.")
    else:
        if 'halftime_total_songs' in df.columns or 'halftime_artists' in df.columns:
            c1, c2 = st.columns(2)
            if 'halftime_total_songs' in df.columns and df['halftime_total_songs'].notna().any():
                with c1:
                    st.subheader("Canciones en halftime vs audiencia")
                    if PLOTLY_OK and 'avg_us_viewers' in df.columns:
                        fig = px.scatter(df, x='halftime_total_songs', y='avg_us_viewers', trendline='ols',
                                        title="Total canciones vs audiencia")
                        st.plotly_chart(fig, use_container_width=True)
            if 'halftime_artists' in df.columns and df['halftime_artists'].notna().any():
                with c2:
                    st.subheader("Nº artistas en halftime vs audiencia")
                    if PLOTLY_OK and 'avg_us_viewers' in df.columns:
                        fig = px.scatter(df, x='halftime_artists', y='avg_us_viewers', trendline='ols',
                                        title="Artistas vs audiencia")
                        st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Sube **halftime_musicians.csv** para analizar el halftime.")

# Tab 5: Map
with tab5:
    st.subheader("Mapa de sedes por estado")
    if not show_map:
        st.info("Activa 'Mostrar mapa de sedes' en la barra lateral.")
    else:
        if 'state' in df.columns and df['state'].notna().any():
            state_counts = df.groupby('state', dropna=True).size().reset_index(name='host_count')

            us_state_to_code = {
                "Alabama":"AL","Alaska":"AK","Arizona":"AZ","Arkansas":"AR","California":"CA",
                "Colorado":"CO","Connecticut":"CT","Delaware":"DE","District of Columbia":"DC",
                "Florida":"FL","Georgia":"GA","Hawaii":"HI","Idaho":"ID","Illinois":"IL",
                "Indiana":"IN","Iowa":"IA","Kansas":"KS","Kentucky":"KY","Louisiana":"LA",
                "Maine":"ME","Maryland":"MD","Massachusetts":"MA","Michigan":"MI","Minnesota":"MN",
                "Mississippi":"MS","Missouri":"MO","Montana":"MT","Nebraska":"NE","Nevada":"NV",
                "New Hampshire":"NH","New Jersey":"NJ","New Mexico":"NM","New York":"NY",
                "North Carolina":"NC","North Dakota":"ND","Ohio":"OH","Oklahoma":"OK","Oregon":"OR",
                "Pennsylvania":"PA","Rhode Island":"RI","South Carolina":"SC","South Dakota":"SD",
                "Tennessee":"TN","Texas":"TX","Utah":"UT","Vermont":"VT","Virginia":"VA",
                "Washington":"WA","West Virginia":"WV","Wisconsin":"WI","Wyoming":"WY"
            }
            state_counts['state_code'] = state_counts['state'].map(us_state_to_code)
            mask_missing = state_counts['state_code'].isna()
            state_counts.loc[mask_missing, 'state_code'] = state_counts.loc[mask_missing, 'state'].str.upper().str[:2]

            if PLOTLY_OK:
                fig = px.choropleth(
                    state_counts,
                    locations='state_code',
                    color='host_count',
                    color_continuous_scale='Blues',
                    scope='usa',
                    locationmode='USA-states',
                    labels={'host_count': 'Sedes'},
                    title='Sedes de la Super Bowl por estado'
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("Plotly no está disponible. Instalalo para ver el mapa: pip install plotly")
                st.dataframe(state_counts.sort_values('host_count', ascending=False))
        else:
            st.info("No hay columna 'state' con datos válidos para el mapa.")

