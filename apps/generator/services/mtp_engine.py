"""
MTP Engine Module

Core engine for generating Micro Teaching Plans.
Handles document loading, data extraction, and MTP generation.
"""

import re
from typing import Dict, Any, List, Optional
from pathlib import Path
from dataclasses import dataclass, field

from docx import Document


# Default settings
DEFAULT_SETTINGS = {
    "programme": "BCS",
    "venue": "A0712 / A0713",
    "total_students": "20",
    "lecture_time": "2:00pm - 3:00pm",
    "lab_time": "2:30pm - 5:30pm",
    "num_weeks": 14,
}


@dataclass
class Activity:
    """Represents a lesson activity"""
    duration: str
    title: str
    description: str
    materials: str = ""


@dataclass
class LessonPlan:
    """Represents a lesson plan for a week"""
    week_number: int
    topic: str
    subtopics: List[str] = field(default_factory=list)
    clo: str = ""
    outcomes: List[str] = field(default_factory=list)
    activities: List[Activity] = field(default_factory=list)
    materials: str = "PPT slides: EKLAS"


class DocxParser:
    """Parser for Word documents"""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
    
    def parse(self) -> str:
        """Parse docx file and return text content"""
        try:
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
    
    @classmethod
    def parse_bytes(cls, file_bytes, filename: str) -> str:
        """Parse docx from bytes (for web uploads)"""
        from io import BytesIO
        try:
            doc = Document(BytesIO(file_bytes))
            content = []
            
            for para in doc.paragraphs:
                content.append(para.text)
            
            for table in doc.tables:
                for row in table.rows:
                    row_text = ' | '.join([cell.text.strip() for cell in row.cells])
                    content.append(row_text)
            
            return '\n'.join(content)
        except Exception as e:
            print(f"Error parsing DOCX bytes: {e}")
            return ""


class DocumentExtractor:
    """Extracts structured data from documents"""
    
    def __init__(self, file_path: str = None, content: str = None):
        self.file_path = file_path
        if content:
            self.content = content
        elif file_path:
            self.content = self._load_content()
        else:
            self.content = ""
    
    def _load_content(self) -> str:
        """Load content from file"""
        ext = Path(self.file_path).suffix.lower()
        if ext == '.md' or ext == '.txt':
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return f.read()
        elif ext == '.docx':
            parser = DocxParser(self.file_path)
            return parser.parse()
        return ""
    
    @classmethod
    def from_content(cls, content: str):
        """Create extractor from content string"""
        return cls(content=content)
    
    def extract(self) -> Dict[str, Any]:
        """Extract structured data from document"""
        data = {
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
        return data
    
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
        match = re.search(r'Synopsis[:\s]+(.+?)(?=\n\n|\nCourse\s*Learning|\nCLO|\nAssessment)', 
                         self.content, re.S | re.I)
        return match.group(1).strip() if match else ""
    
    def _extract_clos(self) -> List[Dict[str, str]]:
        clos = []
        # Pattern for CLO/CO entries
        pattern = r'C[LO]*O?\s*(\d+)[:\s]+(.+?)(?=\nC[LO]*O?\s*\d+|\n\n|\nMain|\nAdditional|\nAssessment|$)'
        matches = re.findall(pattern, self.content, re.S | re.I)
        
        for num, desc in matches[:5]:  # Limit to 5 CLOs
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
        
        # Pattern for week entries
        pattern = r'W(?:eek)?\s*(\d+)[:\s]+(.+?)(?=W(?:eek)?\s*\d+|Revision|Final\s*Exam|\Z)'
        matches = re.findall(pattern, self.content, re.S | re.I)
        
        for week_num, content in matches:
            lines = content.strip().split('\n')
            topic = lines[0].strip() if lines else f"Topic {week_num}"
            
            # Clean topic
            topic = re.sub(r'\|.*$', '', topic).strip()
            topic = re.sub(r'C[LO]*O?\s*\d+.*$', '', topic, flags=re.I).strip()
            
            # Extract subtopics
            subtopics = []
            for line in lines[1:]:
                line = line.strip()
                if line.startswith('•') or line.startswith('-'):
                    subtopic = line.lstrip('•-').strip()
                    if subtopic and len(subtopic) > 2:
                        subtopics.append(subtopic)
            
            # Extract CLO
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
        
        # Look for assessment patterns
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
        
        # Main reference
        main_match = re.search(r'Main\s*(?:Reference|Ref)[s]?[:\s]+(.+?)(?=Additional|$)', 
                              self.content, re.S | re.I)
        if main_match:
            refs['main'] = [main_match.group(1).strip()[:500]]
        
        # Additional references
        add_match = re.search(r'Additional\s*(?:Reference|Ref)[s]?[:\s]+(.+?)(?=\n\n|Contact|$)', 
                             self.content, re.S | re.I)
        if add_match:
            refs['additional'] = [add_match.group(1).strip()[:500]]
        
        return refs


class MTPEngine:
    """
    Main engine for MTP generation.
    
    Handles:
    - Loading CIS and SOW documents
    - Extracting course data
    - Generating lesson plans with LLM
    - Building complete MTP data structure
    """
    
    def __init__(self, llm_service=None):
        self.cis_data: Dict[str, Any] = {}
        self.sow_data: Dict[str, Any] = {}
        self.mtp_data: Dict[str, Any] = {}
        self.cis_raw_content: str = ""
        self.sow_raw_content: str = ""
        self.chapter_contents: Dict[int, str] = {}  # Week number -> chapter content
        self.progress_callback = None
        self.llm_service = llm_service
    
    def load_chapter(self, week_number: int, file_path: str):
        """Load chapter content for a specific week"""
        ext = Path(file_path).suffix.lower()
        content = ""
        
        if ext == '.md' or ext == '.txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        elif ext == '.docx':
            parser = DocxParser(file_path)
            content = parser.parse()
        else:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except:
                content = ""
        
        if content:
            self.chapter_contents[week_number] = content
            print(f"[Chapter] Loaded Week {week_number}: {Path(file_path).name} ({len(content)} chars)")
    
    def load_chapters_folder(self, folder_path: str):
        """Load all chapter files from a folder, auto-mapping to weeks"""
        folder = Path(folder_path)
        if not folder.exists():
            return
        
        for file_path in folder.iterdir():
            if file_path.suffix.lower() in ['.md', '.txt', '.docx']:
                name = file_path.stem.lower()
                week_match = re.search(r'(?:week|w|chapter|ch|lesson|l)[\s_-]*(\d+)', name)
                if week_match:
                    week_num = int(week_match.group(1))
                    self.load_chapter(week_num, str(file_path))
    
    def get_chapter_content(self, week_number: int) -> str:
        """Get chapter content for a specific week"""
        return self.chapter_contents.get(week_number, "")
    
    def set_progress_callback(self, callback):
        """Set callback for progress updates"""
        self.progress_callback = callback
    
    def _update_progress(self, message: str, percentage: int):
        """Update progress via callback"""
        if self.progress_callback:
            self.progress_callback(message, percentage)
    
    def load_cis(self, file_path: str):
        """Load Course Information Sheet from file"""
        self._update_progress("Loading CIS...", 10)
        
        ext = Path(file_path).suffix.lower()
        if ext == '.md':
            with open(file_path, 'r', encoding='utf-8') as f:
                self.cis_raw_content = f.read()
        elif ext == '.docx':
            parser = DocxParser(file_path)
            self.cis_raw_content = parser.parse()
        else:
            self.cis_raw_content = ""
        
        extractor = DocumentExtractor(file_path)
        self.cis_data = extractor.extract()
        self._update_progress("CIS loaded", 20)
    
    def load_sow(self, file_path: str):
        """Load Scheme of Work from file"""
        self._update_progress("Loading SOW...", 30)
        
        ext = Path(file_path).suffix.lower()
        if ext == '.md':
            with open(file_path, 'r', encoding='utf-8') as f:
                self.sow_raw_content = f.read()
        elif ext == '.docx':
            parser = DocxParser(file_path)
            self.sow_raw_content = parser.parse()
        else:
            self.sow_raw_content = ""
        
        extractor = DocumentExtractor(file_path)
        self.sow_data = extractor.extract()
        self._update_progress("SOW loaded", 40)
    
    def load_cis_from_content(self, content: str):
        """Load CIS from string content (for web uploads)"""
        self._update_progress("Loading CIS...", 10)
        self.cis_raw_content = content
        extractor = DocumentExtractor.from_content(content)
        self.cis_data = extractor.extract()
        self._update_progress("CIS loaded", 20)
    
    def load_sow_from_content(self, content: str):
        """Load SOW from string content (for web uploads)"""
        self._update_progress("Loading SOW...", 30)
        self.sow_raw_content = content
        extractor = DocumentExtractor.from_content(content)
        self.sow_data = extractor.extract()
        self._update_progress("SOW loaded", 40)
    
    def generate_mtp(self, settings: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate complete MTP data"""
        settings = settings or {}
        self._update_progress("Generating MTP...", 45)
        
        # Try LLM extraction first if available
        llm_cis_data = {}
        llm_weekly_plan = []
        
        if self.llm_service:
            if hasattr(self, 'cis_raw_content') and self.cis_raw_content:
                self._update_progress("AI extracting CIS data...", 46)
                try:
                    if hasattr(self.llm_service, 'extract_course_info'):
                        llm_cis_data = self.llm_service.extract_course_info(self.cis_raw_content)
                        print(f"[LLM] Extracted CIS: {llm_cis_data.get('course_name', 'N/A')}")
                except Exception as e:
                    print(f"[LLM] CIS extraction failed: {e}")
            
            if hasattr(self, 'sow_raw_content') and self.sow_raw_content:
                self._update_progress("AI extracting SOW data...", 47)
                course_name_hint = llm_cis_data.get('course_name') or self.cis_data.get('course_name', '')
                try:
                    if hasattr(self.llm_service, 'extract_weekly_plan'):
                        llm_weekly_plan = self.llm_service.extract_weekly_plan(self.sow_raw_content, course_name_hint)
                        print(f"[LLM] Extracted {len(llm_weekly_plan)} weeks from SOW")
                except Exception as e:
                    print(f"[LLM] SOW extraction failed: {e}")
        
        # Use LLM data if available, otherwise fall back to regex extraction
        course_name = llm_cis_data.get('course_name') or self.cis_data.get('course_name') or self.sow_data.get('course_name') or settings.get('course_name', 'Course')
        course_code = llm_cis_data.get('course_code') or self.cis_data.get('course_code') or self.sow_data.get('course_code') or settings.get('course_code', 'XXX00000')
        programme = llm_cis_data.get('programme') or self.cis_data.get('programme') or settings.get('programme', 'BCS')
        lecturer = llm_cis_data.get('lecturer') or self.cis_data.get('lecturer') or settings.get('lecturer', '')
        clos = llm_cis_data.get('clos') or self.cis_data.get('clos') or self.sow_data.get('clos') or []
        weekly_plan = llm_weekly_plan or self.sow_data.get('weekly_plan') or self.cis_data.get('weekly_plan') or []
        assessments = llm_cis_data.get('assessments') or self.cis_data.get('assessments') or self.sow_data.get('assessments') or []
        refs = self.cis_data.get('references') or self.sow_data.get('references') or {}
        
        if llm_cis_data.get('main_references'):
            refs['main'] = llm_cis_data['main_references']
        if llm_cis_data.get('additional_references'):
            refs['additional'] = llm_cis_data['additional_references']
        
        lesson_plans = []
        total = len(weekly_plan) or settings.get('num_weeks', 14)
        
        chapter_map = {}
        chapter_count = 0
        
        for i, week_data in enumerate(weekly_plan):
            week_num = week_data.get('week', i + 1)
            topic = week_data.get('topic', f'Topic {i+1}')
            subtopics = week_data.get('subtopics', [])
            clo = week_data.get('clo', '')
            
            topic_key = topic.upper().strip()
            if topic_key not in chapter_map:
                chapter_count += 1
                chapter_map[topic_key] = chapter_count
            chapter_num = chapter_map[topic_key]
            
            progress = 45 + int((i / total) * 45)
            self._update_progress(f"Generating Week {week_num}: {topic[:30]}...", progress)
            
            # Generate outcomes
            if self.llm_service and hasattr(self.llm_service, 'generate_lesson_outcomes'):
                try:
                    outcomes = self.llm_service.generate_lesson_outcomes(topic, subtopics, clo)
                except Exception as e:
                    print(f"LLM Error (outcomes): {e}")
                    outcomes = self._default_outcomes(topic)
            else:
                outcomes = self._default_outcomes(topic)
            
            # Generate activities
            chapter_content = self.get_chapter_content(week_num)
            
            if self.llm_service:
                try:
                    if chapter_content and hasattr(self.llm_service, 'generate_activities_from_chapter'):
                        self._update_progress(f"Week {week_num}: Using chapter content...", progress)
                        activities = self.llm_service.generate_activities_from_chapter(
                            course_name, week_num, topic, subtopics, clo, chapter_content, chapter_num
                        )
                    elif hasattr(self.llm_service, 'generate_lesson_activities'):
                        activities = self.llm_service.generate_lesson_activities(
                            course_name, week_num, topic, subtopics, clo, chapter_num
                        )
                    else:
                        activities = self._default_activities(topic, subtopics)
                except Exception as e:
                    print(f"LLM Error (activities): {e}")
                    activities = self._default_activities(topic, subtopics)
            else:
                activities = self._default_activities(topic, subtopics)
            
            lp = {
                'week_number': week_num,
                'topic': topic,
                'subtopics': subtopics,
                'clo': clo,
                'materials': 'PPT slides: EKLAS',
                'outcomes': outcomes,
                'activities': activities,
            }
            lesson_plans.append(lp)
        
        self.mtp_data = {
            'course_name': course_name,
            'course_code': course_code,
            'programme': programme,
            'lecturer': lecturer,
            'programme_manager': settings.get('programme_manager', ''),
            'hod': settings.get('hod', ''),
            'clos': clos,
            'venue': settings.get('venue', DEFAULT_SETTINGS['venue']),
            'total_students': settings.get('total_students', DEFAULT_SETTINGS['total_students']),
            'lecture_time': settings.get('lecture_time', DEFAULT_SETTINGS['lecture_time']),
            'lab_time': settings.get('lab_time', DEFAULT_SETTINGS['lab_time']),
            'assessments': assessments,
            'main_references': refs.get('main', []),
            'additional_references': refs.get('additional', []),
            'lesson_plans': lesson_plans,
        }
        
        self._update_progress("MTP generated!", 100)
        return self.mtp_data
    
    def _default_outcomes(self, topic: str) -> List[str]:
        """Generate default learning outcomes"""
        return [
            f"Define and explain the fundamental concepts of {topic}",
            f"Identify and describe the key components of {topic}",
            f"Apply knowledge of {topic} to analyze practical scenarios",
        ]
    
    def _default_activities(self, topic: str, subtopics: List[str]) -> List[Dict[str, str]]:
        """Generate default lesson activities"""
        subs_bullets = "\n• ".join(subtopics) if subtopics else topic
        subs_list = ", ".join(subtopics[:3]) if subtopics else topic
        
        return [
            {
                'duration': '10-15 minutes', 
                'title': 'Introduction', 
                'description': f'**Introduction:**\n\nGreet students when they are already in class.\n\nAsk students about their understanding of {topic} and any prior experiences.\n\nDiscuss the importance and relevance of {topic}.', 
                'materials': 'PPT slides'
            },
            {
                'duration': '40-50 minutes', 
                'title': 'Development', 
                'description': f'**Development:**\n\nExplain the fundamental concepts of {topic} including:\n• {subs_bullets}\n\nProvide real-world examples and practical applications.\n\n**Aim:** To introduce students to the foundational concepts of {topic}', 
                'materials': 'PPT slides\n\nDiagrams and visual aids'
            },
            {
                'duration': '5 minutes', 
                'title': 'Short break', 
                'description': '**Short break**', 
                'materials': ''
            },
            {
                'duration': '15-20 minutes', 
                'title': 'Activity', 
                'description': f'**Activity 1:**\n\nStudents identify real-world examples related to {topic}.\n\n**Activity 2:**\n\nGroup discussion on the applications of {subs_list}.\n\n**Purpose:**\n\nTo reinforce understanding and encourage active participation.', 
                'materials': 'PPT slides\n\nClassroom discussion\n\nEncourage students to participate'
            },
            {
                'duration': '25 minutes', 
                'title': 'Assessment Discussion', 
                'description': f'**Assignment and Assessment Discussion:**\n\n**Activity:**\n\nQ&A session where students discuss key aspects of {topic}.\n\n**Purpose:**\n\nTo assess students\' understanding of {topic} concepts.', 
                'materials': 'PPT slides\n\nClassroom'
            },
            {
                'duration': '20 minutes', 
                'title': 'Summary', 
                'description': f'**Summary:**\n\nConduct a reflection activity where students discuss which aspect of {topic} they find most relevant.\n\n**Purpose:**\n\nTo synthesize what students have learned and articulate their thoughts.', 
                'materials': 'PPT slides\n\nEncourage students to participate'
            },
        ]
