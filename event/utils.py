import os
import qrcode
from io import BytesIO
from django.core.files.base import ContentFile
from reportlab.lib.pagesizes import letter, landscape
from reportlab.pdfgen import canvas
from django.utils import timezone
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch

def generate_ticket_qr(ticket):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(str(ticket.uuid))
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    filename = f"qr_{ticket.ticket_number}.png"
    ticket.qr_code.save(filename, ContentFile(buffer.getvalue()), save=False)

def generate_ticket_pdf(ticket):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'TicketTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        textColor=colors.HexColor('#0F172A'),
        spaceAfter=15
    )
    
    text_bold = ParagraphStyle(
        'TextBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=4
    )
    
    text_normal = ParagraphStyle(
        'TextNormal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=4
    )

    story = []
    
    # Header Banner
    if ticket.event.banner:
        try:
            banner_path = ticket.event.banner.path
            banner_img = Image(banner_path, width=7*inch, height=2*inch)
            story.append(banner_img)
            story.append(Spacer(1, 15))
        except Exception:
            pass
            
    # Title
    story.append(Paragraph(ticket.event.name, title_style))
    story.append(Spacer(1, 10))
    
    # Ticket info grid
    # Left: Details, Right: QR Code
    details_data = [
        [Paragraph("Attendee Name:", text_normal), Paragraph(ticket.member.name, text_bold)],
        [Paragraph("Reg Number:", text_normal), Paragraph(ticket.member.registration_number or "N/A", text_bold)],
        [Paragraph("Ticket ID:", text_normal), Paragraph(ticket.ticket_number, text_bold)],
        [Paragraph("Venue:", text_normal), Paragraph(ticket.event.venue.name if ticket.event.venue else "TBD", text_bold)],
        [Paragraph("Date:", text_normal), Paragraph(f"{ticket.event.start_date} to {ticket.event.end_date}", text_bold)],
        [Paragraph("Time:", text_normal), Paragraph(f"{ticket.event.start_time} - {ticket.event.end_time}", text_bold)],
    ]
    
    details_table = Table(details_data, colWidths=[1.5*inch, 2.5*inch])
    details_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
    ]))
    
    # QR Image
    qr_img = None
    if ticket.qr_code:
        try:
            qr_path = ticket.qr_code.path
            qr_img = Image(qr_path, width=2*inch, height=2*inch)
        except Exception:
            pass
            
    # layout table
    if qr_img:
        layout_data = [[details_table, qr_img]]
        layout_table = Table(layout_data, colWidths=[4*inch, 3*inch])
    else:
        layout_data = [[details_table]]
        layout_table = Table(layout_data, colWidths=[7*inch])
        
    layout_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (1,0), (1,0), 'RIGHT'),
    ]))
    
    story.append(layout_table)
    story.append(Spacer(1, 30))
    
    # Divider line
    story.append(Table([[""]], colWidths=[7*inch], rowHeights=[1], style=[
        ('LINEBELOW', (0,0), (-1,-1), 1, colors.HexColor('#E2E8F0')),
    ]))
    story.append(Spacer(1, 15))
    
    # Organizer / Instructions
    story.append(Paragraph("Instructions:", text_bold))
    story.append(Paragraph("1. Please present this ticket at the check-in desk for verification.", text_normal))
    story.append(Paragraph("2. The QR Code is unique and can only be scanned once for entry.", text_normal))
    story.append(Paragraph("3. If you have any issues, contact the organizers or support team.", text_normal))
    
    doc.build(story)
    
    filename = f"ticket_{ticket.ticket_number}.pdf"
    ticket.pdf_file.save(filename, ContentFile(buffer.getvalue()), save=False)


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor('#64748B')) # Slate-500
        
        # Positions footer at 36 points from bottom (0.5 inch margin)
        width, height = self._pagesize
        
        # Draw header (top)
        self.setStrokeColor(colors.HexColor('#E2E8F0')) # Slate-200
        self.setLineWidth(0.5)
        self.line(36, height - 36 - 12, width - 36, height - 36 - 12)
        self.drawString(36, height - 36, "EventOS Automated Reporting Console")
        self.drawRightString(width - 36, height - 36, timezone.now().strftime('%d %b %Y'))
        
        # Draw footer (bottom)
        self.line(36, 36 + 12, width - 36, 36 + 12)
        self.drawString(36, 36, "EventOS — Confidential Report")
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(width - 36, 36, page_text)
        
        self.restoreState()


def generate_pdf_report(title, headers, data, col_widths=None, landscape_mode=False, user="System", total_records=0):
    buffer = BytesIO()
    pagesize = landscape(letter) if landscape_mode else letter
    margin = 36 # 0.5 inch
    
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=pagesize, 
        rightMargin=margin, 
        leftMargin=margin, 
        topMargin=margin, 
        bottomMargin=margin + 20 # Leave space for the line/footer
    )
    
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        textColor=colors.HexColor('#0F172A'), # Slate-900
        spaceAfter=8
    )
    
    meta_style = ParagraphStyle(
        'ReportMeta',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        textColor=colors.HexColor('#64748B'), # Slate-500
        spaceAfter=15
    )
    
    header_text_style = ParagraphStyle(
        'HeaderTextStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        textColor=colors.white
    )
    
    cell_text_style = ParagraphStyle(
        'CellTextStyle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#334155') # Slate-700
    )
    
    no_records_style = ParagraphStyle(
        'NoRecordsStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=10,
        textColor=colors.HexColor('#DC2626'), # Red-600
        spaceBefore=30,
        spaceAfter=30,
        alignment=1 # Center
    )
    
    story = []
    
    # Metadata for ReportLab Document Properties
    doc.author = "EventOS System"
    doc.title = title
    doc.subject = f"EventOS Automated Report: {title}"
    doc.keywords = "EventOS, Report, Export"
    
    # Add title
    story.append(Paragraph(title, title_style))
    
    # Add metadata (date generated)
    now_str = timezone.now().strftime('%Y-%m-%d %H:%M:%S UTC')
    story.append(Paragraph(f"Generated on: {now_str} | Generated By: {user} | Total Records: {total_records}", meta_style))
    
    if total_records == 0:
        story.append(Paragraph("No records matched the active search filters.", no_records_style))
    else:
        # Process headers
        p_headers = [Paragraph(h, header_text_style) for h in headers]
        
        # Process data rows
        p_data = []
        p_data.append(p_headers)
        for row in data:
            p_row = [Paragraph(str(cell) if cell is not None else "", cell_text_style) for cell in row]
            p_data.append(p_row)
            
        printable_width = 720 if landscape_mode else 540
        
        if not col_widths:
            num_cols = len(headers)
            col_widths = [printable_width / num_cols] * num_cols
        else:
            total_custom_width = sum(col_widths)
            scale = printable_width / total_custom_width
            col_widths = [w * scale for w in col_widths]
            
        table = Table(p_data, colWidths=col_widths, repeatRows=1)
        
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0F172A')), # Dark slate header
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('LEFTPADDING', (0,0), (-1,-1), 6),
            ('RIGHTPADDING', (0,0), (-1,-1), 6),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')), # Slate-200 grid borders
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
        ]))
        
        story.append(table)
        
    doc.build(story, canvasmaker=NumberedCanvas)
    buffer.seek(0)
    return buffer


def generate_certificate_qr(certificate, host_url=None):
    verification_url = f"{host_url.rstrip('/')}/verify/{certificate.certificate_id}/" if host_url else f"/verify/{certificate.certificate_id}/"
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=3,
    )
    qr.add_data(verification_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#1E293B", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    filename = f"cert_qr_{certificate.certificate_id}.png"
    certificate.qr_code.save(filename, ContentFile(buffer.getvalue()), save=False)


def generate_certificate_pdf(certificate, host_url=None):
    """
    Generates a premium landscape certificate PDF via ReportLab with elegant double borders,
    gold/indigo accents, participant name, event details, signature seal, and verification QR code.
    """
    if not certificate.qr_code:
        generate_certificate_qr(certificate, host_url)

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()

    org_style = ParagraphStyle(
        'CertOrg',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        alignment=1,
        textColor=colors.HexColor('#6366F1'),
        spaceAfter=6
    )

    cert_type_title = ParagraphStyle(
        'CertTypeTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        alignment=1,
        textColor=colors.HexColor('#0F172A'),
        spaceAfter=8
    )

    cert_subtitle = ParagraphStyle(
        'CertSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=11,
        leading=15,
        alignment=1,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=12
    )

    name_style = ParagraphStyle(
        'RecipientName',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=26,
        leading=30,
        alignment=1,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=12
    )

    citation_style = ParagraphStyle(
        'CertCitation',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=11,
        leading=17,
        alignment=1,
        textColor=colors.HexColor('#334155'),
        spaceAfter=18
    )

    footer_meta_style = ParagraphStyle(
        'CertFooterMeta',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#64748B')
    )

    footer_meta_bold = ParagraphStyle(
        'CertFooterMetaBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#1E293B')
    )

    story = []

    story.append(Paragraph("EVENTOS • CAMPUS RECOGNITION PLATFORM", org_style))
    type_display = certificate.get_certificate_type_display().upper()
    story.append(Paragraph(type_display, cert_type_title))
    story.append(Paragraph("THIS CERTIFICATE IS PROUDLY PRESENTED TO", cert_subtitle))

    story.append(Paragraph(certificate.member.name, name_style))

    dept_text = f" ({certificate.member.department})" if certificate.member.department else ""
    event_name = f"<b>{certificate.event.name}</b>"
    event_date = f"{certificate.event.start_date}"
    if certificate.event.start_date != certificate.event.end_date:
        event_date = f"{certificate.event.start_date} to {certificate.event.end_date}"

    if certificate.certificate_type == 'Merit':
        citation = (
            f"in recognition of outstanding achievement and merit in {event_name}{dept_text}, "
            f"conducted on {event_date}."
        )
    elif certificate.certificate_type == 'Organizer':
        citation = (
            f"in sincere appreciation for dedicated coordination and exemplary leadership in organizing {event_name}{dept_text}, "
            f"held on {event_date}."
        )
    else:
        citation = (
            f"for active and successful participation in {event_name}{dept_text}, "
            f"organized by the institution on {event_date}."
        )
    story.append(Paragraph(citation, citation_style))
    story.append(Spacer(1, 10))

    sig_cell = [
        Paragraph("____________________________", footer_meta_bold),
        Spacer(1, 4),
        Paragraph("<b>Faculty Coordinator</b>", footer_meta_bold),
        Paragraph(certificate.event.category.name if certificate.event.category else "Academic Council", footer_meta_style),
        Spacer(1, 6),
        Paragraph(f"Issued on: {certificate.issued_at.strftime('%B %d, %Y')}", footer_meta_style)
    ]

    middle_cell = [
        Paragraph("<b>OFFICIAL SEAL & VERIFICATION</b>", footer_meta_bold),
        Spacer(1, 4),
        Paragraph(f"Certificate ID: <b>{str(certificate.certificate_id)[:16]}...</b>", footer_meta_style),
        Paragraph(f"Event ID: #{certificate.event.id} • Verified Authentic", footer_meta_style),
        Spacer(1, 6),
        Paragraph("Scan QR to verify authenticity online.", footer_meta_style)
    ]

    qr_img = None
    if certificate.qr_code:
        try:
            qr_img = Image(certificate.qr_code.path, width=1.1*inch, height=1.1*inch)
        except Exception:
            pass

    qr_cell = [qr_img] if qr_img else [Paragraph("QR Code", footer_meta_bold)]

    footer_table = Table([[sig_cell, middle_cell, qr_cell]], colWidths=[3.2*inch, 2.7*inch, 1.3*inch])
    footer_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (2,0), (2,0), 'RIGHT'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))

    story.append(footer_table)

    def draw_certificate_border(canvas_obj, doc_obj):
        canvas_obj.saveState()
        canvas_obj.setStrokeColor(colors.HexColor('#CBD5E1'))
        canvas_obj.setLineWidth(4)
        canvas_obj.rect(18, 18, 792 - 36, 612 - 36)
        
        canvas_obj.setStrokeColor(colors.HexColor('#6366F1'))
        canvas_obj.setLineWidth(1)
        canvas_obj.rect(24, 24, 792 - 48, 612 - 48)

        canvas_obj.setFillColor(colors.HexColor('#6366F1'))
        for x, y in [(24, 24), (792-24, 24), (24, 612-24), (792-24, 612-24)]:
            canvas_obj.circle(x, y, 4, fill=1, stroke=0)
        canvas_obj.restoreState()

    doc.build(story, onFirstPage=draw_certificate_border)

    filename = f"cert_{certificate.certificate_id}.pdf"
    certificate.pdf_file.save(filename, ContentFile(buffer.getvalue()), save=False)


def user_can_manage_event(user, event):
    """
    Check if a user has management permissions for a specific event.
    Admins / Superusers have unrestricted management access across all events.
    Organizers have access only if they created the event or are listed as a co-organizer.
    """
    if not user or not getattr(user, 'is_authenticated', False):
        return False
    if getattr(user, 'is_superuser', False):
        return True
    profile = getattr(user, 'profile', None)
    user_role = profile.role if profile else ('organizer' if user.is_staff else 'participant')
    if user_role == 'admin':
        return True
    if event is not None:
        if event.created_by_id == user.id or event.created_by == user:
            return True
        if hasattr(event, 'co_organizers') and event.co_organizers.filter(pk=user.pk).exists():
            return True
        if hasattr(event, 'organizers') and event.organizers.filter(pk=user.pk).exists():
            return True
    return False


