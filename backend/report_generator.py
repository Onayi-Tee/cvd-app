"""
Clinical PDF Report Generator
Generates comprehensive clinical reports with patient info, predictions, and SHAP visualizations
"""

import io
import base64
from datetime import datetime
from typing import Optional, Dict, List, Any
from pathlib import Path

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, black, white, grey, lightgrey
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak,
    KeepTogether, Preformatted
)
from reportlab.lib import colors
from reportlab.pdfgen import canvas
import logging

logger = logging.getLogger(__name__)


class ClinicalReportGenerator:
    """Generate professional clinical PDF reports"""
    
    # Color scheme
    CLINICAL_BLUE = HexColor('#003366')
    CLINICAL_EMERALD = HexColor('#006B54')
    RISK_CRITICAL = HexColor('#DC2626')
    RISK_HIGH = HexColor('#EA580C')
    RISK_MEDIUM = HexColor('#EAB308')
    RISK_LOW = HexColor('#16A34A')
    
    def __init__(self, page_size=letter):
        self.page_size = page_size
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Define custom paragraph styles"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=self.CLINICAL_BLUE,
            spaceAfter=30,
            alignment=1  # Center
        ))
        
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=14,
            textColor=white,
            backColor=self.CLINICAL_BLUE,
            spaceAfter=12,
            spaceBefore=12,
            leftIndent=10,
            rightIndent=10,
            textTransform='uppercase'
        ))
        
        self.styles.add(ParagraphStyle(
            name='SubsectionHeader',
            parent=self.styles['Heading3'],
            fontSize=12,
            textColor=self.CLINICAL_BLUE,
            spaceAfter=8,
            spaceBefore=8
        ))
        
        self.styles.add(ParagraphStyle(
            name='BodyText',
            parent=self.styles['BodyText'],
            fontSize=10,
            leading=14,
            alignment=4  # Justify
        ))
        
        self.styles.add(ParagraphStyle(
            name='ClinicalWarning',
            parent=self.styles['BodyText'],
            fontSize=9,
            textColor=self.RISK_CRITICAL,
            alignment=4,
            fontName='Helvetica-Bold'
        ))
    
    def _get_risk_color(self, risk_level: str) -> HexColor:
        """Get color for risk level"""
        if risk_level == 'Critical':
            return self.RISK_CRITICAL
        elif risk_level == 'High':
            return self.RISK_HIGH
        elif risk_level == 'Medium':
            return self.RISK_MEDIUM
        else:
            return self.RISK_LOW
    
    def _build_header_table(self, patient: Dict[str, Any]) -> Table:
        """Build patient information header table"""
        header_data = [
            ['Patient Code', patient.get('patient_code', 'N/A')],
            ['Full Name', patient.get('name', 'N/A')],
            ['Date of Birth', patient.get('date_of_birth', 'N/A')],
            ['Age', f"{patient.get('age', 'N/A')} years"],
            ['Gender', patient.get('gender', 'N/A')],
            ['MRN', patient.get('mrn', 'N/A')],
        ]
        
        table = Table(header_data, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ]))
        return table
    
    def _build_risk_assessment_table(self, prediction: Dict[str, Any]) -> List:
        """Build risk assessment section"""
        elements = []
        
        # Risk scores table
        risk_color = self._get_risk_color(prediction.get('overall_risk_level', 'Unknown'))
        
        risk_data = [
            ['METRIC', 'VALUE', 'INTERPRETATION'],
            ['Overall Risk Score', 
             f"{(prediction.get('overall_risk_score', 0) * 100):.1f}%",
             prediction.get('overall_risk_level', 'Unknown')],
            ['Confidence', 
             f"{(prediction.get('confidence', 0) * 100):.1f}%",
             'Model Confidence'],
            ['Heart Failure Risk',
             f"{(prediction.get('hf_probability', 0) * 100):.1f}%",
             'HF Probability'],
            ['IHD Risk',
             f"{(prediction.get('ihd_probability', 0) * 100):.1f}%",
             'IHD Probability'],
        ]
        
        table = Table(risk_data, colWidths=[2*inch, 2*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.CLINICAL_BLUE),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            # Highlight risk row
            ('BACKGROUND', (0, 1), (-1, 1), HexColor('#f0f0f0')),
            ('TEXTCOLOR', (2, 1), (2, 1), risk_color),
            ('FONTNAME', (2, 1), (2, 1), 'Helvetica-Bold'),
        ]))
        
        elements.append(table)
        return elements
    
    def _build_shap_explanation_table(self, shap_values: List[Dict]) -> Table:
        """Build SHAP feature importance table"""
        if not shap_values:
            return None
        
        shap_data = [['FEATURE', 'IMPACT', 'DIRECTION', 'MAGNITUDE']]
        
        for i, shap_val in enumerate(shap_values[:10]):  # Top 10
            feature = shap_val.get('feature', 'Unknown')
            impact = float(shap_val.get('impact', 0))
            direction = shap_val.get('direction', 'unknown')
            abs_impact = float(shap_val.get('absImpact', 0))
            
            direction_symbol = '↑ Increases' if impact > 0 else '↓ Decreases'
            magnitude = f"{abs_impact:.4f}"
            
            shap_data.append([
                feature,
                f"{impact:+.4f}",
                direction_symbol,
                magnitude
            ])
        
        table = Table(shap_data, colWidths=[2*inch, 1.5*inch, 1.5*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.CLINICAL_BLUE),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, lightgrey]),
        ]))
        return table
    
    def generate_report(
        self,
        patient: Dict[str, Any],
        prediction: Dict[str, Any],
        clinician: Optional[Dict[str, Any]] = None,
        output_path: Optional[str] = None,
        include_shap_image: bool = True
    ) -> bytes:
        """
        Generate clinical report PDF
        
        Args:
            patient: Patient information dict
            prediction: Prediction results dict
            clinician: Clinician info dict (optional)
            output_path: Path to save PDF (optional)
            include_shap_image: Whether to include SHAP visualization image
            
        Returns:
            PDF bytes (can be returned to frontend)
        """
        
        # Create PDF buffer
        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            pdf_buffer,
            pagesize=self.page_size,
            rightMargin=0.5*inch,
            leftMargin=0.5*inch,
            topMargin=0.5*inch,
            bottomMargin=0.5*inch
        )
        
        elements = []
        
        # ==================== Header ====================
        
        title = Paragraph("CVD RISK PREDICTION REPORT", self.styles['CustomTitle'])
        elements.append(title)
        elements.append(Spacer(1, 0.2*inch))
        
        # Patient Header
        elements.append(Paragraph("Patient Information", self.styles['SectionHeader']))
        elements.append(self._build_header_table(patient))
        elements.append(Spacer(1, 0.2*inch))
        
        # ==================== Clinician Info ====================
        
        if clinician:
            elements.append(Paragraph("Clinician Information", self.styles['SectionHeader']))
            clinician_data = [
                ['Name', clinician.get('name', 'N/A')],
                ['Role', clinician.get('role', 'N/A')],
                ['Timestamp', clinician.get('timestamp', 'N/A')],
            ]
            clinician_table = Table(clinician_data, colWidths=[2*inch, 4*inch])
            clinician_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, -1), black),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ]))
            elements.append(clinician_table)
            elements.append(Spacer(1, 0.2*inch))
        
        # ==================== Risk Assessment ====================
        
        elements.append(Paragraph("Risk Assessment", self.styles['SectionHeader']))
        risk_tables = self._build_risk_assessment_table(prediction)
        elements.extend(risk_tables)
        elements.append(Spacer(1, 0.2*inch))
        
        # ==================== Clinical Explanation ====================
        
        elements.append(Paragraph("Clinical Summary", self.styles['SectionHeader']))
        explanation = prediction.get('explanation', 'No explanation available')
        elements.append(Paragraph(explanation, self.styles['BodyText']))
        elements.append(Spacer(1, 0.2*inch))
        
        # ==================== SHAP Explainability ====================
        
        if prediction.get('shap_values'):
            elements.append(Paragraph("Feature Importance Analysis (SHAP)", self.styles['SectionHeader']))
            shap_table = self._build_shap_explanation_table(prediction.get('shap_values', []))
            if shap_table:
                elements.append(shap_table)
            elements.append(Spacer(1, 0.1*inch))
        
        # SHAP Image
        if include_shap_image and prediction.get('shap_summary_plot_base64'):
            try:
                # Decode base64 image
                image_data = base64.b64decode(prediction['shap_summary_plot_base64'])
                image_buffer = io.BytesIO(image_data)
                
                # Add SHAP chart
                elements.append(Paragraph("SHAP Summary Plot", self.styles['SubsectionHeader']))
                shap_image = Image(image_buffer, width=6*inch, height=3.6*inch)
                elements.append(shap_image)
                elements.append(Spacer(1, 0.1*inch))
            except Exception as e:
                logger.warning(f"Could not include SHAP image in PDF: {e}")
        
        # ==================== Model Information ====================
        
        elements.append(PageBreak())
        elements.append(Paragraph("Model Information", self.styles['SectionHeader']))
        
        model_data = [
            ['Model', prediction.get('model_name', 'BEHRT')],
            ['Prediction ID', prediction.get('prediction_id', 'N/A')],
            ['Timestamp', prediction.get('timestamp', 'N/A')],
            ['Confidence', f"{(prediction.get('confidence', 0) * 100):.1f}%"],
        ]
        
        model_table = Table(model_data, colWidths=[2*inch, 4*inch])
        model_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), black),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ]))
        elements.append(model_table)
        elements.append(Spacer(1, 0.2*inch))
        
        # ==================== Clinical Disclaimer ====================
        
        disclaimer = Paragraph(
            "<b>CLINICAL DISCLAIMER:</b> This report is for clinical support only and should be "
            "reviewed by qualified healthcare professionals. The B-EHRT model provides probabilistic "
            "risk assessment based on available clinical data. Individual medical evaluation and "
            "clinical judgment are essential for patient care decisions.",
            self.styles['ClinicalWarning']
        )
        elements.append(disclaimer)
        elements.append(Spacer(1, 0.1*inch))
        
        # ==================== Build PDF ====================
        
        try:
            doc.build(elements)
            pdf_bytes = pdf_buffer.getvalue()
            
            # Save to file if path provided
            if output_path:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, 'wb') as f:
                    f.write(pdf_bytes)
                logger.info(f"PDF report saved to {output_path}")
            
            return pdf_bytes
            
        except Exception as e:
            logger.error(f"Error generating PDF: {e}")
            raise


def generate_clinical_report_base64(
    patient: Dict[str, Any],
    prediction: Dict[str, Any],
    clinician: Optional[Dict[str, Any]] = None
) -> str:
    """
    Generate PDF report and return as base64 string
    
    Args:
        patient: Patient information
        prediction: Prediction results
        clinician: Clinician information (optional)
        
    Returns:
        Base64 encoded PDF string
    """
    generator = ClinicalReportGenerator()
    pdf_bytes = generator.generate_report(patient, prediction, clinician)
    return base64.b64encode(pdf_bytes).decode('utf-8')
