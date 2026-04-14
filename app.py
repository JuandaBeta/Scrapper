import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import os
import sys
import logging
import pandas as pd
from pathlib import Path

import scraper
import report_generator

logger = logging.getLogger(__name__)

# ── Colores ────────────────────────────────────────────────────────────────────
BG     = "#1e2130"
BG2    = "#252a3d"
FG     = "#e8eaf6"
ACCENT = "#5c6bc0"
ACCENT2= "#7986cb"
GREEN  = "#66bb6a"
GOLD   = "#ffd54f"
MONO   = ("Courier", 9)


class BooksApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("📚 Books Analyzer — books.toscrape.com")
        self.geometry("1200x780")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.minsize(900, 600)

        self.df_all        = pd.DataFrame()
        self.df_filtered   = pd.DataFrame()
        self.df_highlighted= pd.DataFrame()

        self._try_load_existing()
        self._build_ui()

    # ── Carga automática de datos ──────────────────────────────────────────────

    def _try_load_existing(self):
        csv_path = Path("output/books.csv")
        if csv_path.exists():
            try:
                self.df_all      = pd.read_csv(csv_path)
                self.df_filtered = self.df_all.copy()
                logger.info(f"Datos cargados desde {csv_path} ({len(self.df_all)} libros)")
            except Exception as e:
                logger.warning(f"No se pudo cargar CSV: {e}")

    # ── Construcción de la UI ──────────────────────────────────────────────────

    def _build_ui(self):
        self._build_header()
        self._build_statusbar()
        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, padx=12, pady=6)
        main.columnconfigure(0, weight=1, minsize=260)
        main.columnconfigure(1, weight=3)
        main.rowconfigure(0, weight=1)
        self._build_sidebar(main)
        self._build_table(main)
        

    def _build_header(self):
        hdr = tk.Frame(self, bg=ACCENT, height=52)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="📚  Books Analyzer", bg=ACCENT, fg="white",
                 font=("Helvetica", 16, "bold")).pack(side="left", padx=18, pady=8)
        tk.Label(hdr, text="Fuente: books.toscrape.com", bg=ACCENT, fg="#c5cae9",
                 font=("Helvetica", 9)).pack(side="right", padx=18)

    def _build_sidebar(self, parent):
        side = tk.Frame(parent, bg=BG2)
        side.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)
        side.columnconfigure(0, weight=1)

        # ── Scraping ──────────────────────────────────────────────────
        self._section(side, "⬇  Obtener datos")

        tk.Label(side, text="Mínimo de libros a extraer:", bg=BG2, fg=FG,
                 font=("Helvetica", 9)).pack(anchor="w", padx=12, pady=(2, 0))
        self.var_min_books = tk.IntVar(value=300)
        ttk.Spinbox(side, from_=50, to=1000, textvariable=self.var_min_books,
                    increment=50, width=8).pack(anchor="w", padx=12, pady=2)

        self.btn_scrape = self._button(side, "🌐  Iniciar Scraping",
                                       self._start_scraping, color=GREEN)

        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(side, variable=self.progress_var,
                                        maximum=100, mode="determinate", length=220)
        self.progress.pack(padx=12, pady=(4, 0), fill="x")

        self.lbl_progress = tk.Label(side, text="", bg=BG2, fg=GOLD, font=MONO)
        self.lbl_progress.pack(anchor="w", padx=12)

        tk.Frame(side, bg=BG2, height=10).pack()

        # ── Filtros ───────────────────────────────────────────────────
        self._section(side, "🔍  Filtros")

        tk.Label(side, text="Buscar por título:", bg=BG2, fg=FG,
                 font=("Helvetica", 9)).pack(anchor="w", padx=12, pady=(4, 0))
        self.var_search = tk.StringVar()
        self.var_search.trace_add("write", lambda *_: self._apply_filters())
        tk.Entry(side, textvariable=self.var_search, bg="#2e3250", fg=FG,
                 insertbackground=FG, relief="flat",
                 font=("Helvetica", 10)).pack(fill="x", padx=12, pady=2)

        tk.Label(side, text="Precio mínimo (£):", bg=BG2, fg=FG,
                 font=("Helvetica", 9)).pack(anchor="w", padx=12, pady=(4, 0))
        self.var_price_min = tk.DoubleVar(value=0.0)
        tk.Entry(side, textvariable=self.var_price_min, bg="#2e3250", fg=FG,
                 insertbackground=FG, relief="flat", width=10).pack(anchor="w", padx=12, pady=2)

        tk.Label(side, text="Precio máximo (£):", bg=BG2, fg=FG,
                 font=("Helvetica", 9)).pack(anchor="w", padx=12, pady=(2, 0))
        self.var_price_max = tk.DoubleVar(value=999.0)
        tk.Entry(side, textvariable=self.var_price_max, bg="#2e3250", fg=FG,
                 insertbackground=FG, relief="flat", width=10).pack(anchor="w", padx=12, pady=2)

        tk.Label(side, text="Rating mínimo:", bg=BG2, fg=FG,
                 font=("Helvetica", 9)).pack(anchor="w", padx=12, pady=(4, 0))
        self.var_rating = tk.IntVar(value=1)
        rating_frame = tk.Frame(side, bg=BG2)
        rating_frame.pack(anchor="w", padx=12, pady=2)
        for r in range(1, 6):
            tk.Radiobutton(rating_frame, text="★" * r, variable=self.var_rating,
                           value=r, bg=BG2, fg=GOLD, selectcolor=BG2,
                           activebackground=BG2, activeforeground=GOLD,
                           font=("Helvetica", 9),
                           command=self._apply_filters).pack(side="left", padx=2)

        self._button(side, "✅  Aplicar filtros", self._apply_filters, color=ACCENT2)
        tk.Frame(side, bg=BG2, height=10).pack()

        # ── Acciones ──────────────────────────────────────────────────
        self._section(side, "📄  Acciones")
        self._button(side, "📊  Generar PDF",         self._generate_pdf,  color=ACCENT)
        self._button(side, "💾  Exportar CSV filtrado", self._export_csv,  color="#78909c")
        tk.Frame(side, bg=BG2, height=4).pack()

        # ── Resumen ───────────────────────────────────────────────────
        self._section(side, "ℹ  Resumen")
        self.lbl_total = tk.Label(side, text="Total dataset: —", bg=BG2, fg=FG, font=MONO)
        self.lbl_total.pack(anchor="w", padx=12)
        self.lbl_shown = tk.Label(side, text="Mostrando: —",     bg=BG2, fg=GOLD, font=MONO)
        self.lbl_shown.pack(anchor="w", padx=12)
        self.lbl_avg   = tk.Label(side, text="Precio promedio: —", bg=BG2, fg=FG, font=MONO)
        self.lbl_avg.pack(anchor="w", padx=12, pady=(0, 8))

    def _build_table(self, parent):
        frame = tk.Frame(parent, bg=BG)
        frame.grid(row=0, column=1, sticky="nsew", pady=4)
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)

        # Barra sobre la tabla
        toolbar = tk.Frame(frame, bg=BG2, height=36)
        toolbar.grid(row=0, column=0, sticky="ew")
        tk.Label(toolbar, text="📋  Resultados filtrados", bg=BG2, fg=FG,
                 font=("Helvetica", 10, "bold")).pack(side="left", padx=10, pady=6)
        tk.Button(toolbar, text="⭐  Marcar selección como Destacados",
                  bg=ACCENT, fg="white", relief="flat", cursor="hand2",
                  font=("Helvetica", 9),
                  command=self._mark_highlighted).pack(side="right", padx=8, pady=4)

        # Tabla
        cols = ("title", "price", "rating", "availability", "product_url")
        col_widths = {"title": 320, "price": 80, "rating": 90,
                      "availability": 120, "product_url": 280}

        tv_frame = tk.Frame(frame, bg=BG)
        tv_frame.grid(row=1, column=0, sticky="nsew")
        tv_frame.rowconfigure(0, weight=1)
        tv_frame.columnconfigure(0, weight=1)

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Books.Treeview",
                        background="#1a1f33", foreground=FG,
                        fieldbackground="#1a1f33", rowheight=24,
                        font=("Helvetica", 9))
        style.configure("Books.Treeview.Heading",
                        background=ACCENT, foreground="white",
                        font=("Helvetica", 9, "bold"), relief="flat")
        style.map("Books.Treeview",
                  background=[("selected", ACCENT2)],
                  foreground=[("selected", "white")])

        self.tree = ttk.Treeview(tv_frame, columns=cols, show="headings",
                                 selectmode="extended", style="Books.Treeview")
        labels = {"title": "Título", "price": "Precio (£)", "rating": "Rating ★",
                  "availability": "Disponibilidad", "product_url": "URL"}
        for col in cols:
            self.tree.heading(col, text=labels[col],
                              command=lambda c=col: self._sort_column(c))
            self.tree.column(col, width=col_widths[col], anchor="w")

        vsb = ttk.Scrollbar(tv_frame, orient="vertical",   command=self.tree.yview)
        hsb = ttk.Scrollbar(tv_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        self.tree.tag_configure("highlighted", background="#4a4000", foreground=GOLD)
        self._refresh_table()

    def _build_statusbar(self):
        status = tk.Frame(self, bg="#111520", height=24)
        status.pack(fill="x", side="bottom")
        self.lbl_status = tk.Label(status, text="Listo.", bg="#111520", fg="#78909c",
                                   font=("Helvetica", 8), anchor="w")
        self.lbl_status.pack(side="left", padx=10, pady=2)

    # ── Widgets helper ─────────────────────────────────────────────────────────

    def _section(self, parent, title):
        tk.Label(parent, text=title, bg=BG2, fg=ACCENT2,
                 font=("Helvetica", 9, "bold")).pack(anchor="w", padx=12, pady=(10, 2))
        tk.Frame(parent, bg=ACCENT, height=1).pack(fill="x", padx=12)

    def _button(self, parent, text, command, color=ACCENT):
        btn = tk.Button(parent, text=text, command=command,
                        bg=color, fg="white", relief="flat",
                        activebackground=ACCENT2, activeforeground="white",
                        cursor="hand2", font=("Helvetica", 9, "bold"),
                        pady=6, padx=8)
        btn.pack(fill="x", padx=12, pady=(6, 2))
        return btn

    # ── Lógica ─────────────────────────────────────────────────────────────────

    def _start_scraping(self):
        if not self.df_all.empty:
            if not messagebox.askyesno("Confirmar",
                                       "Ya hay datos cargados. ¿Deseas volver a scrapear?"):
                return
        self.btn_scrape.config(state="disabled", text="⏳  Scrapeando…")
        self.progress_var.set(0)
        target = self.var_min_books.get()
        self._set_status(f"Iniciando scraping de {target} libros…")

        def run():
            def cb(current, total):
                pct = min(current / total * 100, 99)
                self.progress_var.set(pct)
                self.lbl_progress.config(text=f"{current}/{total} libros")
                self.update_idletasks()

            df = scraper.scrape_books(min_books=target, callback=cb)
            scraper.save_outputs(df)
            self.df_all        = df
            self.df_filtered   = df.copy()
            self.df_highlighted= pd.DataFrame()
            self.progress_var.set(100)
            self.lbl_progress.config(text=f"{len(df)} libros obtenidos ✓")
            self.after(0, self._refresh_table)
            self.after(0, lambda: self.btn_scrape.config(
                state="normal", text="🌐  Iniciar Scraping"))
            self.after(0, lambda: self._set_status(
                f"Scraping completo. {len(df)} libros guardados."))

        threading.Thread(target=run, daemon=True).start()

    def _apply_filters(self):
        if self.df_all.empty:
            return
        search = self.var_search.get().strip().lower()
        pmin   = self.var_price_min.get()
        pmax   = self.var_price_max.get()
        rmin   = self.var_rating.get()

        df = self.df_all.copy()
        if search:
            df = df[df["title"].str.lower().str.contains(search, na=False)]
        df = df[(df["price"] >= pmin) & (df["price"] <= pmax)]
        df = df[df["rating"] >= rmin]
        self.df_filtered = df
        self._refresh_table()

    def _refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        if self.df_filtered.empty:
            self._update_summary()
            return
        highlighted_urls = (set(self.df_highlighted["product_url"])
                            if not self.df_highlighted.empty else set())
        for _, row in self.df_filtered.iterrows():
            tag = "highlighted" if row["product_url"] in highlighted_urls else ""
            self.tree.insert("", "end", values=(
                row["title"], f"£{row['price']:.2f}",
                "★" * int(row["rating"]),
                row["availability"], row["product_url"],
            ), tags=(tag,))
        self._update_summary()

    def _update_summary(self):
        n_all = len(self.df_all)
        n_fil = len(self.df_filtered)
        self.lbl_total.config(text=f"Total dataset: {n_all}")
        self.lbl_shown.config(text=f"Mostrando: {n_fil}")
        if n_fil > 0:
            avg = self.df_filtered["price"].mean()
            self.lbl_avg.config(text=f"Precio promedio: £{avg:.2f}")
        self._set_status(f"{n_fil} libros mostrados.")

    def _mark_highlighted(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Sin selección",
                                "Selecciona filas en la tabla para marcarlas como destacadas.")
            return
        rows = []
        for item in selected:
            vals = self.tree.item(item, "values")
            price  = float(vals[1].replace("£", ""))
            rating = len(vals[2])
            rows.append({"title": vals[0], "price": price, "rating": rating,
                         "availability": vals[3], "product_url": vals[4]})
        self.df_highlighted = pd.DataFrame(rows)
        messagebox.showinfo("Marcados", f"{len(rows)} libros marcados como destacados.")
        self._refresh_table()

    def _generate_pdf(self):
        if self.df_filtered.empty:
            messagebox.showwarning("Sin datos",
                                   "Aplica filtros o realiza el scraping primero.")
            return
        out = filedialog.asksaveasfilename(
            defaultextension=".pdf", filetypes=[("PDF", "*.pdf")],
            initialfile="report.pdf", initialdir="output",
        )
        if not out:
            return
        self._set_status("Generando PDF…")
        self.update_idletasks()
        try:
            path = report_generator.generate_report(
                df_filtered=self.df_filtered,
                df_highlighted=self.df_highlighted if not self.df_highlighted.empty
                               else self.df_filtered,
                output_path=out,
                search_term=self.var_search.get().strip(),
            )
            self._set_status(f"PDF generado: {path}")
            if messagebox.askyesno("✅ Listo", f"PDF generado en:\n{path}\n\n¿Abrir ahora?"):
                if sys.platform == "win32":
                    os.startfile(path)
                else:
                    os.system(f"xdg-open '{path}'")
        except Exception as e:
            logger.error(f"Error generando PDF: {e}", exc_info=True)
            messagebox.showerror("Error", f"No se pudo generar el PDF:\n{e}")

    def _export_csv(self):
        if self.df_filtered.empty:
            messagebox.showwarning("Sin datos", "No hay datos para exportar.")
            return
        out = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV", "*.csv")],
            initialfile="filtered_books.csv", initialdir="output",
        )
        if out:
            self.df_filtered.to_csv(out, index=False, encoding="utf-8")
            self._set_status(f"CSV exportado: {out}")

    def _sort_column(self, col):
        if self.df_filtered.empty:
            return
        self.df_filtered = self.df_filtered.sort_values(col, ascending=True)
        self._refresh_table()

    def _set_status(self, msg):
        self.lbl_status.config(text=msg)
        logger.info(msg)


if __name__ == "__main__":
    app = BooksApp()
    app.mainloop()