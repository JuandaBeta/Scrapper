# 📚 Books Analyzer - Web Scraping & BI Reporting

Este proyecto es una herramienta avanzada de **Automatización de Web Scraping** y **Business Intelligence** diseñada para extraer, procesar y analizar datos del portal `books.toscrape.com`. Incluye una interfaz gráfica moderna y la capacidad de generar informes ejecutivos en PDF con gráficos dinámicos.



## ✨ Características Principales

* **Scraping Robusto:** Implementado con `requests` y `BeautifulSoup4`. Incluye un sistema de gestión de errores con **reintentos automáticos** y manejo de estados HTTP.
* **Interfaz Gráfica (GUI):** Construida con `Tkinter` bajo una arquitectura orientada a objetos. Utiliza un tema oscuro personalizado y procesamiento **multihilo (threading)** para evitar el bloqueo de la UI durante la extracción.
* **Análisis de Datos:** Procesamiento de métricas clave (precios promedio, distribución de ratings y disponibilidad) utilizando `Pandas`.
* **Visualización de Datos:** Generación de gráficos (Barras, Histogramas y Torta) con `Matplotlib` en modo *non-interactive* (`Agg`) para optimización de memoria.
* **Reportes PDF Profesionales:** Motor de maquetación con `ReportLab` que exporta tablas estilizadas, métricas y visualizaciones directamente a un documento listo para presentar.
* **Sistema de Logs:** Registro detallado de eventos en tiempo real guardado en `/logs` para auditoría técnica.

## 🛠️ Stack Tecnológico

| Herramienta | Uso |
| :--- | :--- |
| **Python 3.x** | Lenguaje base |
| **Pandas** | Procesamiento y limpieza de datos |
| **Matplotlib** | Generación de gráficos estadísticos |
| **BeautifulSoup4** | Parseo de HTML y extracción de datos |
| **ReportLab** | Creación y maquetación de PDFs |
| **Tkinter** | Desarrollo de la interfaz de usuario |

## 🚀 Instalación y Ejecución

1. **Clonar el repositorio:**
   ```bash
   git clone [https://github.com/JuandaBeta/Scrapper.git](https://github.com/JuandaBeta/Scrapper.git)
   cd Scrapper