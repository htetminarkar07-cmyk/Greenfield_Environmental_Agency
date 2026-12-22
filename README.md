# Automated Air Quality Data Ingestion and Validation System

## Overview

GEA Data Processor is a Python-based desktop application developed to automate the retrieval, validation and management of air quality sensor data stored on an FTP server. The system provides a graphical user interface (GUI) that allows users to connect to an FTP server, browse available CSV files, validate their contents and organise them according to their validation results.

The application checks whether incoming files follow the required naming convention, CSV structure and data validation rules. Valid files are stored in an archive directory, while invalid files are moved to a separate error directory for further inspection. It also provides activity monitoring and error logging to help users track file operations and identify validation problems.

## Key Features

- **FTP Server Connection:** Connects to a remote FTP server using the provided host, username and password. Supports connecting, disconnecting and retrieving available server files.

- **Remote File Browser:** Displays available server files with their filenames, file types, sizes, modification dates and validation statuses. Users can search for specific files, refresh the listing and select files for further operations.

- **CSV File Validation:** Automatically checks downloaded sensor data files through a series of validation stages, including:
  - Filename format and timestamp validation (`AQ_DATA_YYYYMMDDHHMMSS.csv`).
  - Empty file and UTF-8 encoding checks.
  - Required CSV headers, missing or unexpected headers, duplicate headers and header order.
  - Row structure, column count and blank rows.
  - Missing or duplicated sensor IDs.
  - Numeric sensor readings, three decimal places and the maximum permitted value of 9.99.

- **File Processing and Management:** Separates file validation from processing. Valid files are saved to the Archive directory, while invalid files are stored in the Error directory with their original contents preserved. Existing files are not overwritten.

- **File Download:** Allows users to download selected files directly from the FTP server into a configurable Download directory.

- **Activity Monitoring and Error Logging:** Provides separate Activity, Valid and Invalid log tabs to monitor application operations and validation results. Actual processing errors are recorded in separate text log files with uniquely generated UUID v1 filenames.

- **Validation Status Tracking:** Maintains file validation statuses (Valid, Invalid and Pending) and saves tested-file statuses in a JSON file so they can be restored when the application is reopened.

- **File Statistics:** Displays the total number of files and their current validation statuses, including valid, invalid and pending files.
