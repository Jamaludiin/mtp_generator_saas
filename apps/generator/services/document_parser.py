"""
Document Parser Module

Parses uploaded documents (DOCX, MD, PDF) and extracts text content.
"""
import re
from pathlib import Path
from typing import Dict, Any, List


class DocxParser:
    """Parser for Word documents."""
    
    def __init__(self, file_path: str = None, file_obj=None):
        self.file_path = file_path
        self.file_obj = file_obj
    
    def parse(self) -> str:
        """Parse docx file and return text content."""
        from docx import Document
        
        try:
            if self.file_obj:
                doc = Document(self.file_obj)
            else:
                doc = Document(self.file_path)
            
            content = []
            
            for para in doc.paragraphs:
                content.append(para.text)
            
            for table in doc.tables:
                for row in table.rows:
                    row_text = ' | '.join([cell.text.strip() for cell in row.cells])
                    content.append(row_text)
            
            return '\n'.join(content)
        except Exception as e:
            print(f"Error parsing DOCX: {e}")
            return ""


class DocumentExtractor:
    """Extracts structured data from documents using regex patterns."""
    
    def __init__(self, content: str):
        self.content = content
    
    @classmethod
    def from_file(cls, file_path: str) -> 'DocumentExtractor':
        """Create extractor from file path."""
        ext = Path(file_path).suffix.lower()
        
        if ext == '.md' or ext == '.txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        elif ext == '.docx':
            parser = DocxParser(file_path)
            content = parser.parse()
        else:
            content = ""
        
        return cls(content)
    
    @classmethod
    def from_file_obj(cls, file_obj, filename: str) -> 'DocumentExtractor':
        """Create extractor from file object."""
        ext = Path(filename).suffix.lower()
        
        if ext in ['.md', '.txt']:
            content = file_obj.read().decode('utf-8')
        elif ext == '.docx':
            parser = DocxParser(file_obj=file_obj)
            content = parser.parse()
        else:
            try:
                content = file_obj.read().decode('utf-8')
            except:
                content = ""
        
        return cls(content)
    
    def extract(self) -> Dict[str, Any]:
        """Extract structured data from document."""
        return {
            'course_name': self._extract_course_name(),
            'course_code': self._extract_course_code(),
            'programme': self._extract_programme(),
            'lecturer': self._extract_lecturer(),
            'synopsis': self._extract_synopsis(),
            'clos': self._extract_clos(),
            'weekly_plan': self._extract_weekly_plan(),
            'assessments': self._extract_assessments(),
            'references': self._extract_references(),
        }
    
    def _extract_course_name(self) -> str:
        match = re.search(r'Course\s*(?:Title|Name)[:\s]+([^\n\|]+)', self.content, re.I)
        return match.group(1).strip() if match else ""
    
    def _extract_course_code(self) -> str:
        match = re.search(r'Course\s*Code[:\s]+([A-Z]{2,4}\d{4,5}[A-Z]?)', self.content, re.I)
        return match.group(1).strip() if match else ""
    
    def _extract_programme(self) -> str:
        match = re.search(r'Programme[:\s]+([^\n\|]+)', self.content, re.I)
        return match.group(1).strip() if match else "BCS"
    
    def _extract_lecturer(self) -> str:
        match = re.search(r'Lecturer[:\s]+([^\n\|]+)', self.content, re.I)
        return match.group(1).strip() if match else ""
    
    def _extract_synopsis(self) -> str:
        match = re.search(
            r'Synopsis[:\s]+(.+?)(?=\n\n|\nCourse\s*Learning|\nCLO|\nAssessment)',
            self.content, re.S | re.I
        )
        return match.group(1).strip() if match else ""
    
    def _extract_clos(self) -> List[Dict[str, str]]:
        clos = []
        pattern = r'C[LO]*O?\s*(\d+)[:\s]+(.+?)(?=\nC[LO]*O?\s*\d+|\n\n|\nMain|\nAdditional|\nAssessment|$)'
        matches = re.findall(pattern, self.content, re.S | re.I)
        
        for num, desc in matches[:5]:
            desc_clean = re.sub(r'\s+', ' ', desc).strip()
            if len(desc_clean) > 10:
                clos.append({
                    'number': f'CLO{num}',
                    'description': desc_clean,
                    'taxonomy': '',
                    'plo': ''
                })
        
        return clos
    
    def _extract_weekly_plan(self) -> List[Dict[str, Any]]:
        weekly_plan = []
        pattern = r'W(?:eek)?\s*(\d+)[:\s]+(.+?)(?=W(?:eek)?\s*\d+|Revision|Final\s*Exam|\Z)'
        matches = re.findall(pattern, self.content, re.S | re.I)
        
        for week_num, content in matches:
            lines = content.strip().split('\n')
            topic = lines[0].strip() if lines else f"Topic {week_num}"
            
            topic = re.sub(r'\|.*$', '', topic).strip()
            topic = re.sub(r'C[LO]*O?\s*\d+.*$', '', topic, flags=re.I).strip()
            
            subtopics = []
            for line in lines[1:]:
                line = line.strip()
                if line.startswith('•') or line.startswith('-'):
                    subtopic = line.lstrip('•-').strip()
                    if subtopic and len(subtopic) > 2:
                        subtopics.append(subtopic)
            
            clo_match = re.search(r'C[LO]*O?\s*(\d+)', content, re.I)
            clo = f"CLO{clo_match.group(1)}" if clo_match else "CLO1"
            
            weekly_plan.append({
                'week': int(week_num),
                'topic': topic,
                'subtopics': subtopics,
                'clo': clo
            })
        
        return weekly_plan
    
    def _extract_assessments(self) -> List[Dict[str, str]]:
        assessments = []
        pattern = r'(Test|Quiz|Assignment|Project|Lab|Practical|Final|Mid)[^\n]*?(\d+%)'
        matches = re.findall(pattern, self.content, re.I)
        
        for name, weight in matches:
            assessments.append({
                'name': name.strip(),
                'weight': weight,
                'description': ''
            })
        
        return assessments
    
    def _extract_references(self) -> Dict[str, Any]:
        refs = {'main': [], 'additional': []}
        
        main_match = re.search(
            r'Main\s*(?:Reference|Ref)[s]?[:\s]+(.+?)(?=Additional|$)',
            self.content, re.S | re.I
        )
        if main_match:
            refs['main'] = [main_match.group(1).strip()[:500]]
        
        add_match = re.search(
            r'Additional\s*(?:Reference|Ref)[s]?[:\s]+(.+?)(?=\n\n|Contact|$)',
            self.content, re.S | re.I
        )
        if add_match:
            refs['additional'] = [add_match.group(1).strip()[:500]]
        
        return refs
