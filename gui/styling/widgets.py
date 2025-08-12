from PyQt5.QtGui import QPixmap, QColor, QPainter, QPen
from PyQt5.QtCore import Qt
import os

def load_logo(size=60):
    """
    Load the application logo from resources with modern scaling.
    
    Args:
        size (int): Desired size for the logo (default: 60px)
    
    Returns:
        QPixmap: The loaded and scaled logo as a QPixmap object.
    """
    from infrastructure.general.system_utils import SystemUtils
    logo_path = SystemUtils.get_resource_path(os.path.join('gui', 'resources', 'logo.png'))
    
    if os.path.exists(logo_path):
        logo_pixmap = QPixmap(logo_path)
        # Scale logo while maintaining aspect ratio with smooth transformation
        return logo_pixmap.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    else:
        # Fallback: generate a simple logo if file not found
        return generate_fallback_logo(size)

def generate_fallback_logo(size=60):
    """
    Generate a fallback logo if the main logo file is not available.
    
    Args:
        size (int): Size of the logo to generate
    
    Returns:
        QPixmap: The generated fallback logo as a QPixmap object.
    """
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    
    # Draw a simple logo
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    
    # Calculate proportional sizes
    outer_margin = size // 16
    inner_margin = size // 4
    line_width = max(2, size // 20)
    
    # Draw outer circle
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor("#676F9D"))
    painter.drawEllipse(outer_margin, outer_margin, size - 2*outer_margin, size - 2*outer_margin)
    
    # Draw inner circle
    painter.setBrush(QColor("#2D3250"))
    painter.drawEllipse(inner_margin, inner_margin, size - 2*inner_margin, size - 2*inner_margin)
    
    # Draw system-like lines
    painter.setPen(QPen(QColor("#FFFFFF"), line_width))
    center = size // 2
    quarter = size // 4
    
    # Cross lines
    painter.drawLine(center, outer_margin + 5, center, inner_margin - 5)
    painter.drawLine(center, size - inner_margin + 5, center, size - outer_margin - 5)
    painter.drawLine(outer_margin + 5, center, inner_margin - 5, center)
    painter.drawLine(size - inner_margin + 5, center, size - outer_margin - 5, center)
    
    painter.end()
    return pixmap

# Deprecated: Keep for backward compatibility
def generate_logo():
    """
    Deprecated: Use load_logo() instead.
    Generate a simple logo for the application.
    
    Returns:
        QPixmap: The generated logo as a QPixmap object.
    """
    return generate_fallback_logo(80)