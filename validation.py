import csv
import io
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

# ======================================================
# SALES DATA VALIDATOR
# Existing validation logic is retained for future use.
# ======================================================


class ValidationContext:
    """Hold the information passed between validation handlers."""

    def __init__(self, filename, file_data):
        self.filename = filename
        self.file_data = file_data
        self.text = None


class ValidationHandler:
    """Base class for handlers in the validation chain."""

    def __init__(self, next_handler=None):
        self.next_handler = next_handler

    def set_next(self, handler):
        self.next_handler = handler
        return handler

    def handle(self, context, validator):
        errors, continue_chain = self.validate(context, validator)

        if self.next_handler and continue_chain:
            errors.extend(self.next_handler.handle(context, validator))

        return errors

    def validate(self, context, validator):
        raise NotImplementedError("Subclasses must implement validate().")


class FilenameValidationHandler(ValidationHandler):
    """Check the filename format and timestamp."""

    def validate(self, context, validator):
        errors = validator.validate_filename(context.filename)
        return errors, not errors


class EmptyFileValidationHandler(ValidationHandler):
    """Check whether the downloaded file contains data."""

    def validate(self, context, validator):
        errors = validator.validate_empty_file(context.file_data)
        return errors, not errors


class EncodingValidationHandler(ValidationHandler):
    """Decode the file as UTF-8 before CSV validation."""

    def validate(self, context, validator):
        context.text, errors = validator.validate_encoding(
            context.file_data
        )
        return errors, not errors


class CSVContentValidationHandler(ValidationHandler):
    """Validate the CSV header and its data rows."""

    def validate(self, context, validator):
        errors = []

        try:
            reader = csv.reader(
                io.StringIO(context.text, newline=""),
                strict=True
            )

            headers = next(reader, None)

            if headers is None or not any(
                header.strip() for header in headers
            ):
                return ["The CSV file is missing its header row."], False

            header_errors, header_positions = (
                validator.validate_headers(headers)
            )
            errors.extend(header_errors)
            errors.extend(
                validator.validate_rows(reader, header_positions)
            )

        except csv.Error as error:
            errors.append(f"Malformed CSV structure: {error}")

        return errors, False


class DataValidation:
    """Validate sensor CSV files using Chain of Responsibility."""

    def __init__(self):
        # Each handler performs one validation stage and passes the
        # context to the next handler only when its check succeeds.
        self.filename_handler = FilenameValidationHandler()
        self.empty_file_handler = EmptyFileValidationHandler()
        self.encoding_handler = EncodingValidationHandler()
        self.csv_handler = CSVContentValidationHandler()

        self.filename_handler.set_next(self.empty_file_handler)
        self.empty_file_handler.set_next(self.encoding_handler)
        self.encoding_handler.set_next(self.csv_handler)

    EXPECTED_HEADERS = [
        "sensor_id",
        "timestamp",
        "PM2.5",
        "PM10",
        "NO2",
        "O3",
        "CO",
        "temperature",
        "humidity",
        "SO2",
        "NH3",
        "VOC",
    ]

    READING_HEADERS = [
        "PM2.5",
        "PM10",
        "NO2",
        "O3",
        "CO",
        "temperature",
        "humidity",
        "SO2",
        "NH3",
        "VOC",
]

    FILENAME_PATTERN = re.compile(
        r"^AQ_DATA_(\d{14})\.csv$",
        re.IGNORECASE
    )

    NUMBER_PATTERN = re.compile(r"^-?\d+\.\d{3}$")

    MAX_READING = Decimal("9.99")

    # 1. Validate filename
    def validate_filename(self, filename):

        errors = []

        filename_match = self.FILENAME_PATTERN.fullmatch(filename)

        if not filename_match:
            errors.append(
                "Incorrect filename format. Expected "
                "AQ_DATA_YYYYMMDDHHMMSS.csv."
            )

        else:
            try:
                datetime.strptime(
                    filename_match.group(1),
                    "%Y%m%d%H%M%S"
                )

            except ValueError:
                errors.append(
                    "Filename contains an invalid date or time."
                )

        return errors

    # 2. Validate whether the file is empty
    def validate_empty_file(self, file_data):

        if not file_data:
            return ["The file is empty (0 bytes)."]

        return []

    # 3. Validate file encoding
    def validate_encoding(self, file_data):

        try:
            return file_data.decode("utf-8-sig"), []

        except UnicodeDecodeError:
            return None, ["The file is not valid UTF-8 text."]

    # 4. Validate CSV headers
    def validate_headers(self, headers):

        errors = []

        missing = [
            header for header in self.EXPECTED_HEADERS
            if header not in headers
        ]

        unexpected = [
            header for header in headers
            if header not in self.EXPECTED_HEADERS
        ]

        duplicates = sorted({
            header for header in headers
            if headers.count(header) > 1
        })

        if missing:
            errors.append(
                "Missing or incorrectly named headers: "
                + ", ".join(missing)
            )

        if unexpected:
            errors.append(
                "Unexpected or misspelt headers: "
                + ", ".join(unexpected)
            )

        if duplicates:
            errors.append(
                "Duplicate headers: "
                + ", ".join(duplicates)
            )

        if not missing and not unexpected and not duplicates:
            if headers != self.EXPECTED_HEADERS:
                errors.append("CSV headers are in the wrong order.")

        header_positions = (
            {}
            if duplicates
            else {
                header: index
                for index, header in enumerate(headers)
            }
        )

        return errors, header_positions

    # 5. Validate sensor IDs

    def validate_sensor_id(
            self, row, row_number, header_positions, seen_sensor_ids
        ):
    
            errors = []
    
            sensor_index = header_positions.get("sensor_id")
    
            if sensor_index is not None and sensor_index < len(row):
    
                sensor_id = row[sensor_index].strip()
    
                if not sensor_id:
                    errors.append(
                        f"Row {row_number}: sensor_id is missing."
                    )
    
                elif sensor_id in seen_sensor_ids:
                    errors.append(
                        f"Row {row_number}: duplicated sensor_id "
                        f"'{sensor_id}'."
                    )
    
                else:
                    seen_sensor_ids.add(sensor_id)
    
            return errors


    # 6. Validate individual sensor readings
    def validate_reading(self, value, column_name, row_number):

        errors = []

        if not value:
            errors.append(
                f"Row {row_number}: {column_name} is missing."
            )
            return errors

        if not self.NUMBER_PATTERN.fullmatch(value):
            errors.append(
                f"Row {row_number}: {column_name} must be "
                "a number must be 3 decimal places."
            )
            return errors

        try:
            reading = Decimal(value)

        except InvalidOperation:
            errors.append(
                f"Row {row_number}: {column_name} is not numeric."
            )
            return errors

        if not reading.is_finite():
            errors.append(
                f"Row {row_number}: {column_name} must be finite."
            )

        elif reading > self.MAX_READING:
            errors.append(
                f"Row {row_number}: {column_name} exceeds 9.99."
            )

        return errors

    # 7. Validate all sensor readings in one row
    def validate_readings(self, row, row_number, header_positions):

        errors = []

        for column_name in self.READING_HEADERS:

            column_index = header_positions.get(column_name)

            if column_index is None or column_index >= len(row):
                continue

            value = row[column_index].strip()

            errors.extend(
                self.validate_reading(
                    value,
                    column_name,
                    row_number
                )
            )

        return errors

    # 8. Validate CSV data rows
    def validate_rows(self, reader, header_positions):

        errors = []
        seen_sensor_ids = set()
        data_row_count = 0

        for row_number, row in enumerate(reader, start=2):

            data_row_count += 1

            if not row or not any(value.strip() for value in row):
                errors.append(
                    f"Row {row_number}: blank row found."
                )
                continue

            if len(row) != len(self.EXPECTED_HEADERS):
                errors.append(
                    f"Row {row_number}: expected 12 columns, "
                    f"found {len(row)}."
                )

            errors.extend(
                self.validate_sensor_id(
                    row,
                    row_number,
                    header_positions,
                    seen_sensor_ids
                )
            )

            errors.extend(
                self.validate_readings(
                    row,
                    row_number,
                    header_positions
                )
            )

        if data_row_count == 0:
            errors.append(
                "The CSV contains headers but no data rows."
            )

        return errors

    # 9. Run the content-validation part of the chain.
    def validate_file_content(self, file_data):
        context = ValidationContext("", file_data)
        return self.empty_file_handler.handle(context, self)

    # 10. Start the complete validation chain.
    def validate(self, filename, file_data):
        context = ValidationContext(filename, file_data)
        return self.filename_handler.handle(context, self)
