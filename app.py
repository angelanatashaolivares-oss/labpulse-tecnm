import json
import subprocess
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st
import streamlit.components.v1 as components

# ==============================================================================
# 1. CONFIGURACIÓN DE PÁGINA Y PALETA PASTEL REFINADA
# ==============================================================================
st.set_page_config(
    page_title="LabPulse Studio | Monitoreo Térmico y Energético",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALETTE = {
    "bg_app": "#FAF8FC",
    "bg_sidebar": "#F2EEF9",
    "card": "#FFFFFF",
    "lavanda": "#B8A9E6",
    "lavanda_soft": "#EFEAFC",
    "lavanda_text": "#544282",
    "menta": "#96D9C6",
    "menta_soft": "#E5F6F1",
    "menta_text": "#255E4F",
    "durazno": "#F5BFA6",
    "durazno_soft": "#FDF0EA",
    "durazno_text": "#854529",
    "cielo": "#A5CEF5",
    "cielo_soft": "#E8F3FD",
    "cielo_text": "#26527A",
    "rosa": "#F2B6C6",
    "rosa_soft": "#FCE9EE",
    "rosa_text": "#8A364D",
    "texto": "#2B2834",
    "subtexto": "#686278",
    "borde": "#E6E0F2",
}

st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {PALETTE['bg_app']};
        color: {PALETTE['texto']};
    }}
    section[data-testid="stSidebar"] {{
        background-color: {PALETTE['bg_sidebar']};
        border-right: 1px solid {PALETTE['borde']};
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] > label {{
        background-color: #FFFFFF;
        border: 1px solid {PALETTE['borde']};
        border-radius: 12px;
        padding: 10px 14px;
        margin-bottom: 6px;
        transition: all 0.2s ease;
        cursor: pointer;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {{
        border-color: {PALETTE['lavanda']};
        background-color: {PALETTE['lavanda_soft']};
    }}
    .page-header {{
        background: linear-gradient(125deg, #EFEAFC 0%, #E6F6F1 52%, #FDF0EA 100%);
        border: 1px solid {PALETTE['borde']};
        border-radius: 18px;
        padding: 22px 26px;
        margin-bottom: 18px;
    }}
    .pill-badge {{
        display: inline-block;
        background-color: #FFFFFF;
        color: {PALETTE['lavanda_text']};
        border: 1px solid {PALETTE['lavanda']};
        border-radius: 999px;
        padding: 4px 12px;
        font-size: 0.78rem;
        font-weight: 700;
        margin-bottom: 8px;
    }}
    .page-title {{
        font-size: 1.8rem;
        font-weight: 800;
        color: {PALETTE['texto']};
        margin: 0 0 4px 0;
    }}
    .page-desc {{
        font-size: 0.95rem;
        color: {PALETTE['subtexto']};
        margin: 0;
    }}
    .kpi-box {{
        background-color: {PALETTE['card']};
        border: 1px solid {PALETTE['borde']};
        border-radius: 15px;
        padding: 16px 18px;
        height: 100%;
    }}
    .kpi-top {{
        font-size: 0.80rem;
        font-weight: 600;
        color: {PALETTE['subtexto']};
        margin-bottom: 6px;
    }}
    .kpi-num {{
        font-size: 1.55rem;
        font-weight: 800;
        color: {PALETTE['texto']};
        line-height: 1.15;
    }}
    .kpi-chip {{
        display: inline-block;
        margin-top: 8px;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
    }}
    .panel-card {{
        background-color: {PALETTE['card']};
        border: 1px solid {PALETTE['borde']};
        border-radius: 16px;
        padding: 20px 22px;
        margin-bottom: 14px;
    }}
    .panel-card h4 {{
        margin-top: 0;
        color: {PALETTE['texto']};
        font-size: 1.08rem;
    }}
    .note-mint {{
        background-color: {PALETTE['menta_soft']};
        border-left: 4px solid {PALETTE['menta']};
        border-radius: 10px;
        padding: 13px 16px;
        margin-top: 10px;
    }}
    .note-peach {{
        background-color: {PALETTE['durazno_soft']};
        border-left: 4px solid {PALETTE['durazno']};
        border-radius: 10px;
        padding: 13px 16px;
        margin-top: 10px;
    }}
    .note-lavender {{
        background-color: {PALETTE['lavanda_soft']};
        border-left: 4px solid {PALETTE['lavanda']};
        border-radius: 10px;
        padding: 13px 16px;
        margin-top: 10px;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# 2. FUNCIONES DE APOYO VISUAL Y ANALÍTICO
# ==============================================================================
def cargar_datos():
    df = pd.read_csv("datos_procesados.csv")
    with open("resumen_analisis.json", "r", encoding="utf-8") as f:
        resumen = json.load(f)
    return df, resumen


def header_vista(badge, titulo, descripcion):
    st.markdown(
        f"""
        <div class="page-header">
            <span class="pill-badge">{badge}</span>
            <div class="page-title">{titulo}</div>
            <p class="page-desc">{descripcion}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(titulo, valor, detalle, bg_chip, fg_chip):
    st.markdown(
        f"""
        <div class="kpi-box">
            <div class="kpi-top">{titulo}</div>
            <div class="kpi-num">{valor}</div>
            <span class="kpi-chip" style="background:{bg_chip}; color:{fg_chip};">{detalle}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def estilizar_ax(ax, title="", xlabel="", ylabel=""):
    ax.set_facecolor("#FFFFFF")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#DCD5EC")
    ax.spines["bottom"].set_color("#DCD5EC")
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#D8D1E8")
    ax.tick_params(colors=PALETTE["subtexto"], labelsize=9)
    if title:
        ax.set_title(title, fontsize=11, fontweight="bold", color=PALETTE["texto"], pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9.2, color=PALETTE["subtexto"])
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9.2, color=PALETTE["subtexto"])


def regla_tukey(serie):
    q1 = np.percentile(serie, 25)
    q3 = np.percentile(serie, 75)
    iqr = q3 - q1
    return q1, q3, iqr, q1 - 1.5 * iqr, q3 + 1.5 * iqr


def render_gemelo_3d(df_sub, variable_sel):
    nodos_3d = []
    for _, row in df_sub.head(24).iterrows():
        val_norm = float(
            np.clip(
                row["consumo_minmax"] if variable_sel == "consumo_kwh" else row["temp_minmax"],
                0.15,
                1.0,
            )
        )
        nodos_3d.append(
            {
                "estacion": str(row["estacion"]),
                "turno": str(row["turno"]),
                "valor": round(val_norm, 3),
                "outlier": bool(row["outlier_temp"] or row["outlier_consumo"]),
                "cluster": int(row["cluster"]),
            }
        )

    html_3d = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        body {{ margin: 0; background: #F5F3FB; font-family: sans-serif; overflow: hidden; }}
        #hud {{
          position: absolute; top: 12px; left: 14px; z-index: 10;
          background: rgba(255,255,255,0.94); border: 1px solid #DFD8EE;
          border-radius: 12px; padding: 8px 14px; color: #2B2834; font-size: 12px;
        }}
        #hud strong {{ color: #124E53; }}
        #tag-campus {{
          position: absolute; bottom: 12px; right: 14px; z-index: 10;
          background: rgba(18,78,83,0.92); color: #FFFFFF;
          border-radius: 999px; padding: 5px 12px; font-size: 11px; font-weight: 700;
        }}
      </style>
    </head>
    <body>
      <div id="hud">
        <strong>🏛️ TecNM · Silueta Edificio Principal 3D</strong> · Arrastra para girar · Rueda para zoom ·
        <span style="color:#255E4F; font-weight:700;">■ Ligero</span> ·
        <span style="color:#544282; font-weight:700;">■ Carga Alta</span> ·
        <span style="color:#D9534F; font-weight:700;">● Anomalía Tukey</span>
      </div>
      <div id="tag-campus">TecNM · Gemelo Digital de Cómputo</div>
      <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
      <script>
        const data = {json.dumps(nodos_3d)};
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0xF5F3FB);

        const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 120);
        camera.position.set(13.5, 8.5, 14.5);
        camera.lookAt(0, 1.4, 0);

        const renderer = new THREE.WebGLRenderer({{ antialias: true }});
        renderer.setSize(window.innerWidth, window.innerHeight);
        document.body.appendChild(renderer.domElement);

        scene.add(new THREE.AmbientLight(0xffffff, 0.92));
        const dirLight = new THREE.DirectionalLight(0xfffaf2, 0.75);
        dirLight.position.set(10, 18, 12);
        scene.add(dirLight);

        const campus = new THREE.Group();
        scene.add(campus);

        // Área verde frontal y lateral en tono pastel
        const lawn = new THREE.Mesh(
          new THREE.BoxGeometry(15.5, 0.35, 11.5),
          new THREE.MeshStandardMaterial({{ color: 0xCBE8C6, roughness: 0.78 }})
        );
        lawn.position.set(0, -0.2, 0);
        campus.add(lawn);

        // Andador frontal y plataforma de acceso
        const walkway = new THREE.Mesh(
          new THREE.BoxGeometry(13.5, 0.08, 2.2),
          new THREE.MeshStandardMaterial({{ color: 0xEFECE6, roughness: 0.65 }})
        );
        walkway.position.set(-0.5, 0.0, 3.6);
        campus.add(walkway);

        // Silueta inspirada en el edificio TecNM (verde petróleo oscuro, pilastras y marquesina blanca)
        const edificio = new THREE.Group();
        const tealDark = 0x134E53;
        const whiteTrim = 0xF7F8FA;
        const glassDark = 0x23303A;

        const wEd = 9.2;
        const hEd = 4.2;
        const dEd = 3.4;

        // Cuerpo principal de dos niveles
        const mainBody = new THREE.Mesh(
          new THREE.BoxGeometry(wEd, hEd, dEd),
          new THREE.MeshStandardMaterial({{ color: tealDark, roughness: 0.55 }})
        );
        mainBody.position.set(-0.6, hEd / 2, -0.4);
        edificio.add(mainBody);

        // Cornisa superior corrida
        const topCornice = new THREE.Mesh(
          new THREE.BoxGeometry(wEd + 0.16, 0.22, dEd + 0.16),
          new THREE.MeshStandardMaterial({{ color: 0x0E3B3F, roughness: 0.5 }})
        );
        topCornice.position.set(-0.6, hEd + 0.08, -0.4);
        edificio.add(topCornice);

        // Marquesina / faldón blanco inclinado a media altura (entre planta baja y alta)
        const marquee = new THREE.Mesh(
          new THREE.BoxGeometry(wEd + 0.18, 0.55, 0.65),
          new THREE.MeshStandardMaterial({{ color: whiteTrim, roughness: 0.45 }})
        );
        marquee.position.set(-0.6, 2.15, -0.4 + dEd / 2 + 0.15);
        marquee.rotation.x = 0.25;
        edificio.add(marquee);

        // Pilastras verticales y ventanas del segundo nivel al frente
        const numPilares = 7;
        for (let i = 0; i < numPilares; i++) {{
          const px = -4.8 + i * 1.4;
          const pil = new THREE.Mesh(
            new THREE.BoxGeometry(0.34, hEd - 0.1, 0.32),
            new THREE.MeshStandardMaterial({{ color: tealDark, roughness: 0.5 }})
          );
          pil.position.set(px, hEd / 2, -0.4 + dEd / 2 + 0.08);
          edificio.add(pil);

          if (i < numPilares - 1) {{
            const winTop = new THREE.Mesh(
              new THREE.BoxGeometry(1.02, 1.05, 0.08),
              new THREE.MeshStandardMaterial({{ color: glassDark, roughness: 0.2 }})
            );
            winTop.position.set(px + 0.7, 3.15, -0.4 + dEd / 2 - 0.02);
            edificio.add(winTop);
          }}
        }}

        // Muro blanco característico en el costado derecho del edificio
        const sideWhitePanel = new THREE.Mesh(
          new THREE.BoxGeometry(0.16, 3.5, 2.5),
          new THREE.MeshStandardMaterial({{ color: whiteTrim, roughness: 0.45 }})
        );
        sideWhitePanel.position.set(-0.6 + wEd / 2 + 0.04, 1.95, -0.4);
        edificio.add(sideWhitePanel);

        // Barda baja blanca frontal y botes de colores en el andador
        const lowWall = new THREE.Mesh(
          new THREE.BoxGeometry(2.6, 0.85, 0.22),
          new THREE.MeshStandardMaterial({{ color: whiteTrim, roughness: 0.5 }})
        );
        lowWall.position.set(2.2, 0.42, 2.15);
        edificio.add(lowWall);

        const binColors = [0x67B7E1, 0xE8ECEF, 0x56B881];
        binColors.forEach((bc, idx) => {{
          const bin = new THREE.Mesh(
            new THREE.BoxGeometry(0.32, 0.48, 0.32),
            new THREE.MeshStandardMaterial({{ color: bc, roughness: 0.4 }})
          );
          bin.position.set(0.6 + idx * 0.42, 0.24, 3.45);
          edificio.add(bin);
        }});

        campus.add(edificio);

        // Estaciones del laboratorio como torres pastel frente al andador
        const cols = 8;
        const rows = Math.ceil(data.length / cols);
        const towers = [];

        data.forEach((d, idx) => {{
          const c = idx % cols;
          const r = Math.floor(idx / cols);
          const x = (c - (cols - 1) / 2) * 1.15 - 0.6;
          const z = 5.1 + r * 0.85;
          const h = 0.25 + d.valor * 1.15;

          const colorHex = d.outlier ? 0xF29CB0 : (d.cluster === 0 ? 0x9ADBC8 : 0xB8A9E6);
          const mesh = new THREE.Mesh(
            new THREE.BoxGeometry(0.45, h, 0.45),
            new THREE.MeshStandardMaterial({{ color: colorHex, roughness: 0.4 }})
          );
          mesh.position.set(x, h / 2 + 0.04, z);
          campus.add(mesh);

          if (d.outlier) {{
            const ring = new THREE.Mesh(
              new THREE.TorusGeometry(0.34, 0.035, 8, 20),
              new THREE.MeshBasicMaterial({{ color: 0xD9534F }})
            );
            ring.rotation.x = Math.PI / 2;
            ring.position.set(x, h + 0.18, z);
            campus.add(ring);
          }}
          towers.push({{ mesh, baseY: h / 2 + 0.04, phase: idx * 0.45 }});
        }});

        let isDragging = false, prevX = 0, prevY = 0;
        let rotY = 0.38, rotX = 0.28;
        renderer.domElement.addEventListener("mousedown", e => {{ isDragging = true; prevX = e.clientX; prevY = e.clientY; }});
        window.addEventListener("mouseup", () => {{ isDragging = false; }});
        window.addEventListener("mousemove", e => {{
          if (!isDragging) return;
          rotY += (e.clientX - prevX) * 0.008;
          rotX = Math.max(-0.2, Math.min(1.1, rotX + (e.clientY - prevY) * 0.008));
          prevX = e.clientX; prevY = e.clientY;
        }});
        renderer.domElement.addEventListener("wheel", e => {{
          camera.position.multiplyScalar(e.deltaY > 0 ? 1.07 : 0.93);
        }}, {{ passive: true }});

        let t = 0;
        function animate() {{
          requestAnimationFrame(animate);
          t += 0.03;
          if (!isDragging) rotY += 0.0025;
          campus.rotation.y = rotY;
          campus.rotation.x = rotX * 0.18;

          towers.forEach(item => {{
            item.mesh.position.y = item.baseY + Math.sin(t + item.phase) * 0.025;
          }});
          renderer.render(scene, camera);
        }}
        animate();
      </script>
    </body>
    </html>
    """
    components.html(html_3d, height=375)


# ==============================================================================
# 3. CARGA DE DATOS Y BARRA LATERAL CON NAVEGACIÓN POR MÓDULOS
# ==============================================================================
try:
    df, resumen = cargar_datos()
except Exception as e:
    st.error(f"Error al cargar los datos procesados por Java: {e}")
    st.stop()

with st.sidebar:
    st.markdown("## 💠 LabPulse Studio")
    st.caption("Sistema Analítico · Java + Streamlit")

    st.markdown("### 🧭 Navegación de Vistas")
    vista_activa = st.radio(
        "Selecciona una sección:",
        options=[
            "🏠 Centro de Mando & 3D",
            "🛡️ U1 · Contexto y Ética",
            "📊 U2 · Exploración y Tukey",
            "🧹 U3 · Limpieza y Escalado",
            "🧪 U4 · Inferencia y Regresión",
            "🎯 U5 · Clústeres K-means",
            "✨ U6 · Simulador & Storytelling",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown("### 🎛️ Filtros Globales")
    turnos_disp = sorted(df["turno"].dropna().unique().tolist())
    turnos_sel = st.multiselect("🕒 Turnos operativos", turnos_disp, default=turnos_disp)

    variable_sel = st.selectbox(
        "📌 Variable principal",
        options=["consumo_kwh", "temperatura_c", "carga_cpu"],
        format_func=lambda x: {
            "consumo_kwh": "⚡ Consumo eléctrico (kWh)",
            "temperatura_c": "🌡️ Temperatura (°C)",
            "carga_cpu": "🧠 Carga de CPU (%)",
        }[x],
    )

    mostrar_outliers = st.toggle("🔍 Resaltar anomalías (Tukey)", value=True)

    st.divider()
    if st.button("☕ Re-ejecutar Motor Java", use_container_width=True):
        proc = subprocess.run(["java", "-cp", ".", "AnalizadorLaboratorio"], capture_output=True, text=True)
        if proc.returncode == 0:
            st.success("Motor Java actualizado.")
            st.rerun()
        else:
            st.error(f"Error Java: {proc.stderr}")

df_filt = df[df["turno"].isin(turnos_sel)].copy() if turnos_sel else df.copy()
if df_filt.empty:
    st.warning("Selecciona al menos un turno en el panel izquierdo para visualizar los datos.")
    st.stop()

mapa_vars = {
    "consumo_kwh": ("consumo_raw", "consumo_limpio", "consumo_zscore", "consumo_minmax", "Consumo eléctrico (kWh)"),
    "temperatura_c": ("temp_raw", "temp_limpia", "temp_zscore", "temp_minmax", "Temperatura (°C)"),
    "carga_cpu": ("carga_raw", "carga_limpia", None, None, "Carga de CPU (%)"),
}
col_raw, col_limpia, col_z, col_mm, etiqueta_var = mapa_vars[variable_sel]


# ==============================================================================
# VISTA 0: CENTRO DE MANDO & GEMELO DIGITAL 3D
# ==============================================================================
if vista_activa == "🏠 Centro de Mando & 3D":
    header_vista(
        "💠 INC-2505 · Panel Ejecutivo Interactivo",
        "🏠 Centro de Mando: Monitoreo Térmico y Energético",
        "Vista panorámica del laboratorio de cómputo: indicadores clave, silueta 3D del edificio y ranking de estaciones críticas.",
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        kpi_card("📁 Sesiones Filtradas", f"{len(df_filt)} / {len(df)}", f"{df_filt['estacion'].nunique()} estaciones activas", PALETTE["lavanda_soft"], PALETTE["lavanda_text"])
    with k2:
        kpi_card("⚡ Consumo Medio", f"{df_filt['consumo_limpio'].mean():.2f} kWh", f"Total: {df_filt['consumo_limpio'].sum():.1f} kWh", PALETTE["menta_soft"], PALETTE["menta_text"])
    with k3:
        kpi_card("🌡️ Temperatura Media", f"{df_filt['temp_limpia'].mean():.1f} °C", f"Máx limpia: {df_filt['temp_limpia'].max():.1f} °C", PALETTE["durazno_soft"], PALETTE["durazno_text"])
    with k4:
        n_anom = int((df_filt["outlier_temp"] | df_filt["outlier_consumo"]).sum())
        kpi_card("🚨 Anomalías Tukey", f"{n_anom} registros", f"Clústeres óptimos: k = {resumen['mejor_k']}", PALETTE["rosa_soft"], PALETTE["rosa_text"])

    st.markdown("### 🌐 Gemelo Digital 3D en Tiempo Real")
    render_gemelo_3d(df_filt, variable_sel)

    c_izq, c_der = st.columns([1.3, 1.0])
    with c_izq:
        fig, ax = plt.subplots(figsize=(6.8, 3.6), facecolor="#FFFFFF")
        top_est = (
            df_filt.groupby("estacion")[col_limpia]
            .mean()
            .sort_values(ascending=False)
            .head(10)
            .sort_values()
        )
        colores_bar = [PALETTE["rosa"] if v == top_est.max() else PALETTE["lavanda"] for v in top_est.values]
        ax.barh(top_est.index, top_est.values, color=colores_bar, height=0.62)
        estilizar_ax(ax, f"Top 10 Estaciones por Promedio — {etiqueta_var}", etiqueta_var, "Estación")
        ax.grid(axis="x", linestyle="--", alpha=0.45, color="#D8D1E8")
        ax.grid(axis="y", visible=False)
        st.pyplot(fig)

    with c_der:
        st.markdown(
            """
            <div class="panel-card">
                <h4>🧭 Guía Rápida de Navegación</h4>
                <p>Usa el menú lateral izquierdo para entrar a cada módulo analítico del proyecto:</p>
                <ul>
                    <li><strong>🛡️ U1 · Contexto y Ética:</strong> Problema, variables y protocolo de privacidad.</li>
                    <li><strong>📊 U2 · Exploración y Tukey:</strong> Histogramas, cajas por turno y mapa térmico.</li>
                    <li><strong>🧹 U3 · Limpieza y Escalado:</strong> Antes vs. después de imputación y Z-score.</li>
                    <li><strong>🧪 U4 · Inferencia y Regresión:</strong> Prueba <em>t</em> de Student e IC 95%.</li>
                    <li><strong>🎯 U5 · Clústeres K-means:</strong> Silueta y perfiles operativos.</li>
                    <li><strong>✨ U6 · Simulador & Storytelling:</strong> Calcula ahorro energético y narrativa final.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ==============================================================================
# VISTA 1: UNIDAD 1 · CONTEXTO, DATOS Y ÉTICA
# ==============================================================================
elif vista_activa == "🛡️ U1 · Contexto y Ética":
    header_vista(
        "🧭 Unidad 1 · Fundamentos y Gobernanza",
        "🛡️ Situación, Estructura de Datos y Protocolo Ético",
        "Definición del problema operativo, pregunta de decisión, taxonomía de variables y salvaguardas de privacidad.",
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            """
            <div class="panel-card">
                <h4>🎯 Planteamiento del Problema</h4>
                <p>
                    En el laboratorio de cómputo universitario, las sesiones intensivas elevan la temperatura interna de los equipos
                    y disparan el consumo eléctrico, comprometiendo la vida útil del hardware y aumentando el gasto energético.
                </p>
                <div class="note-mint">
                    <strong>Pregunta de decisión:</strong> ¿Cómo ajustar la operación por turno, la climatización y el mantenimiento
                    preventivo para reducir picos térmicos y consumos atípicos sin afectar las clases prácticas?
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div class="panel-card">
                <h4>🗂️ Diccionario de Variables (n = 60 registros)</h4>
                <ul>
                    <li><strong>estacion</strong> (Categórica nominal): Identificador de equipo (<code>EST-01</code> a <code>EST-20</code>).</li>
                    <li><strong>turno</strong> (Categórica nominal): Franja horaria (<code>Matutino</code>, <code>Vespertino</code>, <code>Nocturno</code>).</li>
                    <li><strong>carga_cpu_pct</strong> (Numérica continua): Porcentaje promedio de utilización de procesador (%).</li>
                    <li><strong>temperatura_c</strong> (Numérica continua): Temperatura operativa registrada (°C).</li>
                    <li><strong>consumo_kwh</strong> (Numérica continua): Energía eléctrica consumida por sesión (kWh).</li>
                    <li><strong>horas_uso</strong> (Numérica continua): Duración efectiva de la sesión en horas.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            """
            <div class="panel-card">
                <h4>🛡️ Ética, Privacidad y Manejo Responsable</h4>
                <ul>
                    <li><strong>Anonimización por diseño:</strong> No se capturan nombres, matrículas, correos ni actividad web de estudiantes o docentes; solo telemetría técnica por estación y turno.</li>
                    <li><strong>Mitigación de sesgos:</strong> Antes de atribuir un pico eléctrico a un horario específico, se auditan posibles fallas de sensores o polvo en disipadores.</li>
                    <li><strong>Trazabilidad completa:</strong> Se conservan tanto las columnas crudas como las limpias para garantizar transparencia metodológica.</li>
                </ul>
                <div class="note-peach">
                    <strong>Pertinencia de los datos:</strong> La combinación de carga de CPU, temperatura y consumo permite
                    modelar tanto diferencias entre turnos como relaciones lineales y segmentos operativos.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ==============================================================================
# VISTA 2: UNIDAD 2 · ESTADÍSTICA DESCRIPTIVA Y EXPLORATORIA
# ==============================================================================
elif vista_activa == "📊 U2 · Exploración y Tukey":
    header_vista(
        "📈 Unidad 2 · Análisis Exploratorio de Datos (EDA)",
        "📊 Estadística Descriptiva, Subgrupos y Regla de Tukey",
        "Distribución de variables crudas, comparación por turno operativo y detección de valores atípicos mediante rango intercuartílico.",
    )

    serie_raw = df_filt[col_raw].dropna()
    q1, q3, iqr, lim_inf, lim_sup = regla_tukey(serie_raw)
    outliers_tukey = serie_raw[(serie_raw < lim_inf) | (serie_raw > lim_sup)]

    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        kpi_card("Media Cruda", f"{serie_raw.mean():.2f}", "Promedio muestral", PALETTE["lavanda_soft"], PALETTE["lavanda_text"])
    with m2:
        kpi_card("Mediana Cruda", f"{serie_raw.median():.2f}", "Percentil 50 (Q2)", PALETTE["menta_soft"], PALETTE["menta_text"])
    with m3:
        kpi_card("Desv. Estándar", f"{serie_raw.std(ddof=1):.2f}", f"IQR = {iqr:.2f}", PALETTE["durazno_soft"], PALETTE["durazno_text"])
    with m4:
        kpi_card("Rango Total", f"{serie_raw.max() - serie_raw.min():.2f}", f"Mín {serie_raw.min():.1f} · Máx {serie_raw.max():.1f}", PALETTE["cielo_soft"], PALETTE["cielo_text"])
    with m5:
        kpi_card("Outliers Tukey", f"{len(outliers_tukey)} casos", f"[{lim_inf:.2f}, {lim_sup:.2f}]", PALETTE["rosa_soft"], PALETTE["rosa_text"])

    g1, g2 = st.columns(2)
    with g1:
        fig, ax = plt.subplots(figsize=(6.2, 3.8), facecolor="#FFFFFF")
        ax.hist(serie_raw, bins=12, color=PALETTE["lavanda"], edgecolor="#FFFFFF", linewidth=1.2)
        ax.axvline(serie_raw.mean(), color=PALETTE["durazno_text"], linestyle="--", linewidth=1.8, label=f"Media ({serie_raw.mean():.2f})")
        ax.axvline(serie_raw.median(), color=PALETTE["menta_text"], linestyle="-", linewidth=1.8, label=f"Mediana ({serie_raw.median():.2f})")
        estilizar_ax(ax, f"Histograma — {etiqueta_var}", etiqueta_var, "Frecuencia")
        ax.legend(frameon=False, fontsize=8.5)
        st.pyplot(fig)

    with g2:
        fig, ax = plt.subplots(figsize=(6.2, 3.8), facecolor="#FFFFFF")
        grupos = [df_filt[df_filt["turno"] == t][col_raw].dropna().values for t in turnos_sel]
        bp = ax.boxplot(grupos, tick_labels=turnos_sel, patch_artist=True, widths=0.46)
        for patch, c_box in zip(bp["boxes"], [PALETTE["cielo"], PALETTE["durazno"], PALETTE["menta"]]):
            patch.set_facecolor(c_box)
            patch.set_edgecolor("#7A738C")
        for med in bp["medians"]:
            med.set_color("#2B2834")
            med.set_linewidth(2)
        estilizar_ax(ax, f"Comparación por Turno — {etiqueta_var}", "Turno", etiqueta_var)
        st.pyplot(fig)

    st.markdown("### 🗺️ Mapa de Calor Operativo (Estación × Turno)")
    piv = df_filt.pivot_table(index="turno", columns="estacion", values=col_raw, aggfunc="mean")
    fig, ax = plt.subplots(figsize=(11, 2.5), facecolor="#FFFFFF")
    im = ax.imshow(piv.values, aspect="auto", cmap="PuBuGn")
    ax.set_yticks(range(len(piv.index)))
    ax.set_yticklabels(piv.index, fontsize=9)
    ax.set_xticks(range(len(piv.columns)))
    ax.set_xticklabels(piv.columns, rotation=45, ha="right", fontsize=8)
    ax.set_title(f"Intensidad media por estación y turno — {etiqueta_var}", fontsize=10.5, fontweight="bold", color=PALETTE["texto"])
    fig.colorbar(im, ax=ax, fraction=0.015, pad=0.02)
    st.pyplot(fig)

    st.markdown(
        """
        <div class="note-mint">
            <strong>Conclusión accionable (U2):</strong> El turno <strong>Vespertino</strong> concentra la mayor demanda térmica y energética,
            mientras que la estación <code>EST-20</code> sobresale como anomalía persistente por encima del límite superior de Tukey.
            <strong>Acción:</strong> Inspeccionar ventilación de <code>EST-20</code> y programar enfriamiento preventivo en horario vespertino.
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# VISTA 3: UNIDAD 3 · PREPARACIÓN Y LIMPIEZA DE DATOS
# ==============================================================================
elif vista_activa == "🧹 U3 · Limpieza y Escalado":
    header_vista(
        "🧼 Unidad 3 · Ingeniería y Calidad de Datos",
        "🧹 Preprocesamiento: Imputación, Capping y Normalización",
        "Audita cómo el motor en Java corrige valores faltantes, acota picos extremos y escala variables para modelado.",
    )

    serie_raw = df_filt[col_raw].dropna()
    serie_limpia = df_filt[col_limpia]

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            """
            <div class="panel-card">
                <h4>1️⃣ Imputación por Mediana</h4>
                <p>Completa los huecos registrados en sensores sin dejarse arrastrar por valores atípicos extremos.</p>
                <span class="kpi-chip" style="background:#E5F6F1; color:#255E4F;">Estadístico robusto</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="panel-card">
                <h4>2️⃣ Capping (Winsorización)</h4>
                <p>Acota valores fuera de <code>[Q1 - 1.5·IQR, Q3 + 1.5·IQR]</code> a los límites de Tukey conservando <code>n = 60</code>.</p>
                <span class="kpi-chip" style="background:#FDF0EA; color:#854529;">Control de varianza</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="panel-card">
                <h4>3️⃣ Z-score y Min-Max</h4>
                <p>Estandariza media 0 / desv. 1 y escala al rango <code>[0, 1]</code> para evitar sesgos de escala en K-means.</p>
                <span class="kpi-chip" style="background:#EFEAFC; color:#544282;">Listo para ML</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    col_t, col_g = st.columns([1.0, 1.4])
    with col_t:
        st.markdown("#### 📋 Tabla Comparativa Antes vs. Después")
        comp = pd.DataFrame(
            {
                "Indicador": ["Media", "Mediana", "Desv. Estándar", "Mínimo", "Máximo"],
                "Antes (Crudo)": [serie_raw.mean(), serie_raw.median(), serie_raw.std(ddof=1), serie_raw.min(), serie_raw.max()],
                "Después (Limpio)": [serie_limpia.mean(), serie_limpia.median(), serie_limpia.std(ddof=1), serie_limpia.min(), serie_limpia.max()],
            }
        )
        comp["Diferencia"] = comp["Después (Limpio)"] - comp["Antes (Crudo)"]
        st.dataframe(comp.round(4), use_container_width=True, hide_index=True)

    with col_g:
        fig, ax = plt.subplots(figsize=(6.8, 3.7), facecolor="#FFFFFF")
        ax.plot(df_filt["id_registro"], df_filt[col_raw], marker="o", markersize=4.5, color=PALETTE["rosa_text"], alpha=0.75, label="Antes (Crudo)")
        ax.plot(df_filt["id_registro"], serie_limpia, marker="s", markersize=4, color=PALETTE["menta_text"], linewidth=1.7, label="Después (Limpio)")
        estilizar_ax(ax, f"Serie Antes vs. Después — {etiqueta_var}", "ID de registro", etiqueta_var)
        ax.legend(frameon=False, fontsize=8.5)
        st.pyplot(fig)

    if col_z and col_mm:
        st.markdown("#### 📐 Distribución Transformada (Z-score vs. Min-Max)")
        z1, z2 = st.columns(2)
        with z1:
            fig, ax = plt.subplots(figsize=(5.8, 3.0), facecolor="#FFFFFF")
            ax.hist(df_filt[col_z], bins=10, color=PALETTE["cielo"], edgecolor="#FFFFFF")
            estilizar_ax(ax, f"Estandarización Z-score ({col_z})", "Desviaciones estándar (z)", "Frecuencia")
            st.pyplot(fig)
        with z2:
            fig, ax = plt.subplots(figsize=(5.8, 3.0), facecolor="#FFFFFF")
            ax.hist(df_filt[col_mm], bins=10, color=PALETTE["durazno"], edgecolor="#FFFFFF")
            estilizar_ax(ax, f"Escalado Min-Max ({col_mm})", "Valor normalizado [0, 1]", "Frecuencia")
            st.pyplot(fig)


# ==============================================================================
# VISTA 4: UNIDAD 4 · ANÁLISIS INFERENCIAL
# ==============================================================================
elif vista_activa == "🧪 U4 · Inferencia y Regresión":
    header_vista(
        "📐 Unidad 4 · Contraste de Hipótesis y Modelado Lineal",
        "🧪 Prueba t de Student, Intervalos de Confianza y Regresión",
        "Validación estadística de diferencias entre turnos y cuantificación de la relación temperatura-consumo.",
    )

    t_info = resumen["prueba_t"]
    r_info = resumen["regresion"]

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        kpi_card("Estadístico t", f"{t_info['t_stat']:.3f}", f"p-value = {t_info['p_value']:.5f}", PALETTE["lavanda_soft"], PALETTE["lavanda_text"])
    with k2:
        kpi_card("Diferencia de Medias", f"+{t_info['diff_medias']:.3f} kWh", "Vespertino vs. Matutino", PALETTE["durazno_soft"], PALETTE["durazno_text"])
    with k3:
        kpi_card("Correlación Pearson (r)", f"{r_info['pearson_r']:.4f}", f"R² = {r_info['r2']*100:.1f}% varianza", PALETTE["menta_soft"], PALETTE["menta_text"])
    with k4:
        kpi_card("Pendiente Lineal (β₁)", f"{r_info['pendiente']:.4f} kWh/°C", f"Intercepto = {r_info['intercepto']:.3f}", PALETTE["cielo_soft"], PALETTE["cielo_text"])

    i1, i2 = st.columns(2)
    with i1:
        st.markdown(
            f"""
            <div class="panel-card">
                <h4>⚖️ Contraste de Hipótesis (Prueba t de Welch)</h4>
                <ul>
                    <li><strong>$H_0$:</strong> $\\mu_{{\\text{{Vespertino}}}} = \\mu_{{\\text{{Matutino}}}}$</li>
                    <li><strong>$H_1$:</strong> $\\mu_{{\\text{{Vespertino}}}} \\neq \\mu_{{\\text{{Matutino}}}}$</li>
                    <li><strong>IC 95% de la diferencia:</strong> <code>[{t_info['ic95_inf']:.4f}, {t_info['ic95_sup']:.4f}] kWh</code></li>
                </ul>
                <div class="note-mint">
                    <strong>Decisión estadística:</strong> Con <em>p</em> &lt; 0.05, rechazamos $H_0$. Existe evidencia estadísticamente
                    significativa de mayor consumo eléctrico en el turno vespertino.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with i2:
        st.markdown(
            f"""
            <div class="panel-card">
                <h4>📈 Modelo de Regresión Lineal Simple</h4>
                <ul>
                    <li><strong>Ecuación:</strong> $\\widehat{{\\text{{Consumo}}}} = {r_info['intercepto']:.4f} + {r_info['pendiente']:.4f} \\times \\text{{Temperatura}}$</li>
                    <li><strong>Supuestos:</strong> Linealidad, independencia de sesiones, homocedasticidad y normalidad aproximada de residuos.</li>
                </ul>
                <div class="note-peach">
                    <strong>Limitación metodológica:</strong> Una correlación alta (<em>r</em> = {r_info['pearson_r']:.2f}) no implica causalidad directa;
                    la carga de CPU y las horas de uso impulsan simultáneamente ambos indicadores.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    fig, ax = plt.subplots(figsize=(8.8, 3.8), facecolor="#FFFFFF")
    ax.scatter(df["temp_limpia"], df["consumo_limpio"], color=PALETTE["cielo_text"], alpha=0.75, s=50, label="Sesiones limpias")
    x_line = np.linspace(df["temp_limpia"].min(), df["temp_limpia"].max(), 100)
    y_line = r_info["intercepto"] + r_info["pendiente"] * x_line
    ax.plot(x_line, y_line, color=PALETTE["durazno_text"], linewidth=2.3, label=f"Recta estimada (R² = {r_info['r2']:.3f})")
    estilizar_ax(ax, "Regresión Lineal: Temperatura Operativa (°C) vs. Consumo (kWh)", "Temperatura limpia (°C)", "Consumo limpio (kWh)")
    ax.legend(frameon=False)
    st.pyplot(fig)


# ==============================================================================
# VISTA 5: UNIDAD 5 · SEGMENTACIÓN K-MEANS Y COEFICIENTE DE SILUETA
# ==============================================================================
elif vista_activa == "🎯 U5 · Clústeres K-means":
    header_vista(
        "🧩 Unidad 5 · Aprendizaje No Supervisado (Clustering)",
        "🎯 Segmentación Operativa con K-means y Silueta",
        "Selección óptima del número de clústeres, visualización de grupos y estrategias diferenciadas por perfil de consumo.",
    )

    sil = resumen["siluetas"]
    g_sil, g_clu = st.columns([1.0, 1.45])

    with g_sil:
        fig, ax = plt.subplots(figsize=(5.2, 3.8), facecolor="#FFFFFF")
        ks = ["k = 2", "k = 3", "k = 4"]
        vals = [sil["k_2"], sil["k_3"], sil["k_4"]]
        colors_k = [PALETTE["menta_text"] if i + 2 == resumen["mejor_k"] else PALETTE["lavanda"] for i in range(3)]
        bars = ax.bar(ks, vals, color=colors_k, width=0.48)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", fontweight="bold", fontsize=9, color=PALETTE["texto"])
        ax.set_ylim(0, max(vals) + 0.13)
        estilizar_ax(ax, "Evaluación por Coeficiente de Silueta", "Número de clústeres (k)", "Silueta promedio")
        st.pyplot(fig)

    with g_clu:
        fig, ax = plt.subplots(figsize=(6.8, 3.8), facecolor="#FFFFFF")
        paleta_seg = [PALETTE["menta_text"], PALETTE["lavanda_text"], PALETTE["durazno_text"]]
        for idx_s, (seg, grp) in enumerate(df_filt.groupby("segmento")):
            ax.scatter(grp["temp_limpia"], grp["consumo_limpio"], label=seg, color=paleta_seg[idx_s % len(paleta_seg)], s=58, alpha=0.85)
        if mostrar_outliers:
            out_df = df_filt[df_filt["outlier_temp"] | df_filt["outlier_consumo"]]
            if not out_df.empty:
                ax.scatter(out_df["temp_limpia"], out_df["consumo_limpio"], facecolors="none", edgecolors="#D9534F", s=155, linewidths=1.8, label="Anomalía Tukey")
        estilizar_ax(ax, f"Mapa de Segmentos K-means (k = {resumen['mejor_k']})", "Temperatura limpia (°C)", "Consumo limpio (kWh)")
        ax.legend(frameon=False, fontsize=8.5)
        st.pyplot(fig)

    s1, s2 = st.columns(2)
    with s1:
        st.markdown(
            """
            <div class="panel-card">
                <h4>🟢 Perfil 1 · Operación Ligera (Bajo Consumo)</h4>
                <p>Sesiones con baja exigencia de CPU, temperaturas menores a 27 °C y bajo consumo energético, típicas de turnos Matutino y Nocturno.</p>
                <div class="note-mint">
                    <strong>Acción recomendada:</strong> Activar suspensión automática tras 15 minutos de inactividad y reducir climatización en bloques poco ocupados.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with s2:
        st.markdown(
            """
            <div class="panel-card">
                <h4>🟣 Perfil 2 · Carga Moderada-Alta Estable</h4>
                <p>Sesiones prolongadas de cómputo intensivo en horario Vespertino con temperaturas entre 28 °C y 33 °C.</p>
                <div class="note-lavender">
                    <strong>Acción recomendada:</strong> Balancear software pesado entre estaciones, limpiar filtros de aire trimestralmente y priorizar enfriamiento vespertino.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ==============================================================================
# VISTA 6: UNIDAD 6 · SIMULADOR INTERACTIVO & STORYTELLING
# ==============================================================================
elif vista_activa == "✨ U6 · Simulador & Storytelling":
    header_vista(
        "🚀 Unidad 6 · Comunicación Ejecutiva y Toma de Decisiones",
        "✨ Simulador de Ahorro Energético y Data Storytelling",
        "Proyecta el impacto económico y energético de aplicar las recomendaciones del análisis y explora el dataset completo.",
    )

    st.markdown("### 🎛️ Simulador de Impacto Operativo")
    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        reduccion_vesp = st.slider("📉 Reducción de picos en turno Vespertino (%)", 5, 35, 15)
    with sc2:
        ahorro_nocturno = st.slider("🌙 Ahorro por suspensión en turno Nocturno (%)", 5, 40, 20)
    with sc3:
        tarifa_kwh = st.number_input("💲 Tarifa eléctrica estimada ($ MXN / kWh)", min_value=1.0, max_value=10.0, value=3.20, step=0.10)

    consumo_actual = df["consumo_limpio"].sum()
    cons_vesp = df[df["turno"] == "Vespertino"]["consumo_limpio"].sum()
    cons_noct = df[df["turno"] == "Nocturno"]["consumo_limpio"].sum()
    kwh_ahorrados = cons_vesp * (reduccion_vesp / 100.0) + cons_noct * (ahorro_nocturno / 100.0)
    ahorro_pesos_ciclo = kwh_ahorrados * tarifa_kwh * 20

    r1, r2, r3 = st.columns(3)
    with r1:
        kpi_card("⚡ Ahorro por Muestra", f"{kwh_ahorrados:.2f} kWh", f"{(kwh_ahorrados/consumo_actual)*100:.1f}% del consumo total", PALETTE["menta_soft"], PALETTE["menta_text"])
    with r2:
        kpi_card("💰 Ahorro Semestral Est.", f"${ahorro_pesos_ciclo:,.2f} MXN", "Proyección a 20 semanas", PALETTE["lavanda_soft"], PALETTE["lavanda_text"])
    with r3:
        kpi_card("🌱 Reducción CO₂ Est.", f"{kwh_ahorrados * 20 * 0.435:.1f} kg CO₂", "Factor emisión eléctrico", PALETTE["cielo_soft"], PALETTE["cielo_text"])

    st.markdown(
        """
        <div class="panel-card">
            <h4>📖 Síntesis Ejecutiva (Data Storytelling)</h4>
            <p>
                <strong>Hallazgo central:</strong> El consumo eléctrico del laboratorio responde fuertemente a la temperatura operativa
                (<em>r</em> = 0.98) y aumenta de forma estadísticamente significativa durante el turno vespertino (<em>p</em> &lt; 0.001).
                Además, la detección por Tukey evidenció picos anómalos recurrentes en la estación <code>EST-20</code>.<br><br>
                <strong>Plan de acción recomendado:</strong> (1) Mantenimiento térmico inmediato a <code>EST-20</code>; (2) gestión
                inteligente de aire acondicionado y balanceo de prácticas en el turno vespertino; y (3) suspensión automática
                de equipos en horarios de baja demanda.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("📋 Ver y descargar dataset procesado por Java (datos_procesados.csv)"):
        st.dataframe(df_filt, use_container_width=True, hide_index=True)
        csv_bytes = df_filt.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Descargar CSV filtrado",
            data=csv_bytes,
            file_name="laboratorio_filtrado.csv",
            mime="text/csv",
        )