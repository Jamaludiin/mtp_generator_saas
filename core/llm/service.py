"""
LLM Service Module - EXACT copy from desktop mtp_generator

Provides LLM integration for content generation.
This is the EXACT same implementation as the working desktop app.
"""

import re
import json
import os
from typing import Dict, Any, List, Optional

import requests


class GroqLLMService:
    """Groq API Service for content generation - EXACT copy from desktop app"""
    
    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"
        self.total_tokens = 0
    
    def generate(self, prompt: str, system_prompt: str = None) -> str:
        """Generate content using Groq API"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 4000,
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        try:
            response = requests.post(
                self.base_url,
                json=data,
                headers=headers,
                timeout=60
            )
            
            if response.status_code != 200:
                raise Exception(f"Groq API Error: {response.status_code} - {response.text}")
            
            result = response.json()
            
            # Track tokens
            if 'usage' in result:
                self.total_tokens += result['usage'].get('total_tokens', 0)
            
            return result['choices'][0]['message']['content']
        except requests.exceptions.RequestException as e:
            raise Exception(f"Groq API Error: {str(e)}")
    
    def extract_course_info(self, cis_content: str) -> Dict[str, Any]:
        """Use LLM to extract course information from CIS document"""
        
        system_prompt = """You are an expert at extracting structured data from academic documents.
Extract information EXACTLY as written in the document - do NOT modify, paraphrase, or change any text.
Return ONLY valid JSON, no other text."""

        prompt = f"""Extract the following information from this Course Information Sheet (CIS):

DOCUMENT CONTENT:
{cis_content[:8000]}

Extract and return ONLY this JSON structure:
{{
    "course_name": "EXACT course name from document",
    "course_code": "Course code like CCS20704 or CIT22103",
    "programme": "Programme code like BCS (short code only)",
    "lecturer": "Lecturer or Subject Matter Expert name",
    "clos": [
        {{"number": "CLO1", "description": "EXACT CLO description as written", "taxonomy": "C3", "plo": "PLO1"}},
        {{"number": "CLO2", "description": "EXACT CLO description as written", "taxonomy": "C4", "plo": "PLO2"}}
    ],
    "assessments": [
        {{"name": "Test", "weight": "20%", "description": "Description"}},
        {{"name": "Assignment", "weight": "30%", "description": "Description"}}
    ],
    "main_references": ["EXACT reference text as written in document"],
    "additional_references": ["EXACT reference text as written"]
}}

CRITICAL RULES:
1. CLO descriptions MUST be copied EXACTLY as written in the document - do NOT modify or paraphrase
2. References MUST be copied EXACTLY as written - include full citation
3. Do NOT include table formatting, pipe characters |, or numbers like "2 | 1 | 2 |" in descriptions
4. Programme should be short code only (BCS, DCS, etc.) - not full policy text
5. Return valid JSON only"""

        try:
            response = self.generate(prompt, system_prompt)
            # Parse JSON
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except Exception as e:
            print(f"LLM extraction error (CIS): {e}")
        
        return {}
    
    def extract_weekly_plan(self, sow_content: str, course_name: str = "") -> List[Dict[str, Any]]:
        """Use LLM to extract weekly plan from SOW document"""
        
        system_prompt = """You are an expert at extracting structured data from academic documents.
Extract weekly teaching plans EXACTLY as written - do NOT modify topic names or subtopics.
Return ONLY valid JSON array, no other text."""

        prompt = f"""Extract the weekly teaching plan from this Scheme of Work (SOW) document:

COURSE: {course_name}

DOCUMENT CONTENT:
{sow_content[:10000]}

Extract and return ONLY a JSON array with this structure for each week:
[
    {{
        "week": 1,
        "topic": "EXACT TOPIC NAME AS WRITTEN",
        "subtopics": ["Exact subtopic 1 as written", "Exact subtopic 2 as written"],
        "clo": "CLO1"
    }},
    {{
        "week": 2,
        "topic": "EXACT TOPIC NAME AS WRITTEN",
        "subtopics": ["Exact subtopic 1", "Exact subtopic 2"],
        "clo": "CLO1"
    }}
]

CRITICAL RULES:
1. Topic names MUST be copied EXACTLY as written in the document
2. Subtopics MUST be copied EXACTLY as written - do NOT modify or paraphrase
3. Do NOT add bullet characters (•, -, *) to subtopics - just the text
4. Include ALL weeks from 1 to 14 (skip mid-semester break if mentioned)
5. Remove any table formatting (| characters) from text
6. Return valid JSON array only"""

        try:
            response = self.generate(prompt, system_prompt)
            # Parse JSON
            start = response.find('[')
            end = response.rfind(']') + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except Exception as e:
            print(f"LLM extraction error (SOW): {e}")
        
        return []
    
    def generate_lesson_activities(
        self,
        course_name: str,
        week_number: int,
        topic: str,
        subtopics: List[str],
        clo: str,
        chapter_number: int = None,
    ) -> List[Dict[str, str]]:
        """Generate HIGH-QUALITY lesson activities matching the template format"""
        
        chapter_num = chapter_number or week_number
        subs_text = '\n'.join([f"- {s}" for s in subtopics]) if subtopics else f"- {topic}"
        
        system_prompt = """You are an expert curriculum designer creating DETAILED university lesson plans.
Your output MUST match professional teaching plan quality with:
- Specific, actionable descriptions (not generic)
- Real examples relevant to the topic
- Clear pedagogical structure with **Aim:** and **Purpose:** statements
- Bullet points (•) for listing items
- Multiple activities and discussions
- Use actual newline characters for line breaks, NOT <br> tags
Return ONLY valid JSON array, no other text."""

        prompt = f"""Create DETAILED lesson activities for a university course:

COURSE: {course_name}
WEEK: {week_number}
CHAPTER: {chapter_num}
TOPIC: {topic}
SUB-TOPICS:
{subs_text}
CLO: {clo}

Generate 6 activities in this EXACT format matching professional teaching plans:

1. **Introduction** (10-15 minutes):
   - Greet students
   - Ask about prior knowledge/experiences related to the topic
   - Introduce the topic and its relevance
   - Connect to previous lessons

2. **Development** (40-50 minutes):
   - Explain key concepts with bullet points (•)
   - Include specific examples and real-world applications
   - End with "**Aim:** To [specific learning goal]"

3. **Short break** (5 minutes)

4. **Activity/Case Study** (15-25 minutes):
   - Describe specific student activities (Activity 1, Activity 2)
   - Include group discussions or hands-on exercises
   - End with "**Purpose:** To [why this activity helps learning]"

5. **Assignment and Assessment Discussion** (25 minutes):
   - Q&A session specific to topic
   - Discussion questions
   - End with "**Purpose:** statement"

6. **Summary** (20 minutes):
   - Reflection activity
   - Key takeaways
   - End with "**Purpose:** statement"

Return ONLY this JSON array:
[
    {{"duration": "10-15 minutes", "title": "Introduction", "description": "**Introduction:**\\n\\nGreet students when they are already in class.\\n\\nAsk students about [specific question related to {topic}].\\n\\nDiscuss [relevance of topic].", "materials": "PPT slides"}},
    {{"duration": "40-50 minutes", "title": "Development", "description": "**Development:**\\n\\nExplain the key concepts of {topic} including:\\n• [First concept with explanation]\\n• [Second concept with explanation]\\n• [Third concept with explanation]\\n\\nUse examples such as [specific examples].\\n\\n**Aim:** To [specific learning aim for this topic]", "materials": "PPT slides\\n\\nDiagrams"}},
    {{"duration": "5 minutes", "title": "Short break", "description": "**Short break**", "materials": ""}},
    {{"duration": "15-20 minutes", "title": "Activity", "description": "**Activity 1:**\\n\\n[Specific activity description]\\n\\n**Activity 2:**\\n\\n[Group discussion or exercise]\\n\\n**Purpose:**\\n\\nTo reinforce understanding and encourage active participation.", "materials": "PPT slides\\n\\nActivity materials"}},
    {{"duration": "25 minutes", "title": "Assessment Discussion", "description": "**Assignment and Assessment Discussion:**\\n\\n**Activity:**\\n\\nQ&A session where students discuss [topic-specific questions].\\n\\n**Purpose:**\\n\\nTo assess students' understanding of {topic} concepts.", "materials": "PPT slides\\n\\nClassroom"}},
    {{"duration": "20 minutes", "title": "Summary", "description": "**Summary:**\\n\\nConduct a reflection activity where students discuss [reflection question about topic].\\n\\n**Purpose:**\\n\\nTo synthesize what students have learned and articulate their thoughts.", "materials": "PPT slides\\n\\nEncourage students to participate"}}
]

IMPORTANT: Replace all placeholders [...] with SPECIFIC content for {topic}. Use \\n for line breaks (NOT <br>). Be DETAILED and SPECIFIC, not generic!"""

        response = self.generate(prompt, system_prompt)
        
        # Parse JSON from response
        try:
            start = response.find('[')
            end = response.rfind(']') + 1
            if start >= 0 and end > start:
                json_str = response[start:end]
                activities = json.loads(json_str)
                # Clean up HTML tags from all activities
                for act in activities:
                    if 'description' in act:
                        act['description'] = self._clean_html_tags(act['description'])
                    if 'materials' in act:
                        act['materials'] = self._clean_html_tags(act['materials'])
                # Validate we have enough activities
                if len(activities) >= 5:
                    return activities
        except json.JSONDecodeError:
            pass
        
        # Return high-quality default if parsing fails
        return self._default_activities_detailed(topic, subtopics, chapter_num)
    
    def generate_activities_from_chapter(
        self,
        course_name: str,
        week_number: int,
        topic: str,
        subtopics: List[str],
        clo: str,
        chapter_content: str,
        chapter_number: int = None,
    ) -> List[Dict[str, str]]:
        """Generate activities based on actual chapter content from lecturer"""
        
        chapter_num = chapter_number or week_number
        subs_text = '\n'.join([f"- {s}" for s in subtopics]) if subtopics else f"- {topic}"
        
        # Truncate chapter content if too long
        chapter_excerpt = chapter_content[:6000] if len(chapter_content) > 6000 else chapter_content
        
        system_prompt = """You are an expert curriculum designer creating university lesson plans.
You MUST base your activities on the ACTUAL CHAPTER CONTENT provided.
Your activities should directly reference concepts, examples, and topics from the chapter.
Use actual newline characters for line breaks, NOT <br> tags.
Return ONLY valid JSON array, no other text."""

        prompt = f"""Create lesson activities based on the ACTUAL CHAPTER CONTENT provided below.

COURSE: {course_name}
WEEK: {week_number}
TOPIC: {topic}
CLO: {clo}

=== CHAPTER CONTENT (from lecturer's materials) ===
{chapter_excerpt}
=== END OF CHAPTER CONTENT ===

IMPORTANT: Activities MUST reference SPECIFIC concepts, examples, and definitions from the chapter above.

Generate 6 activities:
1. Introduction (10-15 min): Ask about concepts FROM THE CHAPTER
2. Development (40-50 min): Explain KEY CONCEPTS with EXACT examples from chapter
3. Short break (5 min)
4. Activity (15-20 min): Exercises based on CHAPTER EXAMPLES
5. Assessment (25 min): Q&A about CHAPTER CONCEPTS
6. Summary (20 min): Recap MAIN POINTS from chapter

Return ONLY JSON array with description using \\n for newlines (not <br>)."""

        response = self.generate(prompt, system_prompt)
        
        try:
            start = response.find('[')
            end = response.rfind(']') + 1
            if start >= 0 and end > start:
                json_str = response[start:end]
                activities = json.loads(json_str)
                for act in activities:
                    if 'description' in act:
                        act['description'] = self._clean_html_tags(act['description'])
                    if 'materials' in act:
                        act['materials'] = self._clean_html_tags(act['materials'])
                if len(activities) >= 5:
                    return activities
        except json.JSONDecodeError:
            pass
        
        return self._default_activities_detailed(topic, subtopics, chapter_num)
    
    def _clean_html_tags(self, text: str) -> str:
        """Remove HTML tags and convert to plain text with proper formatting"""
        if not text:
            return text
        # Convert <br> tags to newlines
        text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
        # Remove any other HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        # Fix multiple newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text
    
    def generate_lesson_outcomes(
        self,
        topic: str,
        subtopics: List[str],
        clo: str,
    ) -> List[str]:
        """Generate HIGH-QUALITY lesson learning outcomes"""
        
        subs_text = ', '.join(subtopics) if subtopics else topic
        
        system_prompt = """You are an expert curriculum designer creating specific, measurable learning outcomes.
Each outcome must:
- Start with a specific Bloom's Taxonomy action verb
- Be directly related to the topic and subtopics
- Be achievable in one lesson
- Be specific (not generic)
Return ONLY a JSON array of 3-4 strings."""

        prompt = f"""Generate 3-4 SPECIFIC lesson learning outcomes for:

TOPIC: {topic}
SUB-TOPICS: {subs_text}
COURSE LEARNING OUTCOME: {clo}

Action verbs to use (choose appropriate ones):
- Knowledge: Define, List, Identify, Describe
- Comprehension: Explain, Differentiate, Compare, Summarize
- Application: Apply, Demonstrate, Implement, Use
- Analysis: Analyze, Examine, Distinguish, Evaluate
- Synthesis: Design, Create, Develop, Construct

Example format (for Cloud Computing topic):
["Define cloud computing and differentiate it from traditional on-premise computing",
"Explain the key characteristics of cloud computing including on-demand service and resource pooling",
"Identify real-world examples of cloud services and their applications"]

Return ONLY a JSON array for {topic}:"""

        response = self.generate(prompt, system_prompt)
        
        try:
            start = response.find('[')
            end = response.rfind(']') + 1
            if start >= 0 and end > start:
                json_str = response[start:end]
                outcomes = json.loads(json_str)
                if len(outcomes) >= 3:
                    return outcomes
        except json.JSONDecodeError:
            pass
        
        # High-quality fallback outcomes
        return [
            f"Define and explain the fundamental concepts of {topic}",
            f"Identify and describe the key components and principles of {topic}",
            f"Apply knowledge of {topic} to analyze practical scenarios",
        ]
    
    def _default_activities_detailed(self, topic: str, subtopics: List[str], chapter_num: int) -> List[Dict[str, str]]:
        """Generate detailed default activities matching the template quality"""
        subs_bullets = "\n• ".join(subtopics) if subtopics else topic
        subs_list = ", ".join(subtopics[:3]) if subtopics else topic
        
        return [
            {
                'duration': '10-15 minutes', 
                'title': 'Introduction', 
                'description': f'**Introduction:**\n\nGreet students when they are already in class.\n\nAsk students about their understanding of {topic} and any prior experiences they may have.\n\nDiscuss the importance and relevance of {topic} in the field.', 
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
                'description': f'**Activity 1:**\n\nStudents are asked to identify real-world examples related to {topic}.\n\n**Activity 2:**\n\nGroup discussion on the applications and implications of {subs_list}.\n\n**Purpose:**\n\nTo reinforce understanding by connecting concepts to real-world applications and encourage active participation.', 
                'materials': 'PPT slides\n\nClassroom discussion\n\nEncourage students to participate'
            },
            {
                'duration': '25 minutes', 
                'title': 'Assessment Discussion', 
                'description': f'**Assignment and Assessment Discussion:**\n\n**Activity:**\n\nQ&A session where students discuss key aspects of {topic} and potential applications.\n\n**Purpose:**\n\nTo assess students\' understanding of {topic} concepts.', 
                'materials': 'PPT slides\n\nClassroom'
            },
            {
                'duration': '20 minutes', 
                'title': 'Summary', 
                'description': f'**Summary:**\n\nConduct a reflection activity where students discuss which aspect of {topic} they find most relevant to their future careers.\n\n**Purpose:**\n\nTo synthesize what students have learned and articulate their thoughts.', 
                'materials': 'PPT slides\n\nEncourage students to participate'
            },
        ]
    
    def _default_activities(self, topic: str, subtopics: List[str]) -> List[Dict[str, str]]:
        """Backward compatibility - redirect to detailed version"""
        return self._default_activities_detailed(topic, subtopics, 1)
    
    def extract_document_data_with_llm(self, document_content: str, doc_type: str) -> Dict[str, Any]:
        """Extract structured data from document using LLM"""
        
        system_prompt = """You are an expert at extracting structured data from educational documents.
Extract information accurately and return ONLY valid JSON, no other text."""

        prompt = f"""Extract the following information from this {doc_type} document and return as JSON:

DOCUMENT CONTENT:
{document_content[:8000]}

Return this EXACT JSON structure:
{{
    "course_name": "Full course name",
    "course_code": "Course code like CCS20704",
    "programme": "Programme name",
    "faculty": "Faculty name",
    "department": "Department name",
    "prerequisite": "Prerequisite courses or None",
    "synopsis": "Course synopsis/description",
    "clos": [
        {{"number": 1, "description": "CLO1 description with taxonomy level"}},
        {{"number": 2, "description": "CLO2 description with taxonomy level"}},
        {{"number": 3, "description": "CLO3 description with taxonomy level"}}
    ],
    "assessments": [
        {{"name": "Test", "weight": "20%", "description": "Written test"}},
        {{"name": "Lab Report", "weight": "15%", "description": "Lab practical report"}},
        {{"name": "Practical", "weight": "25%", "description": "Lab practical assessment"}},
        {{"name": "Final Project", "weight": "40%", "description": "Final project"}}
    ],
    "references": {{
        "main": "Main reference book with author and year",
        "additional": "Additional references"
    }},
    "weekly_plan": [
        {{"week": 1, "topic": "CHAPTER 1: Topic Name", "subtopics": ["Subtopic 1", "Subtopic 2"], "clo": "CO1", "task": "Case study/Lab Practical", "reading": "Slides/lab demo"}},
        {{"week": 2, "topic": "CHAPTER 1: Topic Name (cont.)", "subtopics": ["Subtopic 3", "Subtopic 4"], "clo": "CO1", "task": "Case study/Lab Practical", "reading": "Slides/lab demo"}}
    ]
}}

Extract ALL weeks from the document (typically 14 weeks). Be accurate with course codes, CLOs, and topics."""

        response = self.generate(prompt, system_prompt)
        
        # Parse JSON from response
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                json_str = response[start:end]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass
        
        # Return empty dict if parsing fails
        return {
            "course_name": "",
            "course_code": "",
            "synopsis": "",
            "clos": [],
            "weekly_plan": [],
            "references": {"main": "", "additional": ""},
            "assessments": []
        }
    
    def test_connection(self) -> bool:
        """Test if API connection works"""
        try:
            response = self.generate("Say 'Hello' in one word.")
            return len(response) > 0
        except:
            return False
    
    def get_total_tokens(self) -> int:
        """Get total tokens used in this session"""
        return self.total_tokens
