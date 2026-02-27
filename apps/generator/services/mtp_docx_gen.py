"""
MTP Word Document Generator Module

Generates Micro Teaching Plan documents in Word (.docx) format.
"""

import re
from io import BytesIO
from typing import Dict, Any, List
from pathlib import Path

from docx import Document
from docx.shared import Pt, Inches, Cm
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.table import WD_TABLE_ALIGNMENT


class MTPDocxGenerator:
    """
    Generator for Micro Teaching Plan (MTP) Word documents.
    
    Takes MTP data and generates a complete Word document with:
    - Course information header
    - Subject Matter Experts section
    - Course Learning Outcomes
    - Approval section
    - Lesson Plan Overview
    - Detailed Lesson Plans
    - Assessment Summary
    """
    
    def __init__(self, mtp_data: Dict[str, Any]):
        self.data = mtp_data
        self.doc = Document()
    
    def _set_cell_shading(self, cell, color: str):
        """Set background color for a table cell"""
        shading = OxmlElement('w:shd')
        shading.set(qn('w:fill'), color)
        cell._tc.get_or_add_tcPr().append(shading)
    
    def _set_table_autofit(self, table):
        """Set table to auto-fit to window width"""
        table.autofit = True
        table.allow_autofit = True
        tbl = table._tbl
        tblPr = tbl.tblPr if tbl.tblPr is not None else OxmlElement('w:tblPr')
        tblW = OxmlElement('w:tblW')
        tblW.set(qn('w:w'), '5000')  # 5000 = 100% in fifths of a percent
        tblW.set(qn('w:type'), 'pct')
        tblPr.append(tblW)
        if tbl.tblPr is None:
            tbl.insert(0, tblPr)
    
    def _set_column_widths(self, table, widths: list):
        """Set specific column widths in inches"""
        for i, width in enumerate(widths):
            if i < len(table.columns):
                for cell in table.columns[i].cells:
                    cell.width = Inches(width)
    
    def _set_activity_table_widths(self, table):
        """Set widths for activity table: Duration (narrow), Activities (wide), Notes (medium)"""
        self._set_column_widths(table, [1.2, 4.5, 1.8])
    
    def _set_info_table_widths(self, table):
        """Set widths for info table (4 columns)"""
        self._set_column_widths(table, [1.3, 1.7, 1.3, 1.7])
    
    def _set_clo_table_widths(self, table):
        """Set widths for CLO table"""
        self._set_column_widths(table, [0.8, 5.7])
    
    def _set_overview_table_widths(self, table):
        """Set widths for lesson plan overview table"""
        self._set_column_widths(table, [0.5, 5.0, 1.0])
    
    def _set_ref_table_widths(self, table):
        """Set widths for references table"""
        self._set_column_widths(table, [1.0, 5.5])
    
    def _add_formatted_text(self, cell, text: str):
        """Add text to a cell with proper formatting (bold, line breaks, bullets)"""
        cell.text = ""
        
        # Convert HTML breaks to newlines
        text = text.replace('<br><br>', '\n\n').replace('<br>', '\n')
        
        # Split by lines
        lines = text.split('\n')
        
        for idx, line in enumerate(lines):
            if idx > 0:
                para = cell.add_paragraph()
            else:
                para = cell.paragraphs[0]
            
            # Handle bold text with **text** pattern
            if '**' in line:
                parts = re.split(r'(\*\*[^*]+\*\*)', line)
                for part in parts:
                    if part.startswith('**') and part.endswith('**'):
                        run = para.add_run(part[2:-2])
                        run.bold = True
                    else:
                        if part:
                            para.add_run(part)
            else:
                if line.strip().startswith('•'):
                    para.add_run(line)
                else:
                    para.add_run(line)
    
    def generate(self) -> Document:
        """Generate complete MTP Word document"""
        # Title
        self.doc.add_heading('MICRO TEACHING PLAN', 0)
        
        # Course info table
        self._add_course_info()
        
        # SME section
        self._add_sme_section()
        
        # CLOs section
        self._add_clo_section()
        
        # Approval section
        self._add_approval_section()
        
        # Lesson plans overview
        self._add_overview_section()
        
        # Detailed lesson plans
        self._add_detailed_plans()
        
        # Assessment summary
        self._add_assessment_summary()
        
        return self.doc
    
    def _add_course_info(self):
        """Add course information table"""
        table = self.doc.add_table(rows=3, cols=2)
        table.style = 'Table Grid'
        self._set_table_autofit(table)
        self._set_column_widths(table, [1.5, 5.0])
        
        info = [
            ('Programme', self.data.get('programme', 'BCS')),
            ('Course Name', self.data.get('course_name', '')),
            ('Course Code', self.data.get('course_code', '')),
        ]
        for i, (label, value) in enumerate(info):
            table.rows[i].cells[0].text = label
            table.rows[i].cells[0].paragraphs[0].runs[0].bold = True
            table.rows[i].cells[1].text = value
        
        self.doc.add_paragraph()
    
    def _add_sme_section(self):
        """Add Subject Matter Experts section"""
        self.doc.add_heading('Subject Matter Experts', 1)
        sme_table = self.doc.add_table(rows=3, cols=4)
        sme_table.style = 'Table Grid'
        self._set_table_autofit(sme_table)
        self._set_column_widths(sme_table, [0.5, 3.0, 1.5, 1.5])
        
        headers = ['No', 'Name', 'Signature', 'Date']
        for i, h in enumerate(headers):
            sme_table.rows[0].cells[i].text = h
            sme_table.rows[0].cells[i].paragraphs[0].runs[0].bold = True
            self._set_cell_shading(sme_table.rows[0].cells[i], 'D9E2F3')
        
        sme_table.rows[1].cells[0].text = '1'
        sme_table.rows[1].cells[1].text = self.data.get('lecturer', '')
        sme_table.rows[2].cells[0].text = '2'
        
        self.doc.add_paragraph()
    
    def _add_clo_section(self):
        """Add Course Learning Outcomes section"""
        self.doc.add_heading('Course Learning Outcomes (CLO)', 1)
        self.doc.add_paragraph('At the end of the course, students will be able to:')
        
        clos = self.data.get('clos', [])
        clo_table = self.doc.add_table(rows=len(clos) + 1, cols=2)
        clo_table.style = 'Table Grid'
        self._set_table_autofit(clo_table)
        self._set_clo_table_widths(clo_table)
        
        clo_table.rows[0].cells[0].text = 'CLO'
        clo_table.rows[0].cells[0].paragraphs[0].runs[0].bold = True
        self._set_cell_shading(clo_table.rows[0].cells[0], 'D9E2F3')
        clo_table.rows[0].cells[1].text = 'Description'
        clo_table.rows[0].cells[1].paragraphs[0].runs[0].bold = True
        self._set_cell_shading(clo_table.rows[0].cells[1], 'D9E2F3')
        
        for i, clo in enumerate(clos, 1):
            clo_table.rows[i].cells[0].text = clo.get('number', f'CLO{i}')
            desc = clo.get('description', '')
            tax = clo.get('taxonomy', '')
            plo = clo.get('plo', '')
            if tax or plo:
                desc = f"{desc} ({tax}, {plo})".strip(', ')
            clo_table.rows[i].cells[1].text = desc
        
        self.doc.add_paragraph()
    
    def _add_approval_section(self):
        """Add Approval section"""
        self.doc.add_heading('Approval', 1)
        approval_table = self.doc.add_table(rows=4, cols=4)
        approval_table.style = 'Table Grid'
        self._set_table_autofit(approval_table)
        self._set_column_widths(approval_table, [1.2, 2.5, 2.0, 1.3])
        
        # Header row
        approval_headers = ['Role', 'Name', 'Position', 'Signature']
        for i, h in enumerate(approval_headers):
            approval_table.rows[0].cells[i].text = h
            approval_table.rows[0].cells[i].paragraphs[0].runs[0].bold = True
            self._set_cell_shading(approval_table.rows[0].cells[i], 'D9E2F3')
        
        # Prepared by row
        approval_table.rows[1].cells[0].text = 'Prepared by:'
        approval_table.rows[1].cells[0].paragraphs[0].runs[0].bold = True
        approval_table.rows[1].cells[1].text = self.data.get('lecturer', '')
        approval_table.rows[1].cells[2].text = 'Lecturer / Subject-Matter Expert'
        
        # Reviewed by row
        approval_table.rows[2].cells[0].text = 'Reviewed by:'
        approval_table.rows[2].cells[0].paragraphs[0].runs[0].bold = True
        approval_table.rows[2].cells[1].text = self.data.get('programme_manager', '')
        approval_table.rows[2].cells[2].text = 'Programme Manager'
        
        # Approved by row
        approval_table.rows[3].cells[0].text = 'Approved by:'
        approval_table.rows[3].cells[0].paragraphs[0].runs[0].bold = True
        approval_table.rows[3].cells[1].text = self.data.get('hod', '')
        approval_table.rows[3].cells[2].text = 'Head of Department'
        
        self.doc.add_paragraph()
    
    def _add_overview_section(self):
        """Add Lesson Plan Overview section"""
        self.doc.add_heading('LESSON PLAN OVERVIEW', 1)
        plans = self.data.get('lesson_plans', [])
        
        ov_table = self.doc.add_table(rows=len(plans) + 1, cols=3)
        ov_table.style = 'Table Grid'
        self._set_table_autofit(ov_table)
        self._set_overview_table_widths(ov_table)
        
        ov_headers = ['No', 'Topic & Sub-Topic', 'Remark']
        for i, h in enumerate(ov_headers):
            ov_table.rows[0].cells[i].text = h
            ov_table.rows[0].cells[i].paragraphs[0].runs[0].bold = True
            self._set_cell_shading(ov_table.rows[0].cells[i], 'D9E2F3')
        
        for i, lp in enumerate(plans, 1):
            ov_table.rows[i].cells[0].text = str(lp.get('week_number', i))
            topic = lp.get('topic', '')
            subs = lp.get('subtopics', [])
            # Clean subtopics
            subs_clean = []
            for s in subs:
                s_clean = re.sub(r'^[\s•\-\*\|]+', '', s).strip()
                if s_clean:
                    subs_clean.append(s_clean)
            if subs_clean:
                topic += '\n' + '\n'.join([f'• {s}' for s in subs_clean])
            ov_table.rows[i].cells[1].text = topic
        
        self.doc.add_page_break()
        self.doc.add_heading('DETAILED LESSON PLANS', 1)
    
    def _add_detailed_plans(self):
        """Add Detailed Lesson Plans section"""
        plans = self.data.get('lesson_plans', [])
        venue = self.data.get('venue', 'A0712 / A0713')
        students = self.data.get('total_students', '20')
        lec_time = self.data.get('lecture_time', '2:00pm - 3:00pm')
        lab_time = self.data.get('lab_time', '2:30pm - 5:30pm')
        code = self.data.get('course_code', '')
        main_refs = self.data.get('main_references', [])
        add_refs = self.data.get('additional_references', [])
        
        for lp in plans:
            week = lp.get('week_number', 0)
            topic = lp.get('topic', '')
            subs = lp.get('subtopics', [])
            outcomes = lp.get('outcomes', [])
            materials = lp.get('materials', 'PPT slides: EKLAS')
            activities = lp.get('activities', [])
            
            self.doc.add_heading(f'Lesson Plan No: {week}', 2)
            
            # Info table
            info_tbl = self.doc.add_table(rows=3, cols=4)
            info_tbl.style = 'Table Grid'
            self._set_table_autofit(info_tbl)
            self._set_info_table_widths(info_tbl)
            
            info_tbl.rows[0].cells[0].text = 'Code/Course'
            info_tbl.rows[0].cells[0].paragraphs[0].runs[0].bold = True
            info_tbl.rows[0].cells[1].text = code
            info_tbl.rows[0].cells[2].text = 'Lesson Plan No'
            info_tbl.rows[0].cells[2].paragraphs[0].runs[0].bold = True
            info_tbl.rows[0].cells[3].text = str(week)
            
            info_tbl.rows[1].cells[0].text = 'Venue'
            info_tbl.rows[1].cells[0].paragraphs[0].runs[0].bold = True
            info_tbl.rows[1].cells[1].text = venue
            info_tbl.rows[1].cells[2].text = 'Date'
            info_tbl.rows[1].cells[2].paragraphs[0].runs[0].bold = True
            info_tbl.rows[1].cells[3].text = f'WEEK {week}'
            
            info_tbl.rows[2].cells[0].text = 'Total Students'
            info_tbl.rows[2].cells[0].paragraphs[0].runs[0].bold = True
            info_tbl.rows[2].cells[1].text = students
            info_tbl.rows[2].cells[2].text = 'Time'
            info_tbl.rows[2].cells[2].paragraphs[0].runs[0].bold = True
            info_tbl.rows[2].cells[3].text = f'{lec_time} (Lecture)\n{lab_time} (Lab)'
            
            self.doc.add_paragraph()
            
            # Topic section
            self.doc.add_heading('1.0 Lesson Topic', 3)
            self.doc.add_paragraph(f'Topic: {topic}')
            self.doc.add_paragraph('Sub-topics:')
            for s in subs:
                self.doc.add_paragraph(f'• {s}', style='List Bullet')
            
            # Outcomes section
            self.doc.add_heading('2.0 Lesson Learning Outcomes', 3)
            self.doc.add_paragraph('By the end of this lesson, students will be able to:')
            for o in outcomes:
                self.doc.add_paragraph(f'• {o}', style='List Bullet')
            
            # Materials section
            self.doc.add_heading('3.0 Materials', 3)
            self.doc.add_paragraph(materials)
            
            # Activities section
            self.doc.add_heading('4.0 Activities', 3)
            act_tbl = self.doc.add_table(rows=len(activities) + 1, cols=3)
            act_tbl.style = 'Table Grid'
            self._set_table_autofit(act_tbl)
            self._set_activity_table_widths(act_tbl)
            
            act_headers = ['Duration', 'Activities', 'Notes/Materials']
            for i, h in enumerate(act_headers):
                act_tbl.rows[0].cells[i].text = h
                act_tbl.rows[0].cells[i].paragraphs[0].runs[0].bold = True
                self._set_cell_shading(act_tbl.rows[0].cells[i], 'D9E2F3')
            
            for i, act in enumerate(activities, 1):
                act_tbl.rows[i].cells[0].text = act.get('duration', '')
                self._add_formatted_text(act_tbl.rows[i].cells[1], act.get('description', ''))
                self._add_formatted_text(act_tbl.rows[i].cells[2], act.get('materials', ''))
            
            self.doc.add_paragraph()
            
            # References section
            self.doc.add_heading('5.0 References', 3)
            ref_tbl = self.doc.add_table(rows=3, cols=2)
            ref_tbl.style = 'Table Grid'
            self._set_table_autofit(ref_tbl)
            self._set_ref_table_widths(ref_tbl)
            
            ref_tbl.rows[0].cells[0].text = 'Type'
            ref_tbl.rows[0].cells[0].paragraphs[0].runs[0].bold = True
            self._set_cell_shading(ref_tbl.rows[0].cells[0], 'D9E2F3')
            ref_tbl.rows[0].cells[1].text = 'Reference'
            ref_tbl.rows[0].cells[1].paragraphs[0].runs[0].bold = True
            self._set_cell_shading(ref_tbl.rows[0].cells[1], 'D9E2F3')
            
            ref_tbl.rows[1].cells[0].text = 'Main'
            ref_tbl.rows[1].cells[0].paragraphs[0].runs[0].bold = True
            ref_tbl.rows[1].cells[1].text = main_refs[0] if main_refs else 'To be provided'
            
            ref_tbl.rows[2].cells[0].text = 'Additional'
            ref_tbl.rows[2].cells[0].paragraphs[0].runs[0].bold = True
            ref_tbl.rows[2].cells[1].text = add_refs[0] if add_refs else 'To be provided'
            
            self.doc.add_paragraph()
            
            if week < len(plans):
                self.doc.add_page_break()
    
    def _add_assessment_summary(self):
        """Add Assessment Summary section"""
        self.doc.add_heading('ASSESSMENT SUMMARY', 1)
        assessments = self.data.get('assessments', [])
        
        ass_tbl = self.doc.add_table(rows=len(assessments) + 1, cols=4)
        ass_tbl.style = 'Table Grid'
        self._set_table_autofit(ass_tbl)
        self._set_column_widths(ass_tbl, [1.5, 0.8, 3.5, 0.7])
        
        ass_headers = ['Assessment', 'Weight', 'Description', 'Week']
        for i, h in enumerate(ass_headers):
            ass_tbl.rows[0].cells[i].text = h
            ass_tbl.rows[0].cells[i].paragraphs[0].runs[0].bold = True
            self._set_cell_shading(ass_tbl.rows[0].cells[i], 'D9E2F3')
        
        for i, ass in enumerate(assessments, 1):
            ass_tbl.rows[i].cells[0].text = ass.get('name', '')
            ass_tbl.rows[i].cells[1].text = ass.get('weight', '')
            ass_tbl.rows[i].cells[2].text = ass.get('description', '')
        
        self.doc.add_paragraph()
        self.doc.add_paragraph('End of Micro Teaching Plan')
    
    def save(self, path: str) -> str:
        """Save Word document to file"""
        self.generate()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(path)
        return path
    
    def save_to_bytes(self) -> bytes:
        """Generate and return document as bytes (for web uploads)"""
        self.generate()
        buffer = BytesIO()
        self.doc.save(buffer)
        buffer.seek(0)
        return buffer.read()
