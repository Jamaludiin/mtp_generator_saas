"""
SOW (Scheme of Work) Generator Module

Generates Scheme of Work documents from CIS data.
"""
import io
from typing import Dict, Any, List
from pathlib import Path
from datetime import datetime

from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


class SOWGenerator:
    """
    Generator for Scheme of Work documents.
    """
    
    def __init__(self, llm_service=None):
        self.llm_service = llm_service
    
    def generate_markdown(self, data: Dict[str, Any]) -> str:
        """Generate SOW markdown content."""
        semester = data.get('semester', datetime.now().strftime('%B %Y'))
        
        sections = [
            f"# SCHEME OF WORK\n\n## SEMESTER {semester.upper()}",
            self._course_info_md(data),
            self._synopsis_md(data),
            self._assessment_md(data),
            self._clo_md(data),
            self._references_md(data),
            self._contact_hours_md(data),
            self._weekly_plan_md(data),
            f"---\n\n*Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}*"
        ]
        
        return "\n\n".join(sections)
    
    def _course_info_md(self, data: Dict[str, Any]) -> str:
        return f"""## Course Information

| Field | Details |
|-------|---------|
| **Faculty** | {data.get('faculty', 'FISE')} |
| **Department** | {data.get('department', 'Information Sciences & Computing')} |
| **Course Title** | {data.get('course_name', '')} |
| **Course Code** | {data.get('course_code', '')} |
| **Pre-Requisite** | {data.get('prerequisite', 'None')} |"""
    
    def _synopsis_md(self, data: Dict[str, Any]) -> str:
        return f"""## Synopsis

{data.get('synopsis', '')}"""
    
    def _assessment_md(self, data: Dict[str, Any]) -> str:
        assessments = data.get('assessments', [])
        if not assessments:
            return "## Assessment Methods and Types\n\nTo be provided."
        
        headers = " | ".join([a.get('name', '') for a in assessments])
        weights = " | ".join([a.get('weight', '') for a in assessments])
        separator = " | ".join(['---' for _ in assessments])
        
        return f"""## Assessment Methods and Types

| {headers} |
| {separator} |
| {weights} |"""
    
    def _clo_md(self, data: Dict[str, Any]) -> str:
        clos = data.get('clos', [])
        lines = ["## Course Learning Outcomes", "",
                 "At the end of the course, students will be able to:", ""]
        
        for i, clo in enumerate(clos, 1):
            desc = clo.get('description', '') if isinstance(clo, dict) else str(clo)
            lines.append(f"**CO{i}** {desc}")
            lines.append("")
        
        return "\n".join(lines)
    
    def _references_md(self, data: Dict[str, Any]) -> str:
        refs = data.get('references', {})
        main_ref = refs.get('main', ['To be provided'])[0] if refs.get('main') else 'To be provided'
        add_ref = refs.get('additional', ['To be provided'])[0] if refs.get('additional') else 'To be provided'
        
        return f"""## References

**Main References:**
{main_ref}

**Additional References:**
{add_ref}"""
    
    def _contact_hours_md(self, data: Dict[str, Any]) -> str:
        contact = data.get('contact_hours', {})
        lecture = contact.get('lecture', {})
        labs = contact.get('lab', [])
        if isinstance(labs, dict):
            labs = [labs]
        
        lines = ["## Contact Hours", "",
                 "| Type | Day | Time | Room |",
                 "|------|-----|------|------|"]
        
        if lecture:
            lines.append(f"| Lecture | {lecture.get('day', 'TBD')} | {lecture.get('time', 'TBD')} | {lecture.get('room', 'TBD')} |")
        
        for lab in labs:
            lines.append(f"| Lab | {lab.get('day', 'TBD')} | {lab.get('time', 'TBD')} | {lab.get('room', 'TBD')} |")
        
        return "\n".join(lines)
    
    def _weekly_plan_md(self, data: Dict[str, Any]) -> str:
        weekly_plan = data.get('weekly_plan', [])
        
        lines = ["## Weekly Plan", "",
                 "| Week | Topic / Lecture | CO | Task / Assessment | Reading |",
                 "|------|----------------|-----|-------------------|---------|"]
        
        for week in weekly_plan:
            week_num = week.get('week', '')
            topic = week.get('topic', '')
            subtopics = week.get('subtopics', [])
            clo = week.get('clo', week.get('co', ''))
            task = week.get('task', 'Case study/Lab Practical')
            reading = week.get('reading', 'Slides/lab demo')
            
            topic_text = f"**{topic}**"
            if subtopics:
                topic_text += " • " + " • ".join(subtopics[:3])
            
            lines.append(f"| W{week_num} | {topic_text} | {clo} | {task} | {reading} |")
        
        lines.append("| | **REVISION WEEK** | | | |")
        lines.append("| | **FINAL EXAM WEEK** | | | |")
        
        return "\n".join(lines)
    
    def generate_docx(self, data: Dict[str, Any]) -> bytes:
        """Generate SOW Word document and return as bytes."""
        doc = Document()
        
        # Set margins
        for section in doc.sections:
            section.top_margin = Cm(2.54)
            section.bottom_margin = Cm(2.54)
            section.left_margin = Cm(2.54)
            section.right_margin = Cm(2.54)
        
        # Title
        semester = data.get('semester', datetime.now().strftime('%B %Y'))
        title = doc.add_heading('SCHEME OF WORK', 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        subtitle = doc.add_paragraph(f'SEMESTER {semester.upper()}')
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        subtitle.runs[0].bold = True
        
        doc.add_paragraph()
        
        # Course Info Table
        self._add_course_info_docx(doc, data)
        
        # Synopsis
        doc.add_heading('Synopsis', level=2)
        doc.add_paragraph(data.get('synopsis', ''))
        doc.add_paragraph()
        
        # Assessment Methods
        self._add_assessment_docx(doc, data)
        
        # CLOs
        self._add_clo_docx(doc, data)
        
        # References
        self._add_references_docx(doc, data)
        
        # Contact Hours
        self._add_contact_hours_docx(doc, data)
        
        # Weekly Plan
        self._add_weekly_plan_docx(doc, data)
        
        # Footer
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(f'Generated on {datetime.now().strftime("%Y-%m-%d %H:%M")}')
        run.italic = True
        run.font.size = Pt(10)
        
        # Save to bytes
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        return buffer.getvalue()
    
    def _add_course_info_docx(self, doc: Document, data: Dict[str, Any]):
        table = doc.add_table(rows=5, cols=2)
        table.style = 'Table Grid'
        
        rows_data = [
            ('Faculty', data.get('faculty', 'FISE')),
            ('Department', data.get('department', 'Information Sciences & Computing')),
            ('Course Title', data.get('course_name', '')),
            ('Course Code', data.get('course_code', '')),
            ('Pre-Requisite', data.get('prerequisite', 'None'))
        ]
        
        for i, (label, value) in enumerate(rows_data):
            table.rows[i].cells[0].text = label
            table.rows[i].cells[1].text = str(value)
            table.rows[i].cells[0].paragraphs[0].runs[0].bold = True
        
        self._set_column_widths(table, [1.5, 5.0])
        doc.add_paragraph()
    
    def _add_assessment_docx(self, doc: Document, data: Dict[str, Any]):
        doc.add_heading('Assessment Methods and Types', level=2)
        
        assessments = data.get('assessments', [])
        if not assessments:
            doc.add_paragraph('Assessment information to be provided.')
            return
        
        num_cols = len(assessments)
        table = doc.add_table(rows=2, cols=num_cols)
        table.style = 'Table Grid'
        
        for i, assessment in enumerate(assessments):
            cell = table.rows[0].cells[i]
            cell.text = assessment.get('name', '')
            cell.paragraphs[0].runs[0].bold = True
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            table.rows[1].cells[i].text = assessment.get('weight', '')
            table.rows[1].cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        doc.add_paragraph()
    
    def _add_clo_docx(self, doc: Document, data: Dict[str, Any]):
        doc.add_heading('Course Learning Outcomes', level=2)
        doc.add_paragraph('At the end of the course, students will be able to:')
        
        clos = data.get('clos', [])
        for i, clo in enumerate(clos, 1):
            desc = clo.get('description', '') if isinstance(clo, dict) else str(clo)
            p = doc.add_paragraph()
            run = p.add_run(f'CO{i} ')
            run.bold = True
            p.add_run(desc)
        
        doc.add_paragraph()
    
    def _add_references_docx(self, doc: Document, data: Dict[str, Any]):
        refs = data.get('references', {})
        main_ref = refs.get('main', ['To be provided'])[0] if refs.get('main') else 'To be provided'
        add_ref = refs.get('additional', ['To be provided'])[0] if refs.get('additional') else 'To be provided'
        
        table = doc.add_table(rows=2, cols=2)
        table.style = 'Table Grid'
        
        table.rows[0].cells[0].text = 'Main References'
        table.rows[0].cells[0].paragraphs[0].runs[0].bold = True
        table.rows[0].cells[1].text = str(main_ref)
        
        table.rows[1].cells[0].text = 'Additional References'
        table.rows[1].cells[0].paragraphs[0].runs[0].bold = True
        table.rows[1].cells[1].text = str(add_ref)
        
        self._set_column_widths(table, [2.0, 4.5])
        doc.add_paragraph()
    
    def _add_contact_hours_docx(self, doc: Document, data: Dict[str, Any]):
        doc.add_heading('Contact Hours', level=2)
        
        contact = data.get('contact_hours', {})
        lecture = contact.get('lecture', {})
        labs = contact.get('lab', [])
        if isinstance(labs, dict):
            labs = [labs]
        
        num_rows = 1 + 1 + len(labs)
        table = doc.add_table(rows=num_rows, cols=4)
        table.style = 'Table Grid'
        
        headers = ['Type', 'Day', 'Time', 'Room']
        for i, header in enumerate(headers):
            table.rows[0].cells[i].text = header
            table.rows[0].cells[i].paragraphs[0].runs[0].bold = True
        
        row_idx = 1
        table.rows[row_idx].cells[0].text = 'Lecture'
        table.rows[row_idx].cells[1].text = lecture.get('day', 'TBD')
        table.rows[row_idx].cells[2].text = lecture.get('time', 'TBD')
        table.rows[row_idx].cells[3].text = lecture.get('room', 'TBD')
        row_idx += 1
        
        for lab in labs:
            if row_idx < num_rows:
                table.rows[row_idx].cells[0].text = 'Lab'
                table.rows[row_idx].cells[1].text = lab.get('day', 'TBD')
                table.rows[row_idx].cells[2].text = lab.get('time', 'TBD')
                table.rows[row_idx].cells[3].text = lab.get('room', 'TBD')
                row_idx += 1
        
        self._set_column_widths(table, [1.0, 1.5, 2.0, 1.0])
        doc.add_paragraph()
    
    def _add_weekly_plan_docx(self, doc: Document, data: Dict[str, Any]):
        doc.add_heading('Weekly Plan', level=2)
        
        weekly_plan = data.get('weekly_plan', [])
        num_weeks = len(weekly_plan) + 3
        
        table = doc.add_table(rows=num_weeks, cols=5)
        table.style = 'Table Grid'
        
        headers = ['Week', 'Topic / Lecture', 'CO', 'Task / Assessment', 'Reading']
        for i, header in enumerate(headers):
            table.rows[0].cells[i].text = header
            table.rows[0].cells[i].paragraphs[0].runs[0].bold = True
            table.rows[0].cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        for row_idx, week in enumerate(weekly_plan, 1):
            week_num = week.get('week', row_idx)
            topic = week.get('topic', '')
            subtopics = week.get('subtopics', [])
            clo = week.get('clo', week.get('co', ''))
            task = week.get('task', 'Case study/Lab Practical')
            reading = week.get('reading', 'Slides/lab demo')
            
            table.rows[row_idx].cells[0].text = f'W{week_num}'
            
            cell = table.rows[row_idx].cells[1]
            p = cell.paragraphs[0]
            run = p.add_run(topic)
            run.bold = True
            
            if subtopics:
                for subtopic in subtopics:
                    p.add_run(f'\n• {subtopic}')
            
            table.rows[row_idx].cells[2].text = str(clo)
            table.rows[row_idx].cells[3].text = task
            table.rows[row_idx].cells[4].text = reading
        
        rev_idx = len(weekly_plan) + 1
        run = table.rows[rev_idx].cells[1].paragraphs[0].add_run('REVISION WEEK')
        run.bold = True
        
        exam_idx = len(weekly_plan) + 2
        run = table.rows[exam_idx].cells[1].paragraphs[0].add_run('FINAL EXAM WEEK')
        run.bold = True
        
        self._set_column_widths(table, [0.5, 3.0, 0.5, 1.5, 1.0])
        doc.add_paragraph()
    
    def _set_column_widths(self, table, widths: List[float]):
        for col_idx, width_inches in enumerate(widths):
            for cell in table.columns[col_idx].cells:
                cell.width = Inches(width_inches)
