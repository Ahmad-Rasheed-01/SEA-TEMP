# Memory Dump Implementation

## Overview

The Memory Dump functionality allows users to capture memory dumps using AVML (Acquire Volatile Memory for Linux) within the SEA application. This document describes the implementation details and how it integrates with the rest of the application.

## Components

### Menu System

The Memory Dump functionality is accessible through the Captures menu in the main window. The menu system is implemented using the `MenuManager` class, which provides a centralized way to create and manage menus.

```
SEA Application
├── File Menu
│   └── Exit
├── Captures Menu
│   ├── Network Capture
│   └── Memory Dump
└── Help Menu
    └── About
```

The Memory Dump menu item is disabled when a collection is running to prevent conflicts between collection processes.

### Memory Dump Dialog

The Memory Dump dialog (`MemoryDumpDialog`) is implemented as a modal dialog that allows users to configure and run AVML memory dumps. The dialog includes the following features:

- Output directory selection
- Filename configuration
- Compression options
- Format selection (LIME/Raw)
- Verbose output option
- Custom AVML arguments
- Command preview
- Dump status monitoring

### Integration with Application State

The Memory Dump functionality integrates with the application state system to ensure that it doesn't interfere with ongoing collections. When a collection is running, the Memory Dump menu item is disabled.

## Implementation Details

### Directory Structure

```
SEA Application
├── gui
│   ├── dialogs
│   │   └── memory_dump_dialog.py
│   ├── menus
│   │   ├── captures
│   │   │   └── memory
│   │   │       ├── __init__.py
│   │   │       └── memory_dump_action.py
│   │   ├── __init__.py
│   │   └── menu_manager.py
│   └── main_window.py
└── bin
    └── avml
```

### Files

- `gui/dialogs/memory_dump_dialog.py`: Implements the Memory Dump dialog
- `gui/menus/captures/memory/memory_dump_action.py`: Implements the memory dump menu action
- `gui/menus/captures/memory/__init__.py`: Memory capture module exports
- `gui/menus/captures/menu/captures_menu.py`: Updated to include memory dump action
- `gui/menus/__init__.py`: Updated to export memory dump action
- `gui/main_window.py`: Integrates the memory dump dialog handler
- `bin/avml`: The AVML binary used for memory capture

### Menu Integration

The menu system is integrated into the main window using the `MenuManager` class. The memory dump action is added to the Captures menu alongside the network capture functionality.

```python
# Create memory dump action using the dedicated class
memory_dump = MemoryDumpAction(self.parent)
self.actions["memory_dump"] = memory_dump.create_action()

# Add the actions to the menu
self.menu.addAction(self.actions["network_capture"])
self.menu.addAction(self.actions["memory_dump"])
```

### Memory Dump Dialog

The Memory Dump dialog is implemented as a `QDialog` subclass that provides a user interface for configuring and running AVML memory dumps. The dialog includes tabs for basic settings, advanced options, and output/storage configuration.

The dialog uses the AVML binary located in the `bin` directory to perform the memory dump. It checks for the existence of the binary and ensures it has the necessary permissions before allowing the user to start a dump.

### Application State Integration

The Memory Dump functionality integrates with the application state system to ensure that it doesn't interfere with ongoing collections. The `update_menu_state` method in `MainWindow` is called when the collection state changes, and it updates the enabled/disabled state of both Network Capture and Memory Dump menu items.

```python
def update_state(self, collection_running):
    # Disable network capture when a collection is running
    network_capture_action = self.get_action("network_capture")
    if network_capture_action:
        network_capture_action.setEnabled(not collection_running)
        
    # Disable memory dump when a collection is running
    memory_dump_action = self.get_action("memory_dump")
    if memory_dump_action:
        memory_dump_action.setEnabled(not collection_running)
```

## AVML Configuration Options

### Basic Settings

- **Compression**: Enable/disable compression of the memory dump
- **Format**: Choose between LIME format (default) or raw format

### Advanced Settings

- **Verbose Output**: Enable verbose logging during the dump process
- **Custom Arguments**: Specify additional AVML command-line arguments

### Output Configuration

- **Output Directory**: Directory where the memory dump will be saved
- **Filename**: Name of the output file (automatically includes timestamp)

## Usage

1. Launch the SEA application
2. Click on the Captures menu
3. Select Memory Dump
4. Configure the dump settings in the dialog:
   - **Basic Settings**: Set compression and format options
   - **Advanced**: Configure verbose output and custom arguments
   - **Output & Storage**: Set output directory and filename
5. Review the command preview
6. Click Start Dump to begin capturing memory
7. Monitor the progress and status
8. The captured data will be saved to the specified output directory

## Output Files

The memory dump process creates the following files:

- **Memory dump file**: The actual memory dump (`.lime` or `.raw` format)
- **Metadata file**: JSON file containing dump configuration and timestamp

### Metadata Format

```json
{
  "timestamp": "2024-01-15T10:30:45.123456",
  "command": "avml --compress output.lime",
  "output_file": "/path/to/output.lime",
  "compression": true,
  "format": "lime",
  "verbose": false,
  "custom_args": ""
}
```

## Error Handling

The implementation includes comprehensive error handling:

- **AVML availability check**: Verifies the binary exists and is executable
- **Output directory validation**: Creates directories if they don't exist
- **Process monitoring**: Captures stderr output for detailed error reporting
- **Graceful termination**: Allows stopping dumps in progress

## Future Enhancements

- Integration with the results viewer to analyze memory dumps
- Support for remote memory capture on target systems
- Integration with memory analysis tools (e.g., Volatility)
- Automated memory dump analysis and reporting
- Support for additional memory acquisition tools
- Memory dump verification and integrity checking