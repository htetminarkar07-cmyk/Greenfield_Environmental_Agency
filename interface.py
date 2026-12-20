import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

class GEAInterface:

    # ==================================================
    # WINDOW CONFIGURATION
    # ==================================================

    def setup_window(self):

        self.root.configure(
            bg=self.colors["background"]
        )

        self.root.grid_rowconfigure(3, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

    def setup_styles(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=self.colors["white"],
            foreground=self.colors["text"],
            fieldbackground=self.colors["white"],
            rowheight=35,
            font=("Segoe UI", 10),
            borderwidth=0
        )

        style.configure(
            "Treeview.Heading",
            background="#EAF0F6",
            foreground=self.colors["text"],
            font=("Segoe UI", 9, "bold"),
            padding=10,
            relief="flat"
        )

        style.map(
            "Treeview",
            background=[("selected", "#DCEBFA")],
            foreground=[("selected", self.colors["text"])]
        )

        style.configure(
            "TNotebook",
            background=self.colors["white"],
            borderwidth=0
        )

        style.configure(
            "TNotebook.Tab",
            background="#EAF0F6",
            foreground=self.colors["text"],
            padding=(15, 9),
            font=("Segoe UI", 9, "bold")
        )

        style.map(
            "TNotebook.Tab",
            background=[("selected", self.colors["white"])],
            foreground=[("selected", self.colors["blue"])]
        )

    # ==================================================
    # MAIN INTERFACE
    # ==================================================

    def create_interface(self):

        self.create_header()
        self.create_connection_panel()
        self.create_directory_panel()
        self.create_workspace()
        self.create_footer()

    # ==================================================
    # HEADER
    # ==================================================

    def create_header(self):

        header = tk.Frame(
            self.root,
            bg=self.colors["navy"],
            height=70
        )

        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)

        title_frame = tk.Frame(
            header,
            bg=self.colors["navy"]
        )

        title_frame.pack(
            side="left",
            padx=22,
            pady=12
        )

        tk.Label(
            title_frame,
            text="▣",
            font=("Segoe UI", 23),
            fg="#8CC5F4",
            bg=self.colors["navy"]
        ).pack(side="left", padx=(0, 12))

        tk.Label(
            title_frame,
            text="Automated Air Quality Data Ingestion and Validation System",
            font=("Segoe UI", 18, "bold"),
            fg=self.colors["white"],
            bg=self.colors["navy"]
        ).pack(side="left")

        status_frame = tk.Frame(
            header,
            bg=self.colors["navy"]
        )

        status_frame.pack(side="right", padx=25)

        self.header_indicator = tk.Label(
            status_frame,
            text="●",
            fg=self.colors["red"],
            bg=self.colors["navy"],
            font=("Segoe UI", 12)
        )

        self.header_indicator.pack(side="left", padx=5)

        tk.Label(
            status_frame,
            textvariable=self.connection_status,
            font=("Segoe UI", 10, "bold"),
            fg=self.colors["white"],
            bg=self.colors["navy"]
        ).pack(side="left")

    # ==================================================
    # SERVER CONNECTION
    # ==================================================

    def create_connection_panel(self):

        panel = self.create_section(
            self.root,
            "SERVER CONNECTION"
        )

        panel.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=16,
            pady=(12, 8)
        )

        content = tk.Frame(
            panel,
            bg=self.colors["white"]
        )

        content.pack(
            fill="x",
            padx=14,
            pady=12
        )

        self.connection_entries = {}

        fields = [
            ("FTP Host", 25),
            ("Username", 20),
            ("Password", 20)
        ]

        for index, (name, width) in enumerate(fields):

            field = tk.Frame(
                content,
                bg=self.colors["white"]
            )

            field.grid(
                row=0,
                column=index,
                padx=(0, 20),
                sticky="w"
            )

            tk.Label(
                field,
                text=name,
                font=("Segoe UI", 9, "bold"),
                fg=self.colors["muted"],
                bg=self.colors["white"]
            ).pack(anchor="w", pady=(0, 5))

            entry = ttk.Entry(
                field,
                width=width,
                font=("Segoe UI", 10)
            )

            entry.pack(ipady=5)

            self.connection_entries[name] = entry

        self.connection_entries["FTP Host"].insert(
            0,
            "127.0.0.1"
        )

        self.connection_entries["Password"].configure(
            show="*"
        )

        button_frame = tk.Frame(
            content,
            bg=self.colors["white"]
        )

        button_frame.grid(
            row=0,
            column=3,
            padx=5,
            sticky="s"
        )

        self.create_button(
            button_frame,
            "Connect",
            self.on_connect,
            "primary"
        ).pack(side="left", padx=4)

        self.create_button(
            button_frame,
            "Disconnect",
            self.on_disconnect,
            "secondary"
        ).pack(side="left", padx=4)

        tk.Label(
            content,
            textvariable=self.file_count,
            font=("Segoe UI", 10, "bold"),
            fg=self.colors["muted"],
            bg=self.colors["white"]
        ).grid(
            row=0,
            column=4,
            padx=15,
            sticky="e"
        )

        content.columnconfigure(4, weight=1)

    # ==================================================
    # WORKSPACE DIRECTORIES
    # ==================================================

    def create_directory_panel(self):

        panel = self.create_section(
            self.root,
            "WORKSPACE DIRECTORIES"
        )

        panel.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=16,
            pady=(0, 10)
        )

        content = tk.Frame(
            panel,
            bg=self.colors["white"]
        )

        content.pack(
            fill="x",
            padx=12,
            pady=10
        )

        self.directory_entries = {}

        directories = [
            "Download Directory",
            "Archive Directory",
            "Error Directory"
        ]

        for index, name in enumerate(directories):

            field = tk.Frame(
                content,
                bg=self.colors["white"]
            )

            field.grid(
                row=0,
                column=index,
                padx=7,
                sticky="ew"
            )

            tk.Label(
                field,
                text=name,
                font=("Segoe UI", 9),
                fg=self.colors["muted"],
                bg=self.colors["white"]
            ).pack(anchor="w", pady=(0, 5))

            row = tk.Frame(
                field,
                bg=self.colors["white"]
            )

            row.pack(fill="x")

            entry = ttk.Entry(
                row,
                font=("Segoe UI", 9)
            )

            entry.pack(
                side="left",
                fill="x",
                expand=True,
                ipady=4
            )

            self.directory_entries[name] = entry

            default_folders = {
                "Download Directory": "Downloads",
                "Archive Directory": "Archive",
                "Error Directory": "Error",
            }

            if name in default_folders:
                default_directory = os.path.join(
                    os.path.dirname(os.path.abspath(__file__)),
                    default_folders[name]
                )
                entry.insert(0, default_directory)

            self.create_button(
                row,
                "Browse",
                lambda key=name: self.browse_directory(key),
                "secondary"
            ).pack(side="left", padx=(5, 0))

            content.columnconfigure(index, weight=1)

    def browse_directory(self, name):

        directory = filedialog.askdirectory(
            title=f"Select {name}"
        )

        if directory:

            entry = self.directory_entries[name]

            entry.delete(0, tk.END)
            entry.insert(0, directory)

            if name == "Error Directory":
                self.tested_file_status.clear()
                self.load_tested_file_status()
                self.display_files(self.all_files)

            self.log_activity(
                f"{name} updated.",
                "Activity",
                "normal"
            )

    # ==================================================
    # MAIN WORKSPACE
    # ==================================================

    def create_workspace(self):

        workspace = tk.Frame(
            self.root,
            bg=self.colors["background"]
        )

        workspace.grid(
            row=3,
            column=0,
            sticky="nsew",
            padx=16,
            pady=(0, 12)
        )

        workspace.grid_rowconfigure(0, weight=1)
        workspace.grid_columnconfigure(0, weight=6)
        workspace.grid_columnconfigure(1, weight=4)

        self.create_file_browser(workspace)
        self.create_activity_monitor(workspace)

    # ==================================================
    # FILE BROWSER
    # ==================================================

    def create_file_browser(self, parent):

        panel = self.create_section(
            parent,
            "SERVER FILE BROWSER"
        )

        panel.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 8)
        )

        panel.grid_rowconfigure(2, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        # File browser heading

        heading = tk.Frame(
            panel,
            bg=self.colors["white"]
        )

        heading.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=14,
            pady=(12, 5)
        )

        tk.Label(
            heading,
            text="Available Server Files",
            font=("Segoe UI", 12, "bold"),
            fg=self.colors["text"],
            bg=self.colors["white"]
        ).pack(side="left")

        self.file_status = tk.Label(
            heading,
            text="Live server listing",
            font=("Segoe UI", 9),
            fg=self.colors["muted"],
            bg=self.colors["white"]
        )

        self.file_status.pack(side="right")

        # Search section

        search_frame = tk.Frame(
            panel,
            bg=self.colors["white"]
        )

        search_frame.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=14,
            pady=10
        )

        tk.Label(
            search_frame,
            text="⌕  Search File",
            font=("Segoe UI", 9, "bold"),
            fg=self.colors["text"],
            bg=self.colors["white"]
        ).pack(side="left", padx=(0, 10))

        self.search_entry = ttk.Entry(
            search_frame,
            font=("Segoe UI", 10)
        )

        self.search_entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=5
        )

        # Search by clicking the button or pressing Enter.

        self.search_button = self.create_button(
            search_frame,
            "Search",
            self.on_search,
            "primary"
        )

        self.search_button.pack(side="left", padx=(7, 0))

        self.search_entry.bind(
            "<Return>",
            lambda event: self.search_button.invoke()
        )

        # Clear button
        self.create_button(
            search_frame,
            "Clear",
            self.clear_search,
            "secondary"
        ).pack(side="left", padx=(7, 0))

        # File table

        table_frame = tk.Frame(
            panel,
            bg=self.colors["white"]
        )

        table_frame.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=14,
            pady=(0, 10)
        )

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        columns = (
            "filename",
            "type",
            "size",
            "modified",
            "status"
        )

        self.file_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        column_settings = {
            "filename": ("FILE NAME", 230),
            "type": ("TYPE", 70),
            "size": ("SIZE", 75),
            "modified": ("LAST MODIFIED", 120),
            "status": ("STATUS", 90)
        }

        for column, (heading, width) in column_settings.items():

            self.file_tree.heading(
                column,
                text=heading
            )

            self.file_tree.column(
                column,
                width=width,
                minwidth=60,
                anchor="w"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.file_tree.yview
        )

        self.file_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.file_tree.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        scrollbar.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        self.file_tree.bind(
            "<<TreeviewSelect>>",
            self.on_file_select
        )

        # Selected file information

        selected_frame = tk.Frame(
            panel,
            bg="#F0F5FA"
        )

        selected_frame.grid(
            row=3,
            column=0,
            sticky="ew",
            padx=14,
            pady=(0, 10)
        )

        tk.Label(
            selected_frame,
            text="SELECTED FILE",
            font=("Segoe UI", 8, "bold"),
            fg=self.colors["muted"],
            bg="#F0F5FA"
        ).pack(
            anchor="w",
            padx=10,
            pady=(7, 2)
        )

        tk.Label(
            selected_frame,
            textvariable=self.selected_file,
            font=("Segoe UI", 9),
            fg=self.colors["text"],
            bg="#F0F5FA"
        ).pack(
            anchor="w",
            padx=10,
            pady=(0, 7)
        )

        # Main action buttons

        action_frame = tk.Frame(
            panel,
            bg=self.colors["white"]
        )

        action_frame.grid(
            row=4,
            column=0,
            sticky="ew",
            padx=11,
            pady=(0, 12)
        )

        actions = [
            ("Validate", self.on_validate, "primary"),
            ("Process", self.on_process, "primary"),
            ("Download", self.on_download, "secondary"),
            ("Refresh", self.on_refresh, "secondary"),
            ("Statistics", self.on_statistics, "secondary")
        ]

        for text, command, style in actions:

            self.create_button(
                action_frame,
                text,
                command,
                style
            ).pack(
                side="left",
                fill="x",
                expand=True,
                padx=3
            )

    # ==================================================
    # ACTIVITY MONITOR
    # ==================================================

    def create_activity_monitor(self, parent):

        panel = self.create_section(
            parent,
            "ACTIVITY MONITOR"
        )

        panel.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(8, 0)
        )

        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        heading = tk.Frame(
            panel,
            bg=self.colors["white"]
        )

        heading.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=13,
            pady=(12, 8)
        )

        tk.Label(
            heading,
            text="Processing Logs",
            font=("Segoe UI", 12, "bold"),
            fg=self.colors["text"],
            bg=self.colors["white"]
        ).pack(side="left")

        tk.Label(
            heading,
            text="● LIVE MONITOR",
            font=("Segoe UI", 8, "bold"),
            fg=self.colors["green"],
            bg=self.colors["green_light"],
            padx=7,
            pady=4
        ).pack(side="right")

        self.notebook = ttk.Notebook(panel)

        self.notebook.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=12,
            pady=(0, 10)
        )

        for category in self.log_categories:
            self.create_log_tab(category)

        # Activity log controls

        control_frame = tk.Frame(
            panel,
            bg=self.colors["white"]
        )

        control_frame.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=12,
            pady=(0, 12)
        )

        self.create_button(
            control_frame,
            "Open Error Logs",
            self.open_error_log,
            "primary"
        ).pack(side="left", padx=3)

        self.create_button(
            control_frame,
            "Clear Activity Logs",
            self.clear_logs,
            "secondary"
        ).pack(side="right", padx=3)

        self.create_button(
            control_frame,
            "Help",
            self.show_help,
            "secondary"
        ).pack(side="right", padx=3)

    def create_log_tab(self, category):

        tab = tk.Frame(
            self.notebook,
            bg=self.colors["white"]
        )

        self.notebook.add(
            tab,
            text=category
        )

        tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=1)

        text_area = tk.Text(
            tab,
            wrap="word",
            font=("Consolas", 9),
            bg="#FFFFFF",
            fg=self.colors["text"],
            padx=12,
            pady=12,
            relief="flat",
            state="disabled"
        )

        scrollbar = ttk.Scrollbar(
            tab,
            orient="vertical",
            command=text_area.yview
        )

        text_area.configure(
            yscrollcommand=scrollbar.set
        )

        text_area.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        scrollbar.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        text_area.tag_configure(
            "success",
            foreground=self.colors["green"]
        )

        text_area.tag_configure(
            "error",
            foreground=self.colors["red"]
        )

        text_area.tag_configure(
            "warning",
            foreground=self.colors["orange"]
        )

        text_area.tag_configure(
            "normal",
            foreground=self.colors["text"]
        )

        self.log_widgets[category] = text_area

    # ==================================================
    # FOOTER
    # ==================================================

    def create_footer(self):

        footer = tk.Frame(
            self.root,
            bg="#E6EBF1",
            height=40
        )

        footer.grid(
            row=4,
            column=0,
            sticky="ew"
        )

        footer.grid_propagate(False)

        tk.Label(
            footer,
            textvariable=self.footer_message,
            font=("Segoe UI", 9),
            fg=self.colors["text"],
            bg="#E6EBF1"
        ).pack(
            side="left",
            padx=18,
            pady=10
        )

    # ==================================================
    # REUSABLE UI COMPONENTS
    # ==================================================

    def create_section(self, parent, title):

        return tk.LabelFrame(
            parent,
            text=f"  {title}  ",
            font=("Segoe UI", 9, "bold"),
            fg=self.colors["text"],
            bg=self.colors["white"],
            bd=1,
            relief="solid",
            highlightbackground=self.colors["border"]
        )

    def create_button(
        self,
        parent,
        text,
        command,
        style="secondary"
    ):

        if style == "primary":
            background = self.colors["blue"]
            foreground = self.colors["white"]

        else:
            background = "#EAF0F6"
            foreground = self.colors["text"]

        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=background,
            fg=foreground,
            activebackground=self.colors["navy_light"],
            activeforeground=self.colors["white"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            padx=11,
            pady=8,
            cursor="hand2"
        )

    def display_files(self, files):

        for item in self.file_tree.get_children():
            self.file_tree.delete(item)

        for file_data in files:

            display_data = list(file_data)
            filename = display_data[0]

            if len(display_data) > 4:
                display_data[4] = self.tested_file_status.get(
                    filename,
                    display_data[4]
                )

            self.file_tree.insert(
                "",
                tk.END,
                values=display_data
            )

        self.file_count.set(
            f"{len(files)} files"
        )

        self.file_status.configure(
            text=f"{len(files)} files displayed"
        )
