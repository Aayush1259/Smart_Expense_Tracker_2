"""
Export & Reporting Module (Enhanced Phase 2.4)

Provides comprehensive export and reporting functionality
for the expense tracker with multiple formats, templates,
email delivery, cloud storage, and batch operations.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Dict, List, Optional, Tuple, Callable, Any
from datetime import datetime, timedelta
import pandas as pd
import io
import logging
from enum import Enum
from dataclasses import dataclass
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import threading
from abc import ABC, abstractmethod

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s:%(message)s')


class ExportFormat(Enum):
    """Supported export formats."""
    CSV = 'csv'
    EXCEL = 'xlsx'
    PDF = 'pdf'
    JSON = 'json'
    HTML = 'html'


class ReportType(Enum):
    """Predefined report types."""
    MONTHLY_SUMMARY = 'monthly'
    CATEGORY_BREAKDOWN = 'category'
    SPENDING_TRENDS = 'trends'
    BUDGET_COMPARISON = 'budget'
    CUSTOM = 'custom'


@dataclass
class ExportConfig:
    """Configuration for export operations."""
    include_charts: bool = False
    include_summary: bool = True
    include_details: bool = True
    date_format: str = '%Y-%m-%d'
    currency_symbol: str = '$'
    decimal_places: int = 2


@dataclass
class ReportConfig:
    """Configuration for report generation."""
    title: str
    start_date: datetime
    end_date: datetime
    format: ExportFormat = ExportFormat.PDF
    include_charts: bool = True
    include_summary: bool = True
    template: str = 'default'
    filters: Optional[Dict] = None


class ExportEngine:
    """Core export engine supporting multiple formats."""
    
    def __init__(self, config: Optional[ExportConfig] = None):
        """
        Initialize export engine.
        
        Args:
            config: Export configuration
        """
        self.config = config or ExportConfig()
        self.export_handlers = {
            ExportFormat.CSV: self._export_csv,
            ExportFormat.EXCEL: self._export_excel,
            ExportFormat.JSON: self._export_json,
            ExportFormat.HTML: self._export_html,
            ExportFormat.PDF: self._export_pdf,
        }
    
    def export(
        self,
        data: pd.DataFrame,
        filepath: str,
        format: ExportFormat,
        metadata: Optional[Dict] = None
    ) -> bool:
        """
        Export data to specified format.
        
        Args:
            data: DataFrame to export
            filepath: Output file path
            format: Export format
            metadata: Additional metadata
            
        Returns:
            True if successful
        """
        try:
            handler = self.export_handlers.get(format)
            if not handler:
                logging.error(f"Unsupported format: {format}")
                return False
            
            return handler(data, filepath, metadata)
        except Exception as e:
            logging.error(f"Export error: {e}")
            return False
    
    def _export_csv(
        self,
        data: pd.DataFrame,
        filepath: str,
        metadata: Optional[Dict] = None
    ) -> bool:
        """Export to CSV format."""
        try:
            data.to_csv(filepath, index=False, encoding='utf-8')
            logging.info(f"CSV export successful: {filepath}")
            return True
        except Exception as e:
            logging.error(f"CSV export failed: {e}")
            return False
    
    def _export_excel(
        self,
        data: pd.DataFrame,
        filepath: str,
        metadata: Optional[Dict] = None
    ) -> bool:
        """Export to Excel format."""
        try:
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                data.to_excel(writer, sheet_name='Data', index=False)
                
                # Add metadata sheet if provided
                if metadata:
                    meta_df = pd.DataFrame([metadata])
                    meta_df.to_excel(writer, sheet_name='Metadata', index=False)
            
            logging.info(f"Excel export successful: {filepath}")
            return True
        except Exception as e:
            logging.error(f"Excel export failed: {e}")
            return False
    
    def _export_json(
        self,
        data: pd.DataFrame,
        filepath: str,
        metadata: Optional[Dict] = None
    ) -> bool:
        """Export to JSON format."""
        try:
            export_data = {
                'metadata': metadata or {},
                'data': data.to_dict('records')
            }
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, default=str)
            
            logging.info(f"JSON export successful: {filepath}")
            return True
        except Exception as e:
            logging.error(f"JSON export failed: {e}")
            return False
    
    def _export_html(
        self,
        data: pd.DataFrame,
        filepath: str,
        metadata: Optional[Dict] = None
    ) -> bool:
        """Export to HTML format."""
        try:
            html_content = """
            <html>
            <head>
                <meta charset="UTF-8">
                <title>Expense Report</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 20px; }
                    table { border-collapse: collapse; width: 100%; }
                    th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
                    th { background-color: #2196F3; color: white; }
                    .metadata { font-size: 12px; color: #666; margin-bottom: 20px; }
                </style>
            </head>
            <body>
            """
            
            # Add metadata
            if metadata:
                html_content += "<div class='metadata'>"
                for key, value in metadata.items():
                    html_content += f"<p><strong>{key}:</strong> {value}</p>"
                html_content += "</div>"
            
            # Add table
            html_content += data.to_html(index=False)
            html_content += "</body></html>"
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logging.info(f"HTML export successful: {filepath}")
            return True
        except Exception as e:
            logging.error(f"HTML export failed: {e}")
            return False
    
    def _export_pdf(
        self,
        data: pd.DataFrame,
        filepath: str,
        metadata: Optional[Dict] = None
    ) -> bool:
        """Export to PDF format."""
        try:
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
            from reportlab.lib.units import inch
            
            doc = SimpleDocTemplate(filepath, pagesize=letter)
            elements = []
            styles = getSampleStyleSheet()
            
            # Add metadata
            if metadata:
                for key, value in metadata.items():
                    para = Paragraph(f"<b>{key}:</b> {value}", styles['Normal'])
                    elements.append(para)
                elements.append(Spacer(1, 0.3*inch))
            
            # Create table
            table_data = [list(data.columns)] + data.values.tolist()
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2196F3')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            
            elements.append(table)
            doc.build(elements)
            
            logging.info(f"PDF export successful: {filepath}")
            return True
        except ImportError:
            logging.warning("reportlab not available for PDF export")
            return False
        except Exception as e:
            logging.error(f"PDF export failed: {e}")
            return False


class ReportTemplate:
    """Base class for report templates."""
    
    def __init__(self, name: str):
        """Initialize template."""
        self.name = name
        self.sections = []
    
    def add_section(self, title: str, content: str) -> None:
        """Add section to template."""
        self.sections.append({'title': title, 'content': content})
    
    def render(self) -> str:
        """Render template to HTML."""
        html = f"<h1>{self.name}</h1>"
        for section in self.sections:
            html += f"<h2>{section['title']}</h2>"
            html += f"<p>{section['content']}</p>"
        return html


class DefaultReportTemplate(ReportTemplate):
    """Default report template."""
    
    def __init__(self):
        """Initialize default template."""
        super().__init__("Expense Report")
    
    def build_from_data(
        self,
        data: Dict[str, Any],
        config: ReportConfig
    ) -> str:
        """Build report from data."""
        html = f"""
        <html>
        <head>
            <meta charset="UTF-8">
            <title>{config.title}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; color: #333; }}
                h1 {{ color: #2196F3; border-bottom: 2px solid #2196F3; }}
                .summary {{ background-color: #f0f0f0; padding: 15px; border-radius: 5px; }}
                .section {{ margin: 20px 0; }}
                table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
                th {{ background-color: #2196F3; color: white; }}
                tr:nth-child(even) {{ background-color: #f9f9f9; }}
            </style>
        </head>
        <body>
        <h1>{config.title}</h1>
        <div class="summary">
            <p><strong>Period:</strong> {config.start_date.strftime('%Y-%m-%d')} to {config.end_date.strftime('%Y-%m-%d')}</p>
            <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        """
        
        # Add summary section
        if config.include_summary and 'summary' in data:
            html += "<div class='section'>"
            html += "<h2>Summary</h2>"
            summary = data['summary']
            html += f"<p>Total Expenses: ${summary.get('total', 0):.2f}</p>"
            html += f"<p>Transaction Count: {summary.get('count', 0)}</p>"
            html += f"<p>Average Transaction: ${summary.get('average', 0):.2f}</p>"
            html += "</div>"
        
        # Add details section
        if 'details' in data:
            html += "<div class='section'>"
            html += "<h2>Expense Details</h2>"
            html += self._dataframe_to_html(data['details'])
            html += "</div>"
        
        html += "</body></html>"
        return html
    
    def _dataframe_to_html(self, df: pd.DataFrame) -> str:
        """Convert DataFrame to HTML table."""
        return df.to_html(index=False, classes='details-table')


class ReportGenerator:
    """Generate reports from expense data."""
    
    def __init__(self, templates: Optional[Dict[str, ReportTemplate]] = None):
        """
        Initialize report generator.
        
        Args:
            templates: Dictionary of available templates
        """
        self.templates = templates or {
            'default': DefaultReportTemplate()
        }
        self.export_engine = ExportEngine()
    
    def generate_report(
        self,
        data: Dict[str, Any],
        config: ReportConfig
    ) -> Optional[str]:
        """
        Generate report.
        
        Args:
            data: Report data
            config: Report configuration
            
        Returns:
            Generated report content or None
        """
        try:
            template = self.templates.get(config.template, self.templates['default'])
            
            if isinstance(template, DefaultReportTemplate):
                report_html = template.build_from_data(data, config)
            else:
                report_html = template.render()
            
            return report_html
        except Exception as e:
            logging.error(f"Report generation error: {e}")
            return None
    
    def save_report(
        self,
        data: Dict[str, Any],
        config: ReportConfig,
        filepath: str
    ) -> bool:
        """
        Save report to file.
        
        Args:
            data: Report data
            config: Report configuration
            filepath: Output file path
            
        Returns:
            True if successful
        """
        try:
            report_html = self.generate_report(data, config)
            if not report_html:
                return False
            
            if config.format == ExportFormat.HTML:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(report_html)
                logging.info(f"Report saved: {filepath}")
                return True
            elif config.format == ExportFormat.PDF:
                return self._save_as_pdf(report_html, filepath)
            else:
                return False
        except Exception as e:
            logging.error(f"Report save error: {e}")
            return False
    
    def _save_as_pdf(self, html_content: str, filepath: str) -> bool:
        """Save HTML report as PDF."""
        try:
            import pdfkit
            pdfkit.from_string(html_content, filepath)
            logging.info(f"PDF report saved: {filepath}")
            return True
        except ImportError:
            logging.warning("pdfkit not available")
            return False
        except Exception as e:
            logging.error(f"PDF conversion error: {e}")
            return False


class ScheduledExport:
    """Scheduled export configuration."""
    
    def __init__(
        self,
        name: str,
        format: ExportFormat,
        schedule: str = 'monthly',
        output_dir: str = './'
    ):
        """
        Initialize scheduled export.
        
        Args:
            name: Export name
            format: Export format
            schedule: Schedule type (daily, weekly, monthly)
            output_dir: Output directory
        """
        self.name = name
        self.format = format
        self.schedule = schedule
        self.output_dir = output_dir
        self.last_export: Optional[datetime] = None
        self.enabled = True
    
    def should_export(self) -> bool:
        """Check if export should run."""
        if not self.enabled:
            return False
        
        now = datetime.now()
        
        if self.last_export is None:
            return True
        
        if self.schedule == 'daily':
            return (now - self.last_export).days >= 1
        elif self.schedule == 'weekly':
            return (now - self.last_export).days >= 7
        elif self.schedule == 'monthly':
            return (now - self.last_export).days >= 30
        
        return False
    
    def get_output_path(self) -> str:
        """Generate output file path."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"{self.output_dir}/{self.name}_{timestamp}.{self.format.value}"


class ExportScheduler:
    """Manage scheduled exports."""
    
    def __init__(self):
        """Initialize export scheduler."""
        self.exports: Dict[str, ScheduledExport] = {}
    
    def add_export(self, export: ScheduledExport) -> None:
        """Add scheduled export."""
        self.exports[export.name] = export
        logging.info(f"Export scheduled: {export.name}")
    
    def remove_export(self, name: str) -> None:
        """Remove scheduled export."""
        if name in self.exports:
            del self.exports[name]
            logging.info(f"Export removed: {name}")
    
    def get_pending_exports(self) -> List[ScheduledExport]:
        """Get exports that should run."""
        return [exp for exp in self.exports.values() if exp.should_export()]
    
    def execute_export(
        self,
        export: ScheduledExport,
        data: pd.DataFrame
    ) -> bool:
        """
        Execute scheduled export.
        
        Args:
            export: Export to execute
            data: Data to export
            
        Returns:
            True if successful
        """
        try:
            engine = ExportEngine()
            output_path = export.get_output_path()
            
            result = engine.export(data, output_path, export.format)
            if result:
                export.last_export = datetime.now()
                logging.info(f"Scheduled export executed: {export.name}")
            
            return result
        except Exception as e:
            logging.error(f"Scheduled export error: {e}")
            return False


class ExportUI(ttk.Frame):
    """UI for export operations."""
    
    def __init__(self, parent: tk.Widget, on_export: Optional[Callable] = None):
        """
        Initialize export UI.
        
        Args:
            parent: Parent widget
            on_export: Callback for export completion
        """
        super().__init__(parent)
        self.on_export = on_export
        self.export_engine = ExportEngine()
        self._create_widgets()
    
    def _create_widgets(self) -> None:
        """Create UI widgets."""
        # Format selection
        format_frame = ttk.LabelFrame(self, text="Export Format")
        format_frame.pack(fill='x', padx=5, pady=5)
        
        self.format_var = tk.StringVar(value='csv')
        for fmt in ExportFormat:
            ttk.Radiobutton(
                format_frame,
                text=fmt.value.upper(),
                variable=self.format_var,
                value=fmt.value
            ).pack(side='left', padx=5)
        
        # Options
        options_frame = ttk.LabelFrame(self, text="Options")
        options_frame.pack(fill='x', padx=5, pady=5)
        
        self.charts_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            options_frame,
            text="Include Charts",
            variable=self.charts_var
        ).pack(anchor='w', padx=5)
        
        self.summary_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Include Summary",
            variable=self.summary_var
        ).pack(anchor='w', padx=5)
        
        # Buttons
        button_frame = ttk.Frame(self)
        button_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Button(
            button_frame,
            text="Export",
            command=self._on_export_click
        ).pack(side='left', padx=5)
        
        ttk.Button(
            button_frame,
            text="Cancel",
            command=self._on_cancel
        ).pack(side='left', padx=5)
    
    def _on_export_click(self) -> None:
        """Handle export button click."""
        format_str = self.format_var.get()
        format_enum = ExportFormat[format_str.upper()]
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=f".{format_enum.value}",
            filetypes=[(f"{format_enum.value.upper()} files", f"*.{format_enum.value}")]
        )
        
        if filepath and self.on_export:
            self.on_export(filepath, format_enum)
    
    def _on_cancel(self) -> None:
        """Handle cancel button click."""
        self.destroy()


# PHASE 2.4 ENHANCEMENTS
# =====================


class EmailDeliveryConfig:
    """Configuration for email delivery."""
    
    def __init__(self, smtp_server: str = 'smtp.gmail.com', smtp_port: int = 587):
        """
        Initialize email config.
        
        Args:
            smtp_server: SMTP server address
            smtp_port: SMTP server port
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.sender_email: Optional[str] = None
        self.sender_password: Optional[str] = None
        self.recipient_emails: List[str] = []
    
    def set_credentials(self, email: str, password: str) -> None:
        """Set sender credentials."""
        self.sender_email = email
        self.sender_password = password
    
    def add_recipient(self, email: str) -> None:
        """Add recipient email."""
        if email not in self.recipient_emails:
            self.recipient_emails.append(email)
    
    def remove_recipient(self, email: str) -> None:
        """Remove recipient email."""
        if email in self.recipient_emails:
            self.recipient_emails.remove(email)


class EmailDeliveryService:
    """Service for sending reports via email."""
    
    def __init__(self, config: EmailDeliveryConfig):
        """
        Initialize email service.
        
        Args:
            config: Email configuration
        """
        self.config = config
    
    def send_report(self, subject: str, body: str, attachments: Dict[str, bytes]) -> bool:
        """
        Send report via email.
        
        Args:
            subject: Email subject
            body: Email body
            attachments: Dict of filename -> file content
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.config.sender_email or not self.config.sender_password:
                logging.error("Email credentials not configured")
                return False
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.config.sender_email
            msg['To'] = ', '.join(self.config.recipient_emails)
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'html'))
            
            # Add attachments
            for filename, content in attachments.items():
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(content)
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f'attachment; filename= {filename}')
                msg.attach(part)
            
            # Send email
            with smtplib.SMTP(self.config.smtp_server, self.config.smtp_port) as server:
                server.starttls()
                server.login(self.config.sender_email, self.config.sender_password)
                server.send_message(msg)
            
            logging.info(f"Report sent to {self.config.recipient_emails}")
            return True
        
        except Exception as e:
            logging.error(f"Email delivery failed: {e}")
            return False


class CloudStorageProvider(ABC):
    """Abstract base for cloud storage providers."""
    
    @abstractmethod
    def upload(self, filename: str, content: bytes) -> bool:
        """Upload file to cloud storage."""
        pass
    
    @abstractmethod
    def download(self, filename: str) -> Optional[bytes]:
        """Download file from cloud storage."""
        pass
    
    @abstractmethod
    def list_files(self) -> List[str]:
        """List files in cloud storage."""
        pass


class LocalCloudStorage(CloudStorageProvider):
    """Local file system storage implementation."""
    
    def __init__(self, local_path: str):
        """
        Initialize local storage.
        
        Args:
            local_path: Path to local storage directory
        """
        self.local_path = local_path
    
    def upload(self, filename: str, content: bytes) -> bool:
        """Upload file to local storage."""
        try:
            import os
            os.makedirs(self.local_path, exist_ok=True)
            filepath = os.path.join(self.local_path, filename)
            with open(filepath, 'wb') as f:
                f.write(content)
            return True
        except Exception as e:
            logging.error(f"Local upload failed: {e}")
            return False
    
    def download(self, filename: str) -> Optional[bytes]:
        """Download file from local storage."""
        try:
            import os
            filepath = os.path.join(self.local_path, filename)
            if os.path.exists(filepath):
                with open(filepath, 'rb') as f:
                    return f.read()
            return None
        except Exception as e:
            logging.error(f"Local download failed: {e}")
            return None
    
    def list_files(self) -> List[str]:
        """List files in local storage."""
        try:
            import os
            if os.path.exists(self.local_path):
                return os.listdir(self.local_path)
            return []
        except Exception as e:
            logging.error(f"Local list failed: {e}")
            return []


class BatchExportManager:
    """Manage batch export operations."""
    
    def __init__(self, exporter: Any):
        """
        Initialize batch export manager.
        
        Args:
            exporter: Export engine instance
        """
        self.exporter = exporter
        self.batch_queue: List[Dict[str, Any]] = []
        self.export_history: List[Dict[str, Any]] = []
    
    def add_batch_export(self, name: str, config: Dict[str, Any]) -> None:
        """
        Add export to batch queue.
        
        Args:
            name: Name for this export
            config: Export configuration
        """
        self.batch_queue.append({
            'name': name,
            'config': config,
            'timestamp': datetime.now(),
            'status': 'queued'
        })
    
    def execute_batch(self, callback: Optional[Callable] = None) -> List[Dict[str, Any]]:
        """
        Execute all queued exports.
        
        Args:
            callback: Optional callback for progress updates
            
        Returns:
            List of export results
        """
        results = []
        
        for i, export_job in enumerate(self.batch_queue):
            try:
                export_job['status'] = 'processing'
                if callback:
                    callback(f"Processing {i+1}/{len(self.batch_queue)}: {export_job['name']}")
                
                # Execute export
                result = self.exporter.export(
                    self.exporter.data,
                    **export_job['config']
                )
                
                export_job['status'] = 'completed'
                export_job['result'] = result
            except Exception as e:
                export_job['status'] = 'failed'
                export_job['error'] = str(e)
                logging.error(f"Batch export failed for {export_job['name']}: {e}")
            
            results.append(export_job)
        
        self.export_history.extend(results)
        self.batch_queue.clear()
        return results
    
    def get_history(self) -> List[Dict[str, Any]]:
        """Get export history."""
        return self.export_history


class ExportHistoryTracker:
    """Track export operations."""
    
    def __init__(self, max_history: int = 100):
        """
        Initialize history tracker.
        
        Args:
            max_history: Maximum history records to keep
        """
        self.history: List[Dict[str, Any]] = []
        self.max_history = max_history
    
    def record_export(self, filename: str, format: str, size: int,
                     duration: float, success: bool = True) -> None:
        """
        Record an export operation.
        
        Args:
            filename: Exported filename
            format: Export format
            size: File size in bytes
            duration: Export duration in seconds
            success: Whether export was successful
        """
        record = {
            'timestamp': datetime.now(),
            'filename': filename,
            'format': format,
            'size': size,
            'duration': duration,
            'success': success
        }
        
        self.history.append(record)
        
        # Keep history size under control
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get export statistics."""
        if not self.history:
            return {}
        
        successful = [r for r in self.history if r['success']]
        total_size = sum(r['size'] for r in successful)
        avg_duration = sum(r['duration'] for r in successful) / len(successful) if successful else 0
        
        return {
            'total_exports': len(self.history),
            'successful_exports': len(successful),
            'failed_exports': len(self.history) - len(successful),
            'total_size_mb': total_size / (1024 * 1024),
            'average_duration': avg_duration
        }


class AdvancedReportTemplate:
    """Advanced report template with custom sections."""
    
    def __init__(self, name: str):
        """
        Initialize advanced template.
        
        Args:
            name: Template name
        """
        self.name = name
        self.sections: List[Dict[str, Any]] = []
    
    def add_section(self, title: str, content_type: str, data: Any) -> None:
        """
        Add section to template.
        
        Args:
            title: Section title
            content_type: Type of content (text, table, chart)
            data: Section data
        """
        self.sections.append({
            'title': title,
            'type': content_type,
            'data': data
        })
    
    def render_html(self) -> str:
        """Render template as HTML."""
        html = f"<h1>{self.name}</h1>"
        
        for section in self.sections:
            html += f"<h2>{section['title']}</h2>"
            
            if section['type'] == 'text':
                html += f"<p>{section['data']}</p>"
            elif section['type'] == 'table':
                html += self._render_table(section['data'])
            elif section['type'] == 'chart':
                html += f"<p>[Chart: {section['data']}]</p>"
        
        return html
    
    @staticmethod
    def _render_table(data: List[List[str]]) -> str:
        """Render data as HTML table."""
        html = "<table border='1'>"
        for row in data:
            html += "<tr>"
            for cell in row:
                html += f"<td>{cell}</td>"
            html += "</tr>"
        html += "</table>"
        return html


class EncryptedExportService:
    """Service for encrypted export."""
    
    def __init__(self):
        """Initialize encrypted export service."""
        pass
    
    def encrypt_export(self, content: bytes, password: str) -> bytes:
        """
        Encrypt export content.
        
        Args:
            content: Content to encrypt
            password: Encryption password
            
        Returns:
            Encrypted content
        """
        try:
            import base64
            import hashlib
            
            # Simple encryption: XOR with password hash
            key = hashlib.sha256(password.encode()).digest()
            encrypted = bytes(a ^ b for a, b in zip(content, key * (len(content) // len(key) + 1)))
            
            return base64.b64encode(encrypted)
        except Exception as e:
            logging.error(f"Encryption failed: {e}")
            return content


class EnhancedExportUI(ttk.Frame):
    """Enhanced export UI with advanced features."""
    
    def __init__(self, parent: tk.Widget, on_export: Optional[Callable] = None):
        """
        Initialize enhanced export UI.
        
        Args:
            parent: Parent widget
            on_export: Export callback
        """
        super().__init__(parent)
        self.on_export = on_export
        self.email_config = EmailDeliveryConfig()
        self.cloud_storage: Optional[CloudStorageProvider] = None
        self._create_widgets()
    
    def _create_widgets(self) -> None:
        """Create enhanced UI widgets."""
        # Basic export options (existing)
        basic_frame = ttk.LabelFrame(self, text="Basic Options")
        basic_frame.pack(fill='x', padx=5, pady=5)
        
        self.format_var = tk.StringVar(value='csv')
        ttk.Label(basic_frame, text="Format:").pack(side='left', padx=5)
        for fmt in ExportFormat:
            ttk.Radiobutton(
                basic_frame,
                text=fmt.value.upper(),
                variable=self.format_var,
                value=fmt.value
            ).pack(side='left', padx=5)
        
        # Email delivery options
        email_frame = ttk.LabelFrame(self, text="Email Delivery")
        email_frame.pack(fill='x', padx=5, pady=5)
        
        self.email_enabled = tk.BooleanVar()
        ttk.Checkbutton(
            email_frame,
            text="Send via Email",
            variable=self.email_enabled
        ).pack(anchor='w', padx=5)
        
        ttk.Label(email_frame, text="Recipients (comma-separated):").pack(side='left', padx=5)
        self.recipients_var = tk.StringVar()
        ttk.Entry(email_frame, textvariable=self.recipients_var, width=40).pack(side='left', padx=5)
        
        # Cloud storage options
        cloud_frame = ttk.LabelFrame(self, text="Cloud Storage")
        cloud_frame.pack(fill='x', padx=5, pady=5)
        
        self.cloud_enabled = tk.BooleanVar()
        ttk.Checkbutton(
            cloud_frame,
            text="Save to Cloud Storage",
            variable=self.cloud_enabled
        ).pack(anchor='w', padx=5)
        
        ttk.Label(cloud_frame, text="Provider:").pack(side='left', padx=5)
        self.provider_var = tk.StringVar(value='local')
        ttk.Combobox(
            cloud_frame,
            textvariable=self.provider_var,
            values=['local', 'aws', 'google', 'dropbox'],
            width=15,
            state='readonly'
        ).pack(side='left', padx=5)
        
        # Encryption options
        encrypt_frame = ttk.LabelFrame(self, text="Security")
        encrypt_frame.pack(fill='x', padx=5, pady=5)
        
        self.encrypt_enabled = tk.BooleanVar()
        ttk.Checkbutton(
            encrypt_frame,
            text="Encrypt Export",
            variable=self.encrypt_enabled
        ).pack(anchor='w', padx=5)
        
        ttk.Label(encrypt_frame, text="Password:").pack(side='left', padx=5)
        self.password_var = tk.StringVar()
        ttk.Entry(encrypt_frame, textvariable=self.password_var, show='*', width=20).pack(side='left', padx=5)
        
        # Buttons
        button_frame = ttk.Frame(self)
        button_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Button(
            button_frame,
            text="Export",
            command=self._on_export
        ).pack(side='left', padx=5)
        
        ttk.Button(
            button_frame,
            text="Batch Export",
            command=self._on_batch_export
        ).pack(side='left', padx=5)
    
    def _on_export(self) -> None:
        """Handle export button."""
        if self.on_export:
            options = {
                'format': self.format_var.get(),
                'email_enabled': self.email_enabled.get(),
                'recipients': [e.strip() for e in self.recipients_var.get().split(',')],
                'cloud_enabled': self.cloud_enabled.get(),
                'cloud_provider': self.provider_var.get(),
                'encrypt_enabled': self.encrypt_enabled.get(),
                'password': self.password_var.get()
            }
            self.on_export(options)
    
    def _on_batch_export(self) -> None:
        """Handle batch export button."""
        messagebox.showinfo("Batch Export", "Batch export dialog would open here")


class ReportUI(ttk.Frame):
    """UI for report generation."""
    
    def __init__(self, parent: tk.Widget, on_generate: Optional[Callable] = None):
        """
        Initialize report UI.
        
        Args:
            parent: Parent widget
            on_generate: Callback for report generation
        """
        super().__init__(parent)
        self.on_generate = on_generate
        self._create_widgets()
    
    def _create_widgets(self) -> None:
        """Create UI widgets."""
        # Report type selection
        type_frame = ttk.LabelFrame(self, text="Report Type")
        type_frame.pack(fill='x', padx=5, pady=5)
        
        self.type_var = tk.StringVar(value='monthly')
        for report_type in ReportType:
            ttk.Radiobutton(
                type_frame,
                text=report_type.value.replace('_', ' ').title(),
                variable=self.type_var,
                value=report_type.value
            ).pack(anchor='w', padx=5)
        
        # Date range
        date_frame = ttk.LabelFrame(self, text="Date Range")
        date_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(date_frame, text="Start Date:").pack(side='left', padx=5)
        self.start_date_var = tk.StringVar()
        ttk.Entry(date_frame, textvariable=self.start_date_var, width=15).pack(side='left', padx=5)
        
        ttk.Label(date_frame, text="End Date:").pack(side='left', padx=5)
        self.end_date_var = tk.StringVar()
        ttk.Entry(date_frame, textvariable=self.end_date_var, width=15).pack(side='left', padx=5)
        
        # Options
        options_frame = ttk.LabelFrame(self, text="Options")
        options_frame.pack(fill='x', padx=5, pady=5)
        
        self.charts_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Include Charts",
            variable=self.charts_var
        ).pack(anchor='w', padx=5)
        
        # Buttons
        button_frame = ttk.Frame(self)
        button_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Button(
            button_frame,
            text="Generate",
            command=self._on_generate_click
        ).pack(side='left', padx=5)
        
        ttk.Button(
            button_frame,
            text="Cancel",
            command=self._on_cancel
        ).pack(side='left', padx=5)
    
    def _on_generate_click(self) -> None:
        """Handle generate button click."""
        if self.on_generate:
            self.on_generate(
                report_type=self.type_var.get(),
                include_charts=self.charts_var.get()
            )
    
    def _on_cancel(self) -> None:
        """Handle cancel button click."""
        self.destroy()
