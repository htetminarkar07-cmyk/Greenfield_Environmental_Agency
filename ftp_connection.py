import ftplib
import io
from datetime import datetime

# ======================================================
# FTP CONNECTION
# ======================================================

class FTPConnection:
    """Handle FTP connection, disconnection and remote file listing."""

    def __init__(self):
        self.client = None

    def connect(self, host, username, password, port=21, timeout=10):
        """Connect and log in to an FTP server."""

        self.disconnect()
        ftp = ftplib.FTP()

        try:
            ftp.connect(host, port, timeout=timeout)
            ftp.login(username, password)
            ftp.set_pasv(True)

        except ftplib.all_errors:
            ftp.close()
            raise

        self.client = ftp
        return ftp.getwelcome()

    def disconnect(self):
        """Close the current FTP connection."""

        if self.client is None:
            return

        ftp = self.client
        self.client = None

        try:
            ftp.quit()
        except ftplib.all_errors:
            ftp.close()

    def is_connected(self):
        """Check whether the FTP connection is active."""

        if self.client is None:
            return False

        try:
            self.client.voidcmd("NOOP")
            return True

        except ftplib.all_errors:
            self.client.close()
            self.client = None
            return False

    def list_files(self):
        """Retrieve remote files."""

        if not self.is_connected():
            raise ConnectionError("There is no active FTP connection.")

        try:
            entries = list(self.client.mlsd())
            return self._format_mlsd_entries(entries)

        except ftplib.all_errors:
            return self._list_with_nlst()

    def read_file(self, filename):
        """Download a remote file into memory."""

        if not self.is_connected():
            raise ConnectionError("There is no active FTP connection.")

        file_data = io.BytesIO()

        self.client.retrbinary(
            f"RETR {filename}",
            file_data.write
        )

        return file_data.getvalue()

    def _format_mlsd_entries(self, entries):

        rows = []

        for remote_name, facts in entries:

            if facts.get("type", "file").lower() != "file":
                continue

            filename = remote_name.rsplit("/", 1)[-1]

            extension = (
                filename.rsplit(".", 1)[-1]
                if "." in filename else ""
            )

            file_type = extension.upper() if extension else "FILE"

            try:
                file_size = f"{int(facts.get('size')):,} B"
            except (TypeError, ValueError):
                file_size = "Unknown"

            modified = self._format_timestamp(
                facts.get("modify", "")
            )

            rows.append((
                filename,
                file_type,
                file_size,
                modified,
                "Pending"
            ))

        return rows

    def _list_with_nlst(self):
        """Fallback listing for servers without MLSD support."""

        rows = []
        current_directory = self.client.pwd()

        for remote_path in self.client.nlst():

            filename = remote_path.rstrip("/").rsplit("/", 1)[-1]

            if filename in ("", ".", ".."):
                continue

            try:
                size = self.client.size(remote_path)

            except ftplib.all_errors:

                try:
                    self.client.cwd(remote_path)

                except ftplib.all_errors:
                    size = None

                else:
                    self.client.cwd(current_directory)
                    continue

            extension = (
                filename.rsplit(".", 1)[-1]
                if "." in filename else ""
            )

            file_type = extension.upper() if extension else "FILE"

            file_size = (
                f"{int(size):,} B"
                if size is not None else "Unknown"
            )

            modified = self._get_modified_time(remote_path)

            rows.append((
                filename,
                file_type,
                file_size,
                modified,
                "Pending"
            ))

        return rows

    def _get_modified_time(self, remote_path):

        try:
            response = self.client.sendcmd(f"MDTM {remote_path}")
            timestamp = response.split()[-1]

            return self._format_timestamp(timestamp)

        except ftplib.all_errors:
            return "Unknown"

    @staticmethod
    def _format_timestamp(value):

        try:
            modified = datetime.strptime(
                value[:14],
                "%Y%m%d%H%M%S"
            )

            return modified.strftime("%Y-%m-%d %H:%M")

        except (TypeError, ValueError):
            return "Unknown"
