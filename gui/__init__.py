# SEA GUI Package

# Import GUI components
from .main_window import MainWindow
from .layouts.header import Header
from .content_area import ContentArea
from .layouts.footer import Footer
from .config_widgets.output_config import OutputConfig
from .config_widgets.collection_options import CollectionOptions
from .viewers.tabs_container import TabsContainer
from .viewers.status_tab import StatusTab
from .viewers.results_viewer import ResultsViewer
from .styling.widgets import generate_logo
from .styling.styles import apply_styles

__all__ = [
    'MainWindow',
    'Header',
    'ContentArea',
    'Footer',
    'OutputConfig',
    'CollectionOptions',
    'TabsContainer',
    'StatusTab',
    'ResultsViewer',
    'generate_logo',
    'apply_styles'
]