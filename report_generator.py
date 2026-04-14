import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")  # modo sin pantalla — genera imágenes sin abrir ventanas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from pathlib import Path
import tempfile
import logging

logger = logging.getLogger(__name__)

def _generar_graficos(df: pd.DataFrame, tmp_dir: str) -> dict:
    """Genera los gráficos y los guarda como imágenes temporales."""
    rutas = {}

    # ── Gráfico 1: Distribución por rating (barras) ──────────────────
    fig, ax = plt.subplots(figsize=(6, 3))
    conteo = df["rating"].value_counts().sort_index()
    ax.bar([str(r) + "★" for r in conteo.index], conteo.values, color="#5c6bc0")
    ax.set_title("Distribución por Rating")
    ax.set_xlabel("Rating")
    ax.set_ylabel("Cantidad de libros")
    plt.tight_layout()
    ruta = f"{tmp_dir}/grafico_rating.png"
    fig.savefig(ruta, dpi=100)
    plt.close(fig)
    rutas["rating"] = ruta

    # ── Gráfico 2: Histograma de precios ─────────────────────────────
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.hist(df["price"], bins=20, color="#66bb6a", edgecolor="white")
    ax.set_title("Distribución de Precios")
    ax.set_xlabel("Precio (£)")
    ax.set_ylabel("Cantidad de libros")
    plt.tight_layout()
    ruta = f"{tmp_dir}/grafico_precios.png"
    fig.savefig(ruta, dpi=100)
    plt.close(fig)
    rutas["precios"] = ruta

    # ── Gráfico 3: Disponibilidad (torta) ────────────────────────────
    fig, ax = plt.subplots(figsize=(5, 4))
    conteo_disp = df["availability"].value_counts()
    ax.pie(conteo_disp.values, labels=conteo_disp.index, autopct="%1.1f%%",
           colors=["#66bb6a", "#ef5350", "#ffd54f"])
    ax.set_title("Disponibilidad")
    plt.tight_layout()
    ruta = f"{tmp_dir}/grafico_disponibilidad.png"
    fig.savefig(ruta, dpi=100)
    plt.close(fig)
    rutas["disponibilidad"] = ruta

    return rutas

def generate_report(df_filtered: pd.DataFrame, df_highlighted: pd.DataFrame,
                    output_path: str, search_term: str = "") -> str:
    """Genera el PDF completo con métricas, gráficos y libros destacados."""
    
    Path(output_path).parent.mkdir(exist_ok=True)
    styles = getSampleStyleSheet()

    # Estilos personalizados
    titulo_style = ParagraphStyle("titulo", parent=styles["Title"], fontSize=20, spaceAfter=12)
    h2_style = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=14, spaceAfter=8)
    normal_style = styles["Normal"]

    # Calcular métricas
    precio_prom = df_filtered["price"].mean()
    precio_med  = df_filtered["price"].median()
    precio_min  = df_filtered["price"].min()
    precio_max  = df_filtered["price"].max()
    rating_prom = df_filtered["rating"].mean()
    total       = len(df_filtered)
    in_stock    = (df_filtered["availability"] == "In stock").sum()

    # Generar gráficos en carpeta temporal
    with tempfile.TemporaryDirectory() as tmp_dir:
        graficos = _generar_graficos(df_filtered, tmp_dir)

        # Armar contenido del PDF como lista de elementos
        contenido = []

        # ── Título ────────────────────────────────────────────────────
        contenido.append(Paragraph("📚 Reporte de Libros — books.toscrape.com", titulo_style))
        contenido.append(Spacer(1, 0.2 * inch))

        # ── Resumen ejecutivo ─────────────────────────────────────────
        contenido.append(Paragraph("Resumen Ejecutivo", h2_style))
        resumen = (f"Este reporte analiza <b>{total}</b> libros extraídos del sitio books.toscrape.com. "
                   f"El dataset filtrado incluye libros con precios entre £{precio_min:.2f} y £{precio_max:.2f}, "
                   f"con un rating promedio de {rating_prom:.1f} estrellas. "
                   f"El <b>{in_stock/total*100:.1f}%</b> de los libros están disponibles en stock.")
        if search_term:
            resumen += f" Búsqueda aplicada: '<i>{search_term}</i>'."
        contenido.append(Paragraph(resumen, normal_style))
        contenido.append(Spacer(1, 0.3 * inch))

        # ── Métricas ──────────────────────────────────────────────────
        contenido.append(Paragraph("Métricas del Dataset Filtrado", h2_style))
        datos_tabla = [
            ["Métrica", "Valor"],
            ["Total de libros",         str(total)],
            ["Precio promedio",         f"£{precio_prom:.2f}"],
            ["Precio mediano",          f"£{precio_med:.2f}"],
            ["Precio mínimo",           f"£{precio_min:.2f}"],
            ["Precio máximo",           f"£{precio_max:.2f}"],
            ["Rating promedio",         f"{rating_prom:.2f} ★"],
            ["Libros en stock",         f"{in_stock} ({in_stock/total*100:.1f}%)"],
        ]
        tabla = Table(datos_tabla, colWidths=[3 * inch, 2 * inch])
        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#5c6bc0")),
            ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
            ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f5f5f5"), colors.white]),
            ("GRID",       (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING",    (0, 0), (-1, -1), 6),
        ]))
        contenido.append(tabla)
        contenido.append(Spacer(1, 0.4 * inch))

        # ── Gráficos ──────────────────────────────────────────────────
        contenido.append(Paragraph("Visualizaciones", h2_style))
        for clave in ["rating", "precios", "disponibilidad"]:
            contenido.append(Image(graficos[clave], width=5 * inch, height=2.8 * inch))
            contenido.append(Spacer(1, 0.2 * inch))

        # ── Libros destacados ─────────────────────────────────────────
        contenido.append(Paragraph("Libros Destacados", h2_style))
        df_dest = df_highlighted.head(10) if not df_highlighted.empty else df_filtered.head(10)
        filas = [["Título", "Precio", "Rating", "URL"]]
        for _, row in df_dest.iterrows():
            filas.append([
                Paragraph(str(row["title"])[:60], normal_style),
                f"£{row['price']:.2f}",
                "★" * int(row["rating"]),
                Paragraph(str(row["product_url"])[:50], normal_style),
            ])
        tabla_dest = Table(filas, colWidths=[2.2*inch, 0.8*inch, 0.8*inch, 2.7*inch])
        tabla_dest.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#5c6bc0")),
            ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
            ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f5f5f5"), colors.white]),
            ("GRID",       (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING",    (0, 0), (-1, -1), 5),
            ("VALIGN",     (0, 0), (-1, -1), "TOP"),
        ]))
        contenido.append(tabla_dest)

        # ── Generar el PDF ────────────────────────────────────────────
        doc = SimpleDocTemplate(output_path, pagesize=letter,
                                 leftMargin=inch, rightMargin=inch,
                                 topMargin=inch, bottomMargin=inch)
        doc.build(contenido)

    logger.info(f"PDF generado: {output_path}")
    return output_path

