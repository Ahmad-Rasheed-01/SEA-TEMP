"""Centralized theme and styling system for the SEA application.

This module provides a unified styling system to eliminate code duplication
across GUI components and ensure consistent visual appearance.
"""

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QObject


class Theme(QObject):
    """Centralized theme management for consistent styling."""
    
    # Color palette
    COLORS = {
        'primary': '#0078d4',
        'primary_hover': '#106ebe',
        'primary_pressed': '#005a9e',
        'secondary': '#F0F0F0',
        'secondary_hover': '#E0E0E0',
        'secondary_pressed': '#D0D0D0',
        'success': '#107c10',
        'success_hover': '#0e6e0e',
        'success_pressed': '#0c5d0c',
        'danger': '#d13438',
        'danger_hover': '#b52d30',
        'danger_pressed': '#a02729',
        'warning': '#ff8c00',
        'warning_hover': '#e67c00',
        'warning_pressed': '#cc6f00',
        'background': '#2D3250',
        'surface': '#1E2235',
        'border': '#676F9D',
        'text_primary': '#FFFFFF',
        'text_secondary': '#AAAAAA',
        'text_dark': '#333333',
        'text_muted': '#666666',
        'disabled': '#3A3F5F',
        'disabled_text': '#888888'
    }
    
    # Font settings
    FONTS = {
        'family': "'Segoe UI', Arial, sans-serif",
        'size_small': '10px',
        'size_normal': '13px',
        'size_large': '16px'
    }
    
    # Common measurements
    MEASUREMENTS = {
        'border_radius': '4px',
        'border_radius_large': '8px',
        'padding_small': '5px',
        'padding_normal': '10px 20px',
        'padding_large': '15px 25px',
        'margin_small': '5px',
        'margin_normal': '10px',
        'button_min_width': '90px'
    }
    
    @classmethod
    def get_button_style(cls, button_type='primary', size='normal'):
        """Get standardized button styling.
        
        Args:
            button_type (str): Button type (primary, secondary, success, danger, warning)
            size (str): Button size (small, normal, large)
            
        Returns:
            str: CSS style string
        """
        colors = {
            'primary': (cls.COLORS['primary'], cls.COLORS['primary_hover'], cls.COLORS['primary_pressed']),
            'secondary': (cls.COLORS['secondary'], cls.COLORS['secondary_hover'], cls.COLORS['secondary_pressed']),
            'success': (cls.COLORS['success'], cls.COLORS['success_hover'], cls.COLORS['success_pressed']),
            'danger': (cls.COLORS['danger'], cls.COLORS['danger_hover'], cls.COLORS['danger_pressed']),
            'warning': (cls.COLORS['warning'], cls.COLORS['warning_hover'], cls.COLORS['warning_pressed'])
        }
        
        bg, hover, pressed = colors.get(button_type, colors['primary'])
        text_color = 'white' if button_type != 'secondary' else cls.COLORS['text_dark']
        border_color = bg if button_type != 'secondary' else cls.COLORS['border']
        
        padding = {
            'small': '5px 10px',
            'normal': cls.MEASUREMENTS['padding_normal'],
            'large': cls.MEASUREMENTS['padding_large']
        }.get(size, cls.MEASUREMENTS['padding_normal'])
        
        return f"""
            QPushButton {{
                background-color: {bg};
                color: {text_color};
                border: 1px solid {border_color};
                border-radius: {cls.MEASUREMENTS['border_radius']};
                padding: {padding};
                font-size: {cls.FONTS['size_normal']};
                font-weight: 500;
                min-width: {cls.MEASUREMENTS['button_min_width']};
                margin: {cls.MEASUREMENTS['margin_small']};
                font-family: {cls.FONTS['family']};
            }}
            QPushButton:hover {{
                background-color: {hover};
                border-color: {hover};
            }}
            QPushButton:pressed {{
                background-color: {pressed};
                border-color: {pressed};
            }}
            QPushButton:disabled {{
                background-color: {cls.COLORS['disabled']};
                color: {cls.COLORS['disabled_text']};
                border-color: {cls.COLORS['disabled']};
            }}
        """
    
    @classmethod
    def get_dialog_style(cls):
        """Get standardized dialog styling.
        
        Returns:
            str: CSS style string for dialogs
        """
        return f"""
            QDialog {{
                background-color: {cls.COLORS['background']};
                border: 2px solid {cls.COLORS['border']};
                border-radius: {cls.MEASUREMENTS['border_radius_large']};
                font-family: {cls.FONTS['family']};
                color: {cls.COLORS['text_primary']};
            }}
            QDialog QLabel {{
                color: {cls.COLORS['text_primary']};
                font-size: {cls.FONTS['size_normal']};
                background-color: transparent;
            }}
        """
    
    @classmethod
    def get_progress_bar_style(cls, style_type='default'):
        """Get standardized progress bar styling.
        
        Args:
            style_type (str): Style type (default, success, warning, error)
            
        Returns:
            str: CSS style string
        """
        chunk_colors = {
            'default': cls.COLORS['primary'],
            'success': cls.COLORS['success'],
            'warning': cls.COLORS['warning'],
            'error': cls.COLORS['danger']
        }
        
        chunk_color = chunk_colors.get(style_type, chunk_colors['default'])
        
        return f"""
            QProgressBar {{
                border: 1px solid {cls.COLORS['border']};
                border-radius: {cls.MEASUREMENTS['border_radius']};
                text-align: center;
                background-color: #f0f0f0;
                font-size: 12px;
                font-family: {cls.FONTS['family']};
            }}
            QProgressBar::chunk {{
                background-color: {chunk_color};
                border-radius: 2px;
            }}
        """
    
    @classmethod
    def get_status_label_style(cls, status_type='normal'):
        """Get standardized status label styling.
        
        Args:
            status_type (str): Status type (normal, success, warning, error)
            
        Returns:
            str: CSS style string
        """
        colors = {
            'normal': cls.COLORS['text_dark'],
            'success': cls.COLORS['success'],
            'warning': cls.COLORS['warning'],
            'error': cls.COLORS['danger']
        }
        
        color = colors.get(status_type, colors['normal'])
        
        return f"""
            QLabel {{
                color: {color};
                padding: 2px;
                background-color: transparent;
                font-family: {cls.FONTS['family']};
                font-size: {cls.FONTS['size_small']};
            }}
        """
    
    @classmethod
    def apply_theme_to_widget(cls, widget, widget_type='default'):
        """Apply theme styling to a widget.
        
        Args:
            widget: The widget to style
            widget_type (str): Type of widget styling to apply
        """
        if widget_type == 'dialog':
            widget.setStyleSheet(cls.get_dialog_style())
        elif widget_type == 'button_primary':
            widget.setStyleSheet(cls.get_button_style('primary'))
        elif widget_type == 'button_secondary':
            widget.setStyleSheet(cls.get_button_style('secondary'))
        elif widget_type == 'progress_bar':
            widget.setStyleSheet(cls.get_progress_bar_style())
        # Add more widget types as needed


class StyleManager:
    """Manager for applying consistent styles across the application."""
    
    @staticmethod
    def apply_button_style(button, button_type='primary', size='normal'):
        """Apply standardized button styling.
        
        Args:
            button: QPushButton to style
            button_type (str): Button type
            size (str): Button size
        """
        button.setStyleSheet(Theme.get_button_style(button_type, size))
    
    @staticmethod
    def apply_dialog_style(dialog):
        """Apply standardized dialog styling.
        
        Args:
            dialog: QDialog to style
        """
        dialog.setStyleSheet(Theme.get_dialog_style())
    
    @staticmethod
    def apply_progress_bar_style(progress_bar, style_type='default'):
        """Apply standardized progress bar styling.
        
        Args:
            progress_bar: QProgressBar to style
            style_type (str): Style type
        """
        progress_bar.setStyleSheet(Theme.get_progress_bar_style(style_type))
    
    @staticmethod
    def apply_status_label_style(label, status_type='normal'):
        """Apply standardized status label styling.
        
        Args:
            label: QLabel to style
            status_type (str): Status type
        """
        label.setStyleSheet(Theme.get_status_label_style(status_type))