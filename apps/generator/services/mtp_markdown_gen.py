"""
MTP Markdown Generator Module

Generates Micro Teaching Plan documents in Markdown format.
"""

import re
from typing import Dict, Any, List
from pathlib import Path


class MTPMarkdownGenerator:
    """
    Generator for Micro Teaching Plan (MTP) Markdown documents.
    
    Takes MTP data and generates a complete markdown document with:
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
    
    def generate(self) -> str:
        """Generate complete MTP markdown content"""
        sections = [
            self._header(),
            self._sme_section(),
            self._clo_section(),
            self._approval_section(),
            self._overview(),
            self._detailed_plans(),
            self._assessment_summary(),
        ]
        return "\n\n".join(filter(None, sections))
    
    def _header(self) -> str:
        """Generate header section with course info"""
        return f"""# MICRO TEACHING PLAN

| **Programme** | {self.data.get('programme', 'BCS')} |
|---------------|-----|
| **Course Name** | {self.data.get('course_name', '')} |
| **Course Code** | {self.data.get('course_code', '')} |

---"""
    
    def _sme_section(self) -> str:
        """Generate Subject Matter Experts section"""
        return f"""## Subject Matter Experts

| No | Name | Signature | Date |
|----|------|-----------|------|
| 1 | {self.data.get('lecturer', '')} | | |
| 2 | | | |

---"""
    
    def _clo_section(self) -> str:
        """Generate Course Learning Outcomes section"""
        clos = self.data.get('clos', [])
        rows = []
        for clo in clos:
            num = clo.get('number', '')
            desc = clo.get('description', '')
            tax = clo.get('taxonomy', '')
            plo = clo.get('plo', '')
            if tax or plo:
                desc = f"{desc} ({tax}, {plo})".strip(', ')
            rows.append(f"| {num} | {desc} |")
        
        return f"""## Course Learning Outcomes (CLO)

At the end of the course, students will be able to:

| CLO | Description |
|-----|-------------|
{chr(10).join(rows) if rows else '| CLO1 | To be defined |'}

---"""
    
    def _approval_section(self) -> str:
        """Generate Approval section"""
        lecturer = self.data.get('lecturer', '')
        pm_name = self.data.get('programme_manager', '')
        hod_name = self.data.get('hod', '')
        
        return f"""## Approval

| Role | Name | Position | Signature |
|------|------|----------|-----------|
| Prepared by: | {lecturer} | Lecturer / Subject-Matter Expert | |
| Reviewed by: | {pm_name} | Programme Manager | |
| Approved by: | {hod_name} | Head of Department | |

---"""
    
    def _overview(self) -> str:
        """Generate Lesson Plan Overview section"""
        plans = self.data.get('lesson_plans', [])
        rows = []
        for lp in plans:
            week = lp.get('week_number', 0)
            topic = lp.get('topic', '')
            subs = lp.get('subtopics', [])
            # Clean subtopics - remove any leading bullets
            subs_clean = []
            for s in subs:
                s_clean = re.sub(r'^[\s•\-\*\|]+', '', s).strip()
                s_clean = re.sub(r'^[•\-\*]\s*', '', s_clean).strip()
                if s_clean and len(s_clean) > 2:
                    subs_clean.append(s_clean)
            subs_str = "<br>• " + "<br>• ".join(subs_clean) if subs_clean else ""
            rows.append(f"| {week} | **{topic}**{subs_str} | |")
        
        return f"""## LESSON PLAN OVERVIEW

| No | Topic & Sub-Topic | Remark |
|----|-------------------|--------|
{chr(10).join(rows)}

---

# DETAILED LESSON PLANS

---"""
    
    def _detailed_plans(self) -> str:
        """Generate Detailed Lesson Plans section"""
        plans = self.data.get('lesson_plans', [])
        venue = self.data.get('venue', 'A0712 / A0713')
        students = self.data.get('total_students', '20')
        lec_time = self.data.get('lecture_time', '2:00pm - 3:00pm')
        lab_time = self.data.get('lab_time', '2:30pm - 5:30pm')
        code = self.data.get('course_code', '')
        main_refs = self.data.get('main_references', [])
        add_refs = self.data.get('additional_references', [])
        
        # Track chapter numbers for topics that span multiple weeks
        chapter_map = {}
        chapter_count = 0
        
        sections = []
        for lp in plans:
            week = lp.get('week_number', 0)
            topic = lp.get('topic', '')
            subs = lp.get('subtopics', [])
            outcomes = lp.get('outcomes', [])
            materials = lp.get('materials', 'PPT slides: EKLAS, Course materials')
            activities = lp.get('activities', [])
            
            # Determine chapter number
            topic_key = topic.upper().strip()
            if topic_key not in chapter_map:
                chapter_count += 1
                chapter_map[topic_key] = chapter_count
            chapter_num = chapter_map[topic_key]
            
            # Check if this is a continuation of previous topic
            is_continuation = list(chapter_map.keys()).count(topic_key) > 1 or (
                len(sections) > 0 and topic_key in str(sections[-1]).upper()
            )
            
            # Format topic with chapter number
            topic_formatted = f"Chapter {chapter_num} – {topic.upper()}"
            if is_continuation or any(t == topic_key for t in list(chapter_map.keys())[:-1]):
                topic_formatted += " (Continued)"
            
            # Format subtopics - clean up any existing bullets
            subs_clean = []
            for s in subs:
                s_clean = re.sub(r'^[\s•\-\*\|]+', '', s).strip()
                s_clean = re.sub(r'^[•\-\*]\s*', '', s_clean).strip()
                if s_clean and len(s_clean) > 2:
                    subs_clean.append(s_clean)
            subs_list = "\n".join([f"- {s}" for s in subs_clean]) if subs_clean else f"- {topic}"
            
            # Format outcomes - clean up any existing bullets
            out_clean = []
            for o in outcomes:
                o_clean = re.sub(r'^[\s•\-\*\|]+', '', o).strip()
                o_clean = re.sub(r'^[•\-\*]\s*', '', o_clean).strip()
                if o_clean and len(o_clean) > 2:
                    out_clean.append(o_clean)
            out_list = "\n".join([f"- {o}" for o in out_clean]) if out_clean else "- Understand the concepts covered in this lesson"
            
            # Format activities
            act_rows = []
            for act in activities:
                dur = act.get('duration', '')
                desc = act.get('description', '')
                mats = act.get('materials', '')
                
                # Convert <br> to actual line breaks for Markdown
                desc = desc.replace('<br><br>', '\n\n').replace('<br>', '\n')
                mats = mats.replace('<br><br>', '\n\n').replace('<br>', '\n')
                
                # Add title formatting if not present
                if not desc.startswith('**'):
                    title = act.get('title', '')
                    if title and title.lower() != 'short break':
                        desc = f"**{title}:**\n{desc}"
                    elif title.lower() == 'short break':
                        desc = "**Short break**"
                
                act_rows.append(f"| {dur} | {desc} | {mats} |")
            
            # Format references
            main_ref = main_refs[0] if main_refs else "To be provided"
            add_ref = add_refs[0] if add_refs else "To be provided"
            
            if main_ref and not main_ref.startswith('1.'):
                main_ref = f"1. {main_ref}"
            
            section = f"""## Lesson Plan No: {week}

| **Code/Course** | {code} | **Lesson Plan No** | {week} |
|-----------------|----------|---------------------|---|
| **Venue** | {venue} | **Date** | WEEK {week} |
| **Total Students** | {students} | **Time** | {lec_time} (Lecture)<br>{lab_time} (Lab) |

### 1.0 Lesson Topic

**Topic:** {topic_formatted}

**Sub-topics:**
{subs_list}

### 2.0 Lesson Learning Outcomes

By the end of this lesson, students will be able to:
{out_list}

### 3.0 Materials

{materials}

### 4.0 Activities

| Duration | Activities | Notes/Materials |
|----------|------------|-----------------|
{chr(10).join(act_rows) if act_rows else '| | No activities defined | |'}

### 5.0 References

| Type | Reference |
|------|-----------|
| **Main** | {main_ref} |
| **Additional** | {add_ref} |

---"""
            sections.append(section)
        
        return "\n\n".join(sections)
    
    def _assessment_summary(self) -> str:
        """Generate Assessment Summary section"""
        assessments = self.data.get('assessments', [])
        rows = [f"| {a.get('name', '')} | {a.get('weight', '')} | {a.get('description', '')} | |" 
                for a in assessments]
        
        return f"""## ASSESSMENT SUMMARY

| Assessment | Weight | Description | Week |
|------------|--------|-------------|------|
{chr(10).join(rows) if rows else '| | | | |'}

---

*End of Micro Teaching Plan*"""
    
    def save(self, path: str) -> str:
        """Save markdown content to file"""
        content = self.generate()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return path
