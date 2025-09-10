# FindJobFramework/db_ide_tkm.py
# Versione corretta per tkinter standard
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import sqlite3
import os
import webbrowser

DB_FILE = "FindJobFramework.db"


class DatabaseIDE:
    """
    Una semplice interfaccia grafica per eseguire query sul database SQLite,
    realizzata con tkinter standard.
    """

    def __init__(self, root):
        self.root = root
        self.root.title("FindJobFramework - Database IDE")
        self.root.geometry("900x700")
        self.current_results = {}

        # --- Layout Principale ---
        main_frame = ttk.Frame(root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Frame per l'Input della Query ---
        query_frame = ttk.LabelFrame(main_frame, text="Query SQL", padding="10")
        query_frame.pack(fill=tk.X, pady=(0, 10))

        # Frame interno per query text e button
        query_inner_frame = ttk.Frame(query_frame)
        query_inner_frame.pack(fill=tk.BOTH, expand=True)

        self.query_text = scrolledtext.ScrolledText(query_inner_frame, height=8, font=("Courier New", 10))
        self.query_text.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=(0, 10))
        self.query_text.insert(tk.END, "SELECT * FROM jobs ORDER BY score DESC LIMIT 50;")

        execute_button = ttk.Button(query_inner_frame, text="Esegui", command=self.execute_query)
        execute_button.pack(side=tk.RIGHT, fill=tk.Y)

        # --- Frame per i Risultati ---
        results_frame = ttk.LabelFrame(main_frame, text="Risultati (doppio clic per dettagli)", padding="10")
        results_frame.pack(fill=tk.BOTH, expand=True)

        # Frame per treeview e scrollbars
        tree_frame = ttk.Frame(results_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        # Treeview con scrollbars
        self.tree = ttk.Treeview(tree_frame, show='headings')

        # Scrollbars
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        vsb.pack(side='right', fill='y')
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        hsb.pack(side='bottom', fill='x')

        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<Double-1>", self.show_record_details)

        # --- Barra di Stato ---
        self.status_var = tk.StringVar()
        status_bar = ttk.Label(root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=5)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        self.check_db_exists()

    def check_db_exists(self):
        """Controlla se il file del database esiste."""
        if not os.path.exists(DB_FILE):
            self.status_var.set(f"Errore: Database '{DB_FILE}' non trovato.")
            messagebox.showerror("Errore Database",
                                 f"Il file del database '{DB_FILE}' non è stato trovato.\n\n"
                                 "Assicurati di aver eseguito lo scraper ('run_scraper.py') almeno una volta.")
            self.root.destroy()
        else:
            self.status_var.set(f"Connesso a '{DB_FILE}'. Pronto per eseguire le query.")

    def execute_query(self):
        """Esegue la query SQL inserita e mostra i risultati."""
        query = self.query_text.get("1.0", tk.END).strip()
        if not query:
            self.status_var.set("Errore: La query non può essere vuota.")
            return

        conn = None
        try:
            conn = sqlite3.connect(DB_FILE)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(query)

            # Pulisce la Treeview
            for i in self.tree.get_children():
                self.tree.delete(i)
            self.tree["columns"] = []
            self.current_results.clear()

            if cursor.description:
                columns = [desc[0] for desc in cursor.description]

                # Definisce quali colonne mostrare nella tabella principale per non renderla troppo affollata
                display_columns = ['id', 'title', 'company', 'location', 'score', 'source']
                self.tree["columns"] = display_columns

                for col in display_columns:
                    self.tree.heading(col, text=col)
                    self.tree.column(col, width=120, anchor='w')

                rows = cursor.fetchall()
                for row in rows:
                    row_dict = dict(row)
                    values_to_display = [row_dict.get(col, '') for col in display_columns]
                    item_id = self.tree.insert("", "end", values=values_to_display)
                    self.current_results[item_id] = row_dict

                self.status_var.set(f"Query eseguita con successo. Trovate {len(rows)} righe.")
            else:
                conn.commit()
                self.status_var.set(f"Query eseguita con successo. {cursor.rowcount} righe modificate.")

        except sqlite3.Error as e:
            self.status_var.set(f"Errore SQL: {e}")
            messagebox.showerror("Errore SQL", f"Si è verificato un errore durante l'esecuzione della query:\n\n{e}")
        finally:
            if conn:
                conn.close()

    def show_record_details(self, event):
        """Mostra una finestra di dettaglio per la riga selezionata."""
        selected_item_id = self.tree.focus()
        if not selected_item_id:
            return

        record_data = self.current_results.get(selected_item_id)
        if not record_data:
            return

        detail_window = tk.Toplevel(self.root)
        detail_window.title(f"Dettaglio Annuncio ID: {record_data.get('id', 'N/A')}")
        detail_window.geometry("700x550")

        detail_frame = ttk.Frame(detail_window, padding="15")
        detail_frame.pack(fill=tk.BOTH, expand=True)

        link = record_data.get('link', '#')
        link_button = ttk.Button(
            detail_frame,
            text="Apri Link Annuncio Originale",
            command=lambda: self.open_link(link)
        )
        link_button.pack(fill=tk.X, pady=(0, 10))
        if not link or not link.startswith('http'):
            link_button.config(state=tk.DISABLED)

        details_text = scrolledtext.ScrolledText(detail_frame, wrap=tk.WORD, font=("Helvetica", 10))
        details_text.pack(fill=tk.BOTH, expand=True)

        for key, value in record_data.items():
            details_text.insert(tk.END, f"{key.upper()}:\n", ("bold",))
            details_text.insert(tk.END, f"{value}\n\n")

        details_text.tag_config("bold", font=("Helvetica", 11, 'bold'))
        details_text.config(state=tk.DISABLED)

    def open_link(self, url):
        """Apre un URL nel browser predefinito."""
        if url and url.startswith('http'):
            try:
                webbrowser.open_new_tab(url)
                self.status_var.set(f"Apertura link: {url}")
            except Exception as e:
                self.status_var.set(f"Errore apertura link: {e}")
                messagebox.showerror("Errore Browser", f"Impossibile aprire il link:\n{e}")
        else:
            self.status_var.set(f"Link non valido: {url}")
            messagebox.showwarning("Link non Valido", "Il link per questo annuncio non è valido o mancante.")


if __name__ == "__main__":
    root = tk.Tk()
    app = DatabaseIDE(root)
    root.mainloop()
