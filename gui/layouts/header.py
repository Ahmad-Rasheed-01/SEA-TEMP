from PyQt5.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap, QPainter, QBrush, QPainterPath
import os


class Header(QWidget):
    """
    Header component with logo and title.
    """
    
    def __init__(self, parent=None):
        """
        Initialize the header.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
        self.setup_ui()
    
    def make_circular_pixmap(self, pixmap, size):
        """
        Create a circular version of the pixmap using bitmap mask.
        
        Args:
            pixmap: The original QPixmap
            size: The desired size for the circular image
        
        Returns:
            QPixmap: Circular version of the input pixmap
        """
        # Scale the original pixmap to the desired size
        scaled_pixmap = pixmap.scaled(size, size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        
        # Create a circular mask
        mask = QPixmap(size, size)
        mask.fill(Qt.transparent)
        
        # Paint the circular mask
        mask_painter = QPainter(mask)
        mask_painter.setRenderHint(QPainter.Antialiasing)
        mask_painter.setBrush(QBrush(Qt.black))
        mask_painter.setPen(Qt.NoPen)
        mask_painter.drawEllipse(0, 0, size, size)
        mask_painter.end()
        
        # Apply the mask to the scaled pixmap
        scaled_pixmap.setMask(mask.createMaskFromColor(Qt.transparent, Qt.MaskInColor))
        
        # Create final circular pixmap with transparent background
        circular_pixmap = QPixmap(size, size)
        circular_pixmap.fill(Qt.transparent)
        
        # Draw the masked pixmap onto the final pixmap
        final_painter = QPainter(circular_pixmap)
        final_painter.setRenderHint(QPainter.Antialiasing)
        final_painter.drawPixmap(0, 0, scaled_pixmap)
        final_painter.end()
        
        return circular_pixmap
    
    def setup_ui(self):
        """
        Set up the user interface.
        """
        # Main layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 10, 20, 10)
        
        # Logo - Modern circular approach
        logo_label = QLabel()
        from infrastructure.general.system_utils import SystemUtils
        logo_path = SystemUtils.get_resource_path(os.path.join('gui', 'resources', 'logo.jpeg'))
        
        if os.path.exists(logo_path):
            logo_pixmap = QPixmap(logo_path)
            # Create circular version of the logo
            circular_logo = self.make_circular_pixmap(logo_pixmap, 60)
            logo_label.setPixmap(circular_logo)
        else:
            # Fallback: create circular background with text
            fallback_pixmap = QPixmap(60, 60)
            fallback_pixmap.fill(Qt.transparent)
            
            painter = QPainter(fallback_pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            
            # Draw circular background
            painter.setBrush(QBrush(Qt.blue))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(0, 0, 60, 60)
            
            # Draw text
            painter.setPen(Qt.white)
            painter.drawText(fallback_pixmap.rect(), Qt.AlignCenter, "SEA")
            painter.end()
            
            logo_label.setPixmap(fallback_pixmap)
        
        logo_label.setAlignment(Qt.AlignCenter)
        logo_label.setFixedSize(70, 70)
        
        # Apply round border styling that complements the circular image
        logo_label.setStyleSheet("""
            QLabel {
                border: 2px solid rgba(255, 255, 255, 0.3);
                border-radius: 35px;
                background: rgba(255, 255, 255, 0.05);
                padding: 5px;
            }
            QLabel:hover {
                border: 2px solid rgba(255, 255, 255, 0.5);
                background: rgba(255, 255, 255, 0.1);
            }
        """)
        
        layout.addWidget(logo_label)
        
        # Title container with main title and subtitle
        title_container = QWidget()
        title_layout = QVBoxLayout(title_container)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(2)
        
        # Main title
        title = QLabel("System Evidence Aggregator")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)
        title.setStyleSheet("""
            QLabel {
                color: #ffffff;
                background: transparent;
            }
        """)
        title_layout.addWidget(title)
        
        # Subtitle
        subtitle = QLabel("A collection utility for LITE")
        subtitle_font = QFont()
        subtitle_font.setPointSize(12)
        subtitle_font.setItalic(True)
        subtitle.setFont(subtitle_font)
        subtitle.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)
        subtitle.setStyleSheet("""
            QLabel {
                color: #ffffff;
                background: transparent;
            }
        """)
        title_layout.addWidget(subtitle)
        
        layout.addWidget(title_container)
        
        # Add a spacer to push everything to the left
        layout.addStretch()
        
        # Set a fixed height for the header
        self.setFixedHeight(80)
        
        # Set dark background styling
        self.setStyleSheet("""
            Header {
                background: rgba(0, 0, 0, 0.1);
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            }
        """)