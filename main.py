import ftplib
import json
import os
import re
import subprocess
import sys
import tkinter as tk
import requests
import uuid as uuid_module

from tkinter import messagebox
from datetime import datetime

from ftp_connection import FTPConnection
from interface import GEAInterface
from validation import DataValidation

# ======================================================
# MAIN APPLICATION
# ======================================================

class GEADataProcessor(GEAInterface):

    def __init__(self, root, ftp_connection=None):

        self.root = root

        self.ftp_connection = ftp_connection or FTPConnection()
        self.validator = DataValidation()


        self.root.title(
            "GEA Data Processor - Secure File Management"
        )

        self.root.geometry("1400x850")
        self.root.minsize(1100, 700)

        self.colors = {
            "navy": "#24364B",
            "navy_light": "#344B63",
            "blue": "#3984C6",
            "blue_light": "#E8F2FC",
            "background": "#F2F5F9",
            "white": "#FFFFFF",
            "border": "#DCE3EB",
            "text": "#26374A",
            "muted": "#8491A0",
            "green": "#25845B",
            "green_light": "#E7F5ED",
            "red": "#D34F50",
            "red_light": "#FCEBEC",
            "orange": "#C58A32",
            "orange_light": "#FFF5E5",
        }

        self.connected = False
        self.all_files = []
        self.tested_file_status = {}

        self.log_categories = [
            "Activity",
            "Valid",
            "Invalid"
        ]

        self.log_widgets = {}

        # Error logs are created only when an actual error is recorded.
        # Errors from one validation run are grouped into the same text file.
        self.current_validation_log_file = None
        self.validation_log_active = False
        self.processing_active = False
        self.validation_results = {}

        self.connection_status = tk.StringVar(
            value="Disconnected"
        )

        self.file_count = tk.StringVar(
            value="0 files"
        )

        self.selected_file = tk.StringVar(
            value="No file selected"
        )

        self.footer_message = tk.StringVar(
            value="Ready | Waiting for connection"
        )

        self.setup_window()
        self.setup_styles()
        self.create_interface()
        self.load_tested_file_status()
        self.clean_error_log_directory()

    # ==================================================
    # SEARCH AND FILE SELECTION
    # ==================================================

    def on_search(self):
        """Search server files when the Search button is clicked."""

        keyword = self.search_entry.get().strip().lower()

        # Check whether the search field is empty.

        if not keyword:

            messagebox.showwarning(
                "Search Required",
                "Please enter a filename or keyword to search."
            )

            self.log_activity(
                "Search cancelled: no search keyword entered.",
                "Activity",
                "warning"
            )

            return

        # Check FTP connection.

        if not self.ftp_connection.is_connected():

            self.connected = False
            self.connection_status.set("Disconnected")

            self.header_indicator.configure(
                fg=self.colors["red"]
            )

            messagebox.showwarning(
                "Not Connected",
                "Please connect to the FTP server before searching."
            )

            self.log_activity(
                "Search failed: no active FTP connection.",
                "Activity",
                "warning"
            )

            return

        # Check whether any files are available.

        if not self.all_files:

            messagebox.showinfo(
                "No Files Available",
                "There are currently no files available on the server."
            )

            self.log_activity(
                "Search completed: no server files available.",
                "Activity",
                "warning"
            )

            return

        # Find matching filenames.

        matching_files = [
            file_data
            for file_data in self.all_files
            if keyword in file_data[0].lower()
        ]

        self.display_files(matching_files)

        self.selected_file.set("No file selected")

        # Show search result.

        if not matching_files:

            messagebox.showwarning(
                "File Not Found",
                f"No files matching '{keyword}' were found."
            )

            self.log_activity(
                f"Search failed: no files found matching '{keyword}'.",
                "Activity",
                "warning"
            )

        else:

            messagebox.showinfo(
                "Search Successful",
                f"Found {len(matching_files)} matching file(s)."
            )

            self.log_activity(
                f"Search successful: found {len(matching_files)} "
                f"file(s) matching '{keyword}'.",
                "Activity",
                "success"
            )

    def clear_search(self):

        self.search_entry.delete(0, tk.END)

        self.display_files(self.all_files)

        self.selected_file.set("No file selected")

        self.log_activity(
            "File search cleared.",
            "Activity",
            "normal"
        )

    def on_file_select(self, event=None):

        selected = self.file_tree.selection()

        if not selected:
            return

        values = self.file_tree.item(
            selected[0],
            "values"
        )

        self.selected_file.set(values[0])

        self.footer_message.set(
            f"Selected file: {values[0]}"
        )

    def get_selected_filename(self):

        selected = self.file_tree.selection()

        if not selected:

            messagebox.showwarning(
                "No File Selected",
                "Please select a file first."
            )

            return None

        values = self.file_tree.item(
            selected[0],
            "values"
        )

        return values[0]

    # ==================================================
    # ACTIVITY LOGGING
    # ==================================================

    def get_directory_path(self, directory_name, default_folder):
        """Return a configured directory, creating its default when needed."""

        directory = self.directory_entries[directory_name].get().strip()

        if not directory:
            directory = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                default_folder
            )
            entry = self.directory_entries[directory_name]
            entry.delete(0, tk.END)
            entry.insert(0, directory)

        os.makedirs(directory, exist_ok=True)
        return directory

    def get_error_log_directory(self):
        """Return the separate folder used for UUID v1 text audit logs."""

        log_directory = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "Error Logs"
        )
        os.makedirs(log_directory, exist_ok=True)
        return log_directory

    def clean_error_log_directory(self):
        """Remove non-error entries from older logs and delete empty log files."""

        log_directory = self.get_error_log_directory()

        try:
            log_filenames = os.listdir(log_directory)
        except OSError as error:
            print(f"Could not inspect Error Logs folder: {error}")
            return

        for log_filename in log_filenames:
            if not (
                log_filename.startswith("error_log_")
                and log_filename.endswith(".txt")
            ):
                continue

            log_path = os.path.join(log_directory, log_filename)

            try:
                with open(log_path, "r", encoding="utf-8") as log_file:
                    original_lines = log_file.readlines()

                error_lines = []
                for line in original_lines:
                    category_match = re.search(r"\]\s*\[([^]]+)\]", line)
                    if not category_match:
                        continue

                    category = category_match.group(1).strip().upper()
                    if (
                        "ERROR" in category
                        or category in {"INVALID", "EXCEPTION", "CRITICAL"}
                    ):
                        error_lines.append(line)

                if error_lines:
                    if error_lines != original_lines:
                        with open(log_path, "w", encoding="utf-8") as log_file:
                            log_file.writelines(error_lines)
                else:
                    os.remove(log_path)

            except (OSError, UnicodeDecodeError) as error:
                print(f"Could not clean old error log {log_filename}: {error}")

    def get_tested_status_file(self):
        """Return the JSON file used to persist tested-file statuses."""

        return os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "tested_file_status.json"
        )

    def generate_uuid(self):
        """Request a UUID v1 from the external API, with a local v1 fallback."""

        api_url = "https://www.uuidtools.com/api/generate/v1"

        try:
            response = requests.get(api_url, timeout=5)

            response.raise_for_status()
            payload = response.json()

            if isinstance(payload, list) and payload:
                candidate = str(payload[0])
            elif isinstance(payload, str):
                candidate = payload
            else:
                raise ValueError("UUID API returned an unexpected response")

            generated_uuid = uuid_module.UUID(candidate)

            if generated_uuid.version != 1:
                raise ValueError("UUID API did not return a version 1 UUID")

            return str(generated_uuid)

        except (requests.RequestException, ValueError, TypeError) as error:
            print(
                f"UUID v1 API unavailable ({error}); "
                "using Python's local UUID v1 generator instead."
            )
            return str(uuid_module.uuid1())
        
    def create_error_log_file(self):
        """Create one uniquely named UUID v1 text log for a validation run."""

        error_directory = self.get_error_log_directory()

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = self.generate_uuid()
        filename = f"error_log_{timestamp}_{unique_id}.txt"

        return os.path.join(error_directory, filename)

    def append_to_current_log(self, message, category="ERROR"):
        """Write one actual error message to the current error log."""

        if not self.current_validation_log_file:
            self.current_validation_log_file = self.create_error_log_file()

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with open(
            self.current_validation_log_file,
            "a",
            encoding="utf-8"
        ) as log_file:
            log_file.write(
                f"[{timestamp}] [{category.upper()}] {message}\n"
            )

    def save_validation_result(self, filename, status):
        """Persist tested-file status separately from error text logs."""

        status_path = self.get_tested_status_file()
        temporary_path = status_path + ".tmp"

        try:
            with open(temporary_path, "w", encoding="utf-8") as status_file:
                json.dump(
                    self.tested_file_status,
                    status_file,
                    indent=4,
                    sort_keys=True
                )

            os.replace(temporary_path, status_path)

        except (OSError, TypeError, ValueError) as error:
            message = (
                f"Could not save tested-file status for '{filename}': {error}"
            )
            self.log_activity(message, "Activity", "error")

        finally:
            self.current_validation_log_file = None

    def load_tested_file_status(self):
        """Load tested statuses from JSON, migrating older log records once."""

        status_path = self.get_tested_status_file()

        if os.path.isfile(status_path):
            try:
                with open(status_path, "r", encoding="utf-8") as status_file:
                    saved_statuses = json.load(status_file)

                if isinstance(saved_statuses, dict):
                    self.tested_file_status = {
                        str(filename): status
                        for filename, status in saved_statuses.items()
                        if status in ("Valid", "Invalid")
                    }
                return

            except (OSError, json.JSONDecodeError) as error:
                print(f"Could not load tested-file statuses: {error}")

        # One-time compatibility migration for logs created by older versions.
        # New error logs never store validation-start or validation-result entries.
        legacy_directories = [self.get_error_log_directory()]

        try:
            legacy_directory = self.get_directory_path(
                "Error Directory",
                "Error"
            )
            if os.path.abspath(legacy_directory) not in {
                os.path.abspath(path) for path in legacy_directories
            }:
                legacy_directories.append(legacy_directory)
        except OSError as error:
            print(f"Could not access the previous log directory: {error}")

        for log_directory in legacy_directories:
            try:
                filenames = os.listdir(log_directory)
            except OSError as error:
                print(f"Could not list {log_directory}: {error}")
                continue

            for log_filename in filenames:
                if not (
                    log_filename.startswith("error_log_")
                    and log_filename.endswith(".txt")
                ):
                    continue

                log_path = os.path.join(log_directory, log_filename)

                try:
                    with open(log_path, "r", encoding="utf-8") as log_file:
                        for line in log_file:
                            marker = "[VALIDATION RESULT] "
                            if marker not in line:
                                continue

                            record = line.split(marker, 1)[1].strip()
                            try:
                                filename, status = record.rsplit(": ", 1)
                            except ValueError:
                                continue

                            if status in ("Valid", "Invalid"):
                                self.tested_file_status[filename] = status

                except (OSError, UnicodeDecodeError) as error:
                    print(f"Could not read {log_filename}: {error}")

        if self.tested_file_status:
            self.save_validation_result("legacy migration", "")

    def save_error_log(self, message, category="ERROR"):
        """Write an actual error, grouping messages only during validation."""

        validation_is_active = self.validation_log_active

        try:
            self.append_to_current_log(message, category)
        except OSError as error:
            print(f"Could not write to error log: {error}")
        finally:
            # Outside validation, each independent error gets its own file.
            if not validation_is_active:
               self.current_validation_log_file = None
 
    def log_activity(
        self,
        message,
        category="Activity",
        level="normal"
    ):
        """Display application activity in the GUI only."""

        timestamp = datetime.now().strftime("%H:%M:%S")

        if category not in self.log_widgets:
            category = "Activity"

        text_area = self.log_widgets[category]
        text_area.configure(state="normal")
        text_area.insert(
            tk.END,
            f"[{timestamp}] {message}\n",
            level
        )
        text_area.see(tk.END)
        text_area.configure(state="disabled")

        # File output is deferred until the user clicks Process.
        # Validate displays errors in the GUI but does not create text logs.
        # Process writes genuine errors to the Error Logs folder.
        if level == "error" and self.processing_active:
            self.save_error_log(message, f"{category.upper()} ERROR")

        self.footer_message.set(message)

    def update_file_status(self, filename, status):
        """Record a file's validation status in the list and file table."""

        self.tested_file_status[filename] = status

        updated_files = []

        for file_data in self.all_files:
            values = list(file_data)

            if values[0] == filename and len(values) > 4:
                values[4] = status

            updated_files.append(tuple(values))

        self.all_files = updated_files

        for item in self.file_tree.get_children():
            values = list(self.file_tree.item(item, "values"))

            if values and values[0] == filename and len(values) > 4:
                values[4] = status
                self.file_tree.item(item, values=values)

    def save_valid_file(self, filename, file_data):
        """Save a successfully validated remote file in Archive Directory."""

        try:
            archive_directory = self.get_directory_path(
                "Archive Directory",
                "Archive"
            )

            destination_path = os.path.join(archive_directory, filename)

            # Avoid overwriting an existing archived file.
            if os.path.exists(destination_path):
                name, extension = os.path.splitext(filename)
                copy_number = 1

                while os.path.exists(destination_path):
                    destination_path = os.path.join(
                        archive_directory,
                        f"{name}_{copy_number}{extension}"
                    )
                    copy_number += 1

            with open(destination_path, "wb") as output_file:
                output_file.write(file_data)

            return destination_path

        except OSError as error:
            message = f"Could not archive valid file '{filename}': {error}"
            self.log_activity(message, "Activity", "error")
            return None

    def open_error_log(self):
        """Open the Error Logs folder in the operating system's file manager."""

        self.clean_error_log_directory()
        log_directory = self.get_error_log_directory()

        try:
            log_directory = os.path.normpath(os.path.abspath(log_directory))

            if sys.platform.startswith("win"):
                os.startfile(log_directory)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", log_directory])
            else:
                subprocess.Popen(["xdg-open", log_directory])

            # This confirmation appears in the GUI only, not in an error file.
            self.log_activity(
                f"Opened Error Logs folder: {log_directory}",
                "Activity",
                "normal"
            )

        except (OSError, subprocess.SubprocessError, AttributeError) as error:
            messagebox.showerror(
                "Unable to Open Error Logs Folder",
                f"Could not open the folder.\n\n{error}\n\n"
                f"Saved location: {log_directory}"
            )

    def save_invalid_file(self, filename, file_data):
        """Save the original rejected file in Error Directory."""

        try:
            error_directory = self.get_directory_path(
                "Error Directory",
                "Error"
            )

            destination_path = os.path.join(error_directory, filename)

            # Preserve any existing file instead of overwriting it.
            if os.path.exists(destination_path):
                name, extension = os.path.splitext(filename)
                copy_number = 1

                while os.path.exists(destination_path):
                    destination_path = os.path.join(
                        error_directory,
                        f"{name}_{copy_number}{extension}"
                    )
                    copy_number += 1

            with open(destination_path, "wb") as output_file:
                output_file.write(file_data)

            return destination_path

        except OSError as error:
            message = f"Could not save invalid file '{filename}': {error}"
            self.log_activity(message, "Activity", "error")
            return None


    def save_downloaded_file(self, filename, file_data):
        """Save a downloaded server file in the configured Download Directory."""

        download_directory = self.get_directory_path(
            "Download Directory",
            "Downloads"
        )

        # Use only the filename so a remote path cannot create local folders.
        local_filename = os.path.basename(filename.replace("\\", "/"))
        if not local_filename or local_filename in (".", ".."):
            raise ValueError("The selected server filename is not valid.")

        destination_path = os.path.join(download_directory, local_filename)

        # Keep existing downloads and add a number to the new copy.
        if os.path.exists(destination_path):
            name, extension = os.path.splitext(local_filename)
            copy_number = 1

            while os.path.exists(destination_path):
                destination_path = os.path.join(
                    download_directory,
                    f"{name}_{copy_number}{extension}"
                )
                copy_number += 1

        with open(destination_path, "wb") as output_file:
            output_file.write(file_data)

        return destination_path

    def clear_logs(self):

        confirm = messagebox.askyesno(
            "Clear Activity Logs",
            "Are you sure you want to clear all activity logs?"
        )

        if not confirm:
            return

        for text_area in self.log_widgets.values():

            text_area.configure(state="normal")
            text_area.delete("1.0", tk.END)
            text_area.configure(state="disabled")

        self.footer_message.set(
            "All activity logs cleared."
        )

        messagebox.showinfo(
            "Logs Cleared",
            "All activity logs have been cleared successfully."
        )

    # ==================================================
    # CONNECTION BUTTONS
    # ==================================================

    def on_connect(self):

        host = self.connection_entries["FTP Host"].get().strip()
        username = self.connection_entries["Username"].get().strip()
        password = self.connection_entries["Password"].get()

        if not host or not username or not password:

            messagebox.showwarning(
                "Missing Information",
                "Please enter the host, username and password."
            )

            self.log_activity(
                "Connection request rejected: missing information.",
                "Activity",
                "warning"
            )

            return

        try:

            self.ftp_connection.connect(
                host,
                username,
                password
            )

            self.connected = True
            self.connection_status.set("Connected")

            self.header_indicator.configure(
                fg=self.colors["green"]
            )

            self.log_activity(
                f"Successfully connected to {host}.",
                "Valid",
                "success"
            )

            self.on_refresh()

            messagebox.showinfo(
                "Connection Successful",
                f"Connected to FTP server: {host}"
            )

        except ftplib.all_errors as error:

            self.connected = False
            self.connection_status.set("Connection Failed")

            self.header_indicator.configure(
                fg=self.colors["red"]
            )

            self.log_activity(
                f"FTP connection failed: {error}",
                "Activity",
                "error"
            )

            messagebox.showerror(
                "FTP Connection Error",
                str(error)
            )

    def on_disconnect(self):

        was_connected = self.ftp_connection.is_connected()

        self.ftp_connection.disconnect()

        self.connected = False
        self.connection_status.set("Disconnected")

        self.header_indicator.configure(
            fg=self.colors["red"]
        )

        self.all_files.clear()

        self.display_files([])

        self.selected_file.set("No file selected")

        if was_connected:

            messagebox.showinfo(
                "Disconnected",
                "Successfully disconnected from the FTP server."
            )

            self.log_activity(
                "Disconnected from FTP server.",
                "Activity",
                "success"
            )

        else:

            messagebox.showwarning(
                "Already Disconnected",
                "There is no active FTP connection."
            )

            self.log_activity(
                "Disconnect requested while already disconnected.",
                "Activity",
                "warning"
            )

    # ==================================================
    # FILE ACTION BUTTONS
    # ==================================================

    def on_validate(self):
        """Validate the selected file without saving it to any folder."""

        filename = self.get_selected_filename()

        if not filename:
            self.log_activity(
                "Validation cancelled: no file selected.",
                "Activity",
                "warning"
            )
            return

        # Prevent repeated validation during the same tested-file lifecycle.
        if filename in self.tested_file_status:
            status = self.tested_file_status[filename]

            messagebox.showwarning(
                "File Already Tested",
                f"'{filename}' has already been tested.\n"
                f"Its validation status is: {status}."
            )

            self.log_activity(
                f"Validation blocked: {filename} has already been tested.",
                "Activity",
                "warning"
            )
            return

        try:
            file_data = self.ftp_connection.read_file(filename)
        except Exception as error:
            self.log_activity(
                f"{filename}: Unable to read file: {error}",
                "Invalid",
                "error"
            )
            return

        try:
            errors = self.validator.validate(filename, file_data)
        except Exception as error:
            self.log_activity(
                f"{filename}: Unexpected validation error: {error}",
                "Invalid",
                "error"
            )
            return

        status = "Invalid" if errors else "Valid"

        # Keep the exact validated bytes and results for the Process button.
        # Nothing is written to Archive, Error, or Error Logs at this stage.
        self.validation_results[filename] = {
            "file_data": file_data,
            "errors": list(errors),
            "status": status,
        }

        if errors:
            for validation_error in errors:
                self.log_activity(
                    f"{filename}: {validation_error}",
                    "Invalid",
                    "error"
                )

            self.log_activity(
                f"{filename}: Validation failed. Click Process to save the "
                "rejected file and its error log.",
                "Invalid",
                "warning"
            )
        else:
            self.log_activity(
                f"{filename}: Validation passed. Click Process to archive "
                "the file.",
                "Valid",
                "success"
            )

        # Persist the tested status separately from all output files.
        self.update_file_status(filename, status)
        self.save_validation_result(filename, status)

    def on_process(self):
        """Save a previously validated file after the user clicks Process."""

        filename = self.get_selected_filename()

        if not filename:
            self.log_activity(
                "Processing cancelled: no file selected.",
                "Activity",
                "warning"
            )
            return

        if filename not in self.tested_file_status:
            messagebox.showwarning(
                "Validation Required",
                "Please validate this file before clicking Process."
            )
            self.log_activity(
                f"Processing blocked: {filename} has not been validated.",
                "Activity",
                "warning"
            )
            return

        # Begin one processing log. It is created lazily only if an actual
        # error is written, and all errors from this Process action share it.
        self.processing_active = True
        self.validation_log_active = True
        self.current_validation_log_file = None

        try:
            result = self.validation_results.get(filename)

            # Validation results are held in memory. If the app was restarted
            # after validation, retrieve and revalidate the same server file
            # now, because Process is the action that creates output files.
            if result is None:
                try:
                    file_data = self.ftp_connection.read_file(filename)
                    errors = self.validator.validate(filename, file_data)
                except Exception as error:
                    self.log_activity(
                        f"{filename}: Unable to prepare file for processing: "
                        f"{error}",
                        "Invalid",
                        "error"
                    )
                    return

                result = {
                    "file_data": file_data,
                    "errors": list(errors),
                    "status": "Invalid" if errors else "Valid",
                }
                self.validation_results[filename] = result

                # Refresh a status that may have changed since the last run.
                self.update_file_status(filename, result["status"])
                self.save_validation_result(filename, result["status"])

            file_data = result["file_data"]
            errors = result["errors"]
            status = result["status"]

            if status == "Invalid":
                # Keep detailed validation errors in the separate text log.
                # The Process result itself is reported only in Activity.
                for validation_error in errors:
                    self.save_error_log(
                        f"{filename}: {validation_error}",
                        "VALIDATION ERROR"
                    )

                saved_path = self.save_invalid_file(filename, file_data)

            else:
                saved_path = self.save_valid_file(filename, file_data)

            # Report the successful save in the Activity tab for either case.
            # The save helpers already log the underlying reason on failure.
            if saved_path:
                self.log_activity(
                    f"File saved to: {saved_path}",
                    "Activity",
                    "normal"
                )

        finally:
            self.validation_log_active = False
            self.processing_active = False
            self.current_validation_log_file = None

    def on_download(self):
        """Download the selected remote file to the Download Directory."""

        filename = self.get_selected_filename()

        if not filename:
            self.log_activity(
                "Download cancelled: no file selected.",
                "Activity",
                "warning"
            )
            return

        try:
            file_data = self.ftp_connection.read_file(filename)
            saved_path = self.save_downloaded_file(filename, file_data)

        except Exception as error:
            message = f"Download failed for '{filename}': {error}"
            self.log_activity(message, "Activity", "error")
            messagebox.showerror("Download Failed", str(error))
            return

        self.log_activity(
            f"File saved to: {saved_path}",
            "Activity",
            "normal"
        )

        messagebox.showinfo(
        "Download Successful",
         f"'{filename}' has been downloaded successfully!\n\n"
        )

    def on_refresh(self):

        if not self.ftp_connection.is_connected():

            self.connected = False
            self.connection_status.set("Disconnected")

            self.header_indicator.configure(
                fg=self.colors["red"]
            )

            messagebox.showwarning(
                "Not Connected",
                "Please connect to the FTP server first."
            )

            return

        try:

            files = self.ftp_connection.list_files()

            self.all_files = []

            for file_data in files:
                values = list(file_data)

                if len(values) > 4:
                    values[4] = self.tested_file_status.get(
                        values[0],
                        values[4]
                    )

                self.all_files.append(tuple(values))

            self.display_files(self.all_files)

            self.selected_file.set("No file selected")

            self.log_activity(
                f"Retrieved {len(files)} files from the FTP server.",
                "Activity",
                "success"
            )

        except ftplib.all_errors + (ConnectionError,) as error:

            self.log_activity(
                f"Unable to retrieve server files: {error}",
                "Activity",
                "error"
            )

            messagebox.showerror(
                "Server Error",
                str(error)
            )

    def on_statistics(self):

        total = len(self.all_files)

        valid = sum(
            1 for file_data in self.all_files
            if file_data[4] == "Valid"
        )

        invalid = sum(
            1 for file_data in self.all_files
            if file_data[4] == "Invalid"
        )

        pending = total - valid - invalid

        messagebox.showinfo(
            "File Statistics",
            f"Total Files: {total}\n\n"
            f"Valid: {valid}\n"
            f"Invalid: {invalid}\n"
            f"Pending: {pending}\n\n"
            "Statistics are based on the current server file list."
        )

        self.log_activity(
            "File statistics viewed.",
            "Activity",
            "normal"
        )

    # ==================================================
    # HELP
    # ==================================================

    def show_help(self):

        messagebox.showinfo(
            "Application Help",
            "GEA DATA PROCESSOR\n\n"
            "1. Enter your FTP connection details.\n"
            "2. Connect to the server.\n"
            "3. Search and select a file.\n"
            "4. Use Validate to validate a selected file.\n"
            "5. Click Process to save valid files to Archive or rejected files to Error.\n"
            "6. Use Download to save a selected server file to Download Directory.\n"
            "7. Error text logs are created when Process records validation errors.\n"
            "8. Monitor activity through the log tabs.\n"
            "9. Use Open Error Logs to view text files containing actual errors only.\n"
            "10. Use Clear Activity Logs to clear the visible logs."
        )


# ======================================================
# APPLICATION ENTRY POINT
# ======================================================

if __name__ == "__main__":

    root = tk.Tk()

    ftp_connection = FTPConnection()

    app = GEADataProcessor(
        root,
        ftp_connection
    )

    root.mainloop()
