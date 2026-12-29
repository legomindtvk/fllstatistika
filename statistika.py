import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import csv
import json
import os
from datetime import datetime

DATA_FILE = "fll_data.json"
STATUS_OPTIONS = ["ei toiminud", "toimis pooleldi", "toimis"]

# --- COLOR PALETTE ---
BG_DARK = "#0F172A"       # Slate 900 (Header & Timer)
BG_APP = "#F1F5F9"        # Slate 100 (Main background)
BG_CARD = "#FFFFFF"       # White (Cards/Panels)
TEXT_DARK = "#0F172A"
TEXT_MUTED = "#64748B"
TEXT_LIGHT = "#F8FAFC"

COLOR_PRIMARY = "#2563EB"   # Blue
COLOR_PRIMARY_H = "#1D4ED8"
COLOR_SUCCESS = "#16A34A"   # Green (Toimis)
COLOR_SUCCESS_BG = "#DCFCE7"
COLOR_WARN = "#D97706"      # Amber (Pooleldi)
COLOR_WARN_BG = "#FEF3C7"
COLOR_DANGER = "#DC2626"    # Red (Ei toiminud / Delete)
COLOR_DANGER_DARK = "#991B1B"  # Dark Red (Delete All)
COLOR_DANGER_BG = "#FEE2E2"
COLOR_BORDER = "#E2E8F0"


class FLLTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FLL Statistika & Taimer")
        self.root.geometry("1180x910")
        self.root.minsize(980, 790)
        self.root.configure(bg=BG_APP)

        # Timer variables
        self.time_left = 150  # 2:30
        self.timer_running = False
        self.timer_job = None

        # Data storage
        self.history = []
        self.mission_vars = {}
        self.mission_btn_groups = {}
        self.precision_var = tk.StringVar(value="6")
        self.unsaved_changes = False

        self.configure_styles()
        self.setup_ui()
        self.load_data()
        self.update_current_summary()
        self.update_stats()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def configure_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        # Treeview styling
        style.configure(
            "Treeview",
            background=BG_CARD,
            foreground=TEXT_DARK,
            rowheight=28,
            fieldbackground=BG_CARD,
            borderwidth=0,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview.Heading",
            background="#E2E8F0",
            foreground=TEXT_DARK,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padding=6
        )
        style.map("Treeview", background=[("selected", "#DBEAFE")], foreground=[("selected", TEXT_DARK)])

        # Notebook tabs
        style.configure("TNotebook", background=BG_CARD, borderwidth=0)
        style.configure("TNotebook.Tab", padding=[14, 7], font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", BG_CARD)], foreground=[("selected", COLOR_PRIMARY)])

    def make_button(self, parent, text, command, bg=COLOR_PRIMARY, fg=TEXT_LIGHT, font=("Segoe UI", 10, "bold"), padx=14, pady=7):
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=bg,
            activeforeground=fg,
            relief="flat",
            cursor="hand2",
            font=font,
            padx=padx,
            pady=pady,
            bd=0
        )

    def setup_ui(self):
        # --- TOP HEADER BAR ---
        header = tk.Frame(self.root, bg=BG_DARK, padx=20, pady=14)
        header.pack(fill=tk.X)

        # Left: Timer Block
        timer_box = tk.Frame(header, bg="#1E293B", padx=16, pady=10)
        timer_box.pack(side=tk.LEFT, padx=(0, 20))

        tk.Label(
            timer_box, text="MATCH TIMER", bg="#1E293B", fg="#94A3B8", font=("Segoe UI", 8, "bold")
        ).pack(anchor=tk.W)

        timer_row = tk.Frame(timer_box, bg="#1E293B")
        timer_row.pack()

        self.timer_label = tk.Label(
            timer_row, text="02:30", bg="#1E293B", fg=TEXT_LIGHT, font=("Consolas", 28, "bold")
        )
        self.timer_label.pack(side=tk.LEFT, padx=(0, 14))

        self.btn_start_timer = self.make_button(
            timer_row, "Start 2:30", self.toggle_timer, bg=COLOR_SUCCESS, padx=12, pady=6
        )
        self.btn_start_timer.pack(side=tk.LEFT, padx=3)

        self.btn_reset_timer = self.make_button(
            timer_row, "Reset", self.reset_timer, bg="#475569", padx=10, pady=6
        )
        self.btn_reset_timer.pack(side=tk.LEFT, padx=3)

        # Right: Summary & Action Buttons
        right_header = tk.Frame(header, bg=BG_DARK)
        right_header.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.summary_label = tk.Label(
            right_header,
            text="Toimis: 0   •   Pooleldi: 0   •   Ei toiminud: 15   •   Töötamise %: 0.0%",
            bg=BG_DARK,
            fg=TEXT_LIGHT,
            font=("Segoe UI", 13, "bold")
        )
        self.summary_label.pack(anchor=tk.W, pady=(2, 10))

        btn_row = tk.Frame(right_header, bg=BG_DARK)
        btn_row.pack(anchor=tk.W)

        self.btn_new_run = self.make_button(btn_row, "+ New 2:30 run", self.save_and_new_run, bg=COLOR_PRIMARY)
        self.btn_new_run.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_save = self.make_button(btn_row, "Save Data", self.save_data_manual, bg="#0D9488")
        self.btn_save.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_export = self.make_button(btn_row, "Download History (CSV)", self.export_csv, bg="#334155")
        self.btn_export.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_export_missions = self.make_button(
            btn_row, "Download Mission % (CSV)", self.export_mission_stats_csv, bg="#334155"
        )
        self.btn_export_missions.pack(side=tk.LEFT)

        self.save_status_label = tk.Label(
            btn_row, text="All saved", bg=BG_DARK, fg="#94A3B8", font=("Segoe UI", 9)
        )
        self.save_status_label.pack(side=tk.LEFT, padx=(12, 0))

        # --- MAIN CONTENT AREA ---
        content = tk.Frame(self.root, bg=BG_APP, padx=16, pady=14)
        content.pack(fill=tk.BOTH, expand=True)

        # Left Card: Missions (M01 - M15) + Precision + Save Run button
        left_card = tk.Frame(content, bg=BG_CARD, highlightbackground=COLOR_BORDER, highlightthickness=1)
        left_card.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 14))

        tk.Label(
            left_card,
            text="MISSIONS (M01 – M15)",
            bg=BG_CARD,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9, "bold"),
            padx=14,
            pady=10
        ).pack(anchor=tk.W)

        tk.Frame(left_card, bg=COLOR_BORDER, height=1).pack(fill=tk.X)

        # Scrollable Missions container
        scroll_container = tk.Frame(left_card, bg=BG_CARD)
        scroll_container.pack(fill=tk.BOTH, expand=True)

        canvas = tk.Canvas(scroll_container, bg=BG_CARD, highlightthickness=0, width=360)
        scrollbar = ttk.Scrollbar(scroll_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=BG_CARD, padx=12, pady=8)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Mission toggle rows
        for i in range(1, 16):
            key = f"M{i:02d}"
            var = tk.StringVar(value="ei toiminud")
            self.mission_vars[key] = var

            row = tk.Frame(scrollable_frame, bg=BG_CARD, pady=4)
            row.pack(fill=tk.X)

            tk.Label(
                row, text=key, bg=BG_CARD, fg=TEXT_DARK, font=("Segoe UI", 10, "bold"), width=4, anchor=tk.W
            ).pack(side=tk.LEFT)

            btn_group = {}
            for status, short_label in [
                ("ei toiminud", "Ei toiminud"),
                ("toimis pooleldi", "Pooleldi"),
                ("toimis", "Toimis")
            ]:
                b = tk.Button(
                    row,
                    text=short_label,
                    font=("Segoe UI", 9, "bold"),
                    relief="flat",
                    cursor="hand2",
                    padx=9,
                    pady=4,
                    bd=0,
                    command=lambda k=key, s=status: self.set_mission_status(k, s)
                )
                b.pack(side=tk.LEFT, padx=2)
                btn_group[status] = b

            self.mission_btn_groups[key] = btn_group
            self.refresh_mission_buttons(key)

        # Precision Tokens Card Footer
        tk.Frame(left_card, bg=COLOR_BORDER, height=1).pack(fill=tk.X)
        prec_row = tk.Frame(left_card, bg="#F8FAFC", padx=14, pady=10)
        prec_row.pack(fill=tk.X)

        tk.Label(
            prec_row, text="Precision Tokens:", bg="#F8FAFC", fg=TEXT_DARK, font=("Segoe UI", 10, "bold")
        ).pack(side=tk.LEFT)

        spin_prec = ttk.Spinbox(prec_row, from_=0, to=6, textvariable=self.precision_var, width=6, font=("Segoe UI", 11))
        spin_prec.pack(side=tk.RIGHT)

        # Save Run Button below missions & precision
        save_run_footer = tk.Frame(left_card, bg=BG_CARD, padx=14, pady=12)
        save_run_footer.pack(fill=tk.X)

        self.btn_save_run_bottom = self.make_button(
            save_run_footer,
            "Save Run",
            self.save_and_new_run,
            bg=COLOR_PRIMARY,
            font=("Segoe UI", 11, "bold"),
            pady=10
        )
        self.btn_save_run_bottom.pack(fill=tk.X)

        # --- RIGHT AREA: KPI Cards + Tabs ---
        right_area = tk.Frame(content, bg=BG_APP)
        right_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # KPI Cards Row
        kpi_row = tk.Frame(right_area, bg=BG_APP)
        kpi_row.pack(fill=tk.X, pady=(0, 12))

        self.kpi_runs = self.create_kpi_card(kpi_row, "TOTAL RUNS", "0")
        self.kpi_avg_pct = self.create_kpi_card(kpi_row, "AVG TÖÖTAMISE %", "0.0%")
        self.kpi_avg_toimis = self.create_kpi_card(kpi_row, "AVG 'TOIMIS'", "0.0")
        self.kpi_avg_prec = self.create_kpi_card(kpi_row, "AVG PRECISION", "0.0")

        # Tabs Card
        tabs_card = tk.Frame(right_area, bg=BG_CARD, highlightbackground=COLOR_BORDER, highlightthickness=1)
        tabs_card.pack(fill=tk.BOTH, expand=True)

        notebook = ttk.Notebook(tabs_card)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 1: Run History
        history_tab = tk.Frame(notebook, bg=BG_CARD, pady=6)
        notebook.add(history_tab, text="Run History")

        history_table_frame = tk.Frame(history_tab, bg=BG_CARD)
        history_table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("run", "time", "toimis", "pooleldi", "ei_toiminud", "percent", "precision")
        self.tree = ttk.Treeview(history_table_frame, columns=columns, show="headings")

        for col, heading, width in [
            ("run", "Run #", 55),
            ("time", "Timestamp", 145),
            ("toimis", "Toimis", 75),
            ("pooleldi", "Pooleldi", 80),
            ("ei_toiminud", "Ei toiminud", 90),
            ("percent", "Töötamise %", 100),
            ("precision", "Precision", 80)
        ]:
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor=tk.CENTER)

        tree_scroll = ttk.Scrollbar(history_table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scroll.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Delete Buttons below History Table
        history_btn_row = tk.Frame(history_tab, bg=BG_CARD, pady=8)
        history_btn_row.pack(fill=tk.X)

        self.btn_delete_all = self.make_button(
            history_btn_row,
            "Delete All Runs",
            self.delete_all_runs,
            bg=COLOR_DANGER_DARK,
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6
        )
        self.btn_delete_all.pack(side=tk.RIGHT, padx=(8, 0))

        self.btn_delete_run = self.make_button(
            history_btn_row,
            "Delete Selected Run",
            self.delete_selected_run,
            bg=COLOR_DANGER,
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6
        )
        self.btn_delete_run.pack(side=tk.RIGHT)

        # Tab 2: Per-Mission Statistics
        mission_tab = tk.Frame(notebook, bg=BG_CARD, pady=6)
        notebook.add(mission_tab, text="Per-Mission % (M01–M15)")

        m_columns = ("mission", "toimis", "pooleldi", "ei_toiminud", "percent")
        self.mission_tree = ttk.Treeview(mission_tab, columns=m_columns, show="headings")

        for col, heading, width in [
            ("mission", "Mission", 95),
            ("toimis", "Toimis", 95),
            ("pooleldi", "Toimis pooleldi", 120),
            ("ei_toiminud", "Ei toiminud", 105),
            ("percent", "Töötamise %", 115)
        ]:
            self.mission_tree.heading(col, text=heading)
            self.mission_tree.column(col, width=width, anchor=tk.CENTER)

        # Color tags for Per-Mission %
        self.mission_tree.tag_configure("high", background=COLOR_SUCCESS_BG, foreground="#14532D")
        self.mission_tree.tag_configure("mid", background=COLOR_WARN_BG, foreground="#78350F")
        self.mission_tree.tag_configure("low", background=COLOR_DANGER_BG, foreground="#7F1D1D")

        m_scroll = ttk.Scrollbar(mission_tab, orient=tk.VERTICAL, command=self.mission_tree.yview)
        self.mission_tree.configure(yscrollcommand=m_scroll.set)
        self.mission_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        m_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    def create_kpi_card(self, parent, title, value):
        card = tk.Frame(parent, bg=BG_CARD, highlightbackground=COLOR_BORDER, highlightthickness=1, padx=14, pady=10)
        card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)

        tk.Label(card, text=title, bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor=tk.W)
        val_lbl = tk.Label(card, text=value, bg=BG_CARD, fg=TEXT_DARK, font=("Segoe UI", 18, "bold"))
        val_lbl.pack(anchor=tk.W, pady=(2, 0))
        return val_lbl

    # --- MISSION BUTTON LOGIC ---
    def set_mission_status(self, key, status):
        self.mission_vars[key].set(status)
        self.refresh_mission_buttons(key)
        self.update_current_summary()

    def refresh_mission_buttons(self, key):
        current = self.mission_vars[key].get()
        for status, btn in self.mission_btn_groups[key].items():
            if status == current:
                if status == "toimis":
                    btn.config(bg=COLOR_SUCCESS, fg=TEXT_LIGHT)
                elif status == "toimis pooleldi":
                    btn.config(bg=COLOR_WARN, fg=TEXT_LIGHT)
                else:
                    btn.config(bg=COLOR_DANGER, fg=TEXT_LIGHT)
            else:
                btn.config(bg="#F1F5F9", fg=TEXT_MUTED)

    def calculate_percent(self, toimis, pooleldi, total=15):
        if total == 0:
            return 0.0
        return ((toimis + 0.5 * pooleldi) / total) * 100

    def update_current_summary(self):
        toimis = sum(1 for v in self.mission_vars.values() if v.get() == "toimis")
        pooleldi = sum(1 for v in self.mission_vars.values() if v.get() == "toimis pooleldi")
        ei_toiminud = sum(1 for v in self.mission_vars.values() if v.get() == "ei toiminud")
        pct = self.calculate_percent(toimis, pooleldi, len(self.mission_vars))

        self.summary_label.config(
            text=f"Toimis: {toimis}   •   Pooleldi: {pooleldi}   •   Ei toiminud: {ei_toiminud}   •   Töötamise %: {pct:.1f}%"
        )

    # --- TIMER LOGIC ---
    def toggle_timer(self):
        if not self.timer_running:
            if self.time_left <= 0:
                self.time_left = 150
            self.timer_running = True
            self.btn_start_timer.config(text="Pause", bg=COLOR_WARN)
            self.countdown()
        else:
            self.timer_running = False
            self.btn_start_timer.config(text="Resume", bg=COLOR_SUCCESS)
            if self.timer_job:
                self.root.after_cancel(self.timer_job)

    def countdown(self):
        if self.timer_running and self.time_left > 0:
            mins, secs = divmod(self.time_left, 60)
            self.timer_label.config(text=f"{mins:02d}:{secs:02d}")
            self.timer_label.config(fg="#F87171" if self.time_left <= 30 else TEXT_LIGHT)
            self.time_left -= 1
            self.timer_job = self.root.after(1000, self.countdown)
        elif self.time_left == 0:
            self.timer_running = False
            self.timer_label.config(text="00:00", fg="#F87171")
            self.btn_start_timer.config(text="Start 2:30", bg=COLOR_SUCCESS)
            messagebox.showinfo("Time's Up!", "The 2:30 match timer has ended!")

    def reset_timer(self):
        self.timer_running = False
        if self.timer_job:
            self.root.after_cancel(self.timer_job)
        self.time_left = 150
        self.timer_label.config(text="02:30", fg=TEXT_LIGHT)
        self.btn_start_timer.config(text="Start 2:30", bg=COLOR_SUCCESS)

    # --- RUN MANAGEMENT ---
    def save_and_new_run(self):
        run_number = len(self.history) + 1
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            precision = int(self.precision_var.get())
        except ValueError:
            precision = 0

        run_data = {
            "Run": run_number,
            "Timestamp": timestamp,
            "Precision": precision
        }

        toimis = pooleldi = ei_toiminud = 0
        for key, var in self.mission_vars.items():
            status = var.get()
            run_data[key] = status
            if status == "toimis":
                toimis += 1
            elif status == "toimis pooleldi":
                pooleldi += 1
            else:
                ei_toiminud += 1

        pct = self.calculate_percent(toimis, pooleldi, len(self.mission_vars))
        run_data["Toimis_Count"] = toimis
        run_data["Pooleldi_Count"] = pooleldi
        run_data["Ei_Toiminud_Count"] = ei_toiminud
        run_data["Tootamise_Protsent"] = round(pct, 1)

        self.history.append(run_data)
        self.unsaved_changes = True
        self.save_to_file()

        self.insert_history_row(run_data)
        self.update_stats()

        # Reset for next 2:30 run
        for key in self.mission_vars:
            self.mission_vars[key].set("ei toiminud")
            self.refresh_mission_buttons(key)
        self.precision_var.set("6")
        self.update_current_summary()
        self.reset_timer()

    def delete_selected_run(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a run from the history table to delete.")
            return

        item = selected[0]
        values = self.tree.item(item, "values")
        run_num = int(values[0])
        run_time = values[1]

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete Run #{run_num} ({run_time})?"
        )
        if not confirm:
            return

        # Remove matching run from history
        self.history = [r for r in self.history if r["Run"] != run_num]

        # Renumber remaining runs sequentially
        for idx, r in enumerate(self.history, start=1):
            r["Run"] = idx

        # Rebuild history table
        self.rebuild_history_table()
        self.update_stats()
        self.save_to_file()

    def delete_all_runs(self):
        if not self.history:
            messagebox.showinfo("No Runs", "There are no runs to delete.")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete All",
            f"Are you sure you want to delete ALL {len(self.history)} runs? This cannot be undone."
        )
        if not confirm:
            return

        self.history.clear()
        self.rebuild_history_table()
        self.update_stats()
        self.save_to_file()

    def rebuild_history_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for r in self.history:
            self.insert_history_row(r)

    def insert_history_row(self, r):
        self.tree.insert("", 0, values=(
            r["Run"],
            r["Timestamp"],
            r["Toimis_Count"],
            r["Pooleldi_Count"],
            r["Ei_Toiminud_Count"],
            f"{r['Tootamise_Protsent']:.1f}%",
            r["Precision"]
        ))

    def get_mission_stats(self):
        n = len(self.history)
        stats = []
        for i in range(1, 16):
            key = f"M{i:02d}"
            toimis = sum(1 for r in self.history if r[key] == "toimis")
            pooleldi = sum(1 for r in self.history if r[key] == "toimis pooleldi")
            ei_toiminud = sum(1 for r in self.history if r[key] == "ei toiminud")
            pct = self.calculate_percent(toimis, pooleldi, n)
            stats.append({
                "Mission": key,
                "Toimis": toimis,
                "Pooleldi": pooleldi,
                "Ei_Toiminud": ei_toiminud,
                "Tootamise_Protsent": round(pct, 1)
            })
        return stats

    def update_stats(self):
        for item in self.mission_tree.get_children():
            self.mission_tree.delete(item)

        for row in self.get_mission_stats():
            pct = row["Tootamise_Protsent"]
            tag = "high" if pct >= 80 else ("mid" if pct >= 50 else "low")
            if not self.history:
                tag = ""
            self.mission_tree.insert("", tk.END, values=(
                row["Mission"],
                row["Toimis"],
                row["Pooleldi"],
                row["Ei_Toiminud"],
                f"{pct:.1f}%"
            ), tags=(tag,))

        if not self.history:
            self.kpi_runs.config(text="0")
            self.kpi_avg_pct.config(text="0.0%")
            self.kpi_avg_toimis.config(text="0.0")
            self.kpi_avg_prec.config(text="0.0")
            return

        n = len(self.history)
        avg_pct = sum(r["Tootamise_Protsent"] for r in self.history) / n
        avg_toimis = sum(r["Toimis_Count"] for r in self.history) / n
        avg_prec = sum(r["Precision"] for r in self.history) / n

        self.kpi_runs.config(text=str(n))
        self.kpi_avg_pct.config(text=f"{avg_pct:.1f}%")
        self.kpi_avg_toimis.config(text=f"{avg_toimis:.1f}")
        self.kpi_avg_prec.config(text=f"{avg_prec:.1f}")

    # --- SAVE & LOAD (JSON) ---
    def save_to_file(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2, ensure_ascii=False)
            self.unsaved_changes = False
            now_str = datetime.now().strftime("%H:%M:%S")
            self.save_status_label.config(text=f"Saved at {now_str}", fg="#4ADE80")
            return True
        except Exception as e:
            messagebox.showerror("Save Error", f"Could not save data:\n{e}")
            return False

    def save_data_manual(self):
        if self.save_to_file():
            messagebox.showinfo("Saved", f"All {len(self.history)} runs saved to {DATA_FILE}.")

    def load_data(self):
        if not os.path.exists(DATA_FILE):
            return
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                self.history = json.load(f)
            self.rebuild_history_table()
            self.save_status_label.config(text=f"Loaded {len(self.history)} runs", fg="#94A3B8")
        except Exception as e:
            messagebox.showwarning("Load Error", f"Could not load previous data:\n{e}")

    def on_close(self):
        if self.unsaved_changes:
            if messagebox.askyesno("Unsaved Changes", "Save your run history before closing?"):
                self.save_to_file()
        self.root.destroy()

    # --- EXPORT TO CSV ---
    def export_csv(self):
        if not self.history:
            messagebox.showwarning("No Data", "There is no run history to download yet.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile=f"fll_stats_{datetime.now().strftime('%Y%m%d')}.csv"
        )
        if not file_path:
            return

        fieldnames = (
            [
                "Run", "Timestamp", "Toimis_Count", "Pooleldi_Count",
                "Ei_Toiminud_Count", "Tootamise_Protsent", "Precision"
            ]
            + [f"M{i:02d}" for i in range(1, 16)]
        )

        try:
            with open(file_path, mode="w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.history)
            messagebox.showinfo("Success", f"History saved to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file:\n{e}")

    def export_mission_stats_csv(self):
        if not self.history:
            messagebox.showwarning("No Data", "There is no run history to calculate mission stats yet.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile=f"fll_mission_stats_{datetime.now().strftime('%Y%m%d')}.csv"
        )
        if not file_path:
            return

        fieldnames = ["Mission", "Toimis", "Pooleldi", "Ei_Toiminud", "Tootamise_Protsent"]

        try:
            with open(file_path, mode="w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.get_mission_stats())
            messagebox.showinfo("Success", f"Mission stats saved to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file:\n{e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = FLLTrackerApp(root)
    root.mainloop()