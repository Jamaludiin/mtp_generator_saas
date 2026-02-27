"""
Views for Generator app.
"""
import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.core.files.base import ContentFile
from django.conf import settings

from .models import GenerationRequest, UploadedDocument
from .forms import MTPGeneratorForm, SOWGeneratorForm
from .services.document_parser import DocumentExtractor
from .services.mtp_engine import MTPEngine
from .services.mtp_docx_gen import MTPDocxGenerator
from .services.mtp_markdown_gen import MTPMarkdownGenerator
from .services.sow_generator import SOWGenerator
from core.llm import GroqLLMService


@login_required
def generator_home(request):
    """Generator home page with tabs for MTP and SOW."""
    user = request.user
    limits = user.get_tier_limits()
    
    # Get recent generations
    recent_requests = GenerationRequest.objects.filter(user=user).order_by('-created_at')[:10]
    
    context = {
        'mtp_form': MTPGeneratorForm(),
        'sow_form': SOWGeneratorForm(),
        'recent_requests': recent_requests,
        'can_generate_mtp': user.can_generate_mtp(),
        'can_generate_sow': user.can_generate_sow(),
        'mtp_remaining': limits['mtp_limit'] - user.mtp_generated_this_month if limits['mtp_limit'] != -1 else 'Unlimited',
        'sow_remaining': limits['sow_limit'] - user.sow_generated_this_month if limits['sow_limit'] != -1 else 'Unlimited',
        'tier': user.subscription_tier,
    }
    return render(request, 'generator/home.html', context)


@login_required
@require_http_methods(["POST"])
def generate_mtp(request):
    """Generate MTP from uploaded files."""
    user = request.user
    
    # Check if user can generate
    if not user.can_generate_mtp():
        messages.error(request, 'You have reached your monthly MTP generation limit. Please upgrade your plan.')
        return redirect('generator:home')
    
    form = MTPGeneratorForm(request.POST, request.FILES)
    
    if not form.is_valid():
        messages.error(request, 'Please fix the errors in the form.')
        return render(request, 'generator/home.html', {
            'mtp_form': form,
            'sow_form': SOWGeneratorForm(),
        })
    
    start_time = time.time()
    
    # Create generation request
    gen_request = GenerationRequest.objects.create(
        user=user,
        type='mtp',
        status='processing',
        llm_provider='groq',
        llm_model=settings.GROQ_MODEL,
    )
    
    try:
        # Parse uploaded files
        cis_file = form.cleaned_data['cis_file']
        sow_file = form.cleaned_data.get('sow_file')  # Optional now
        
        # Read CIS file content
        cis_file.seek(0)
        cis_bytes = cis_file.read()
        cis_file.seek(0)  # Reset for saving
        
        # Extract content from bytes
        from pathlib import Path
        from io import BytesIO
        
        cis_ext = Path(cis_file.name).suffix.lower()
        if cis_ext in ['.md', '.txt']:
            cis_content = cis_bytes.decode('utf-8')
        elif cis_ext == '.docx':
            from docx import Document as DocxDocument
            doc = DocxDocument(BytesIO(cis_bytes))
            content_parts = []
            for para in doc.paragraphs:
                content_parts.append(para.text)
            for table in doc.tables:
                for row in table.rows:
                    row_text = ' | '.join([cell.text.strip() for cell in row.cells])
                    content_parts.append(row_text)
            cis_content = '\n'.join(content_parts)
        else:
            cis_content = cis_bytes.decode('utf-8', errors='ignore')
        
        # Handle optional SOW file
        sow_content = ""
        if sow_file:
            sow_file.seek(0)
            sow_bytes = sow_file.read()
            sow_file.seek(0)  # Reset for saving
            
            sow_ext = Path(sow_file.name).suffix.lower()
            if sow_ext in ['.md', '.txt']:
                sow_content = sow_bytes.decode('utf-8')
            elif sow_ext == '.docx':
                from docx import Document as DocxDocument
                doc = DocxDocument(BytesIO(sow_bytes))
                content_parts = []
                for para in doc.paragraphs:
                    content_parts.append(para.text)
                for table in doc.tables:
                    for row in table.rows:
                        row_text = ' | '.join([cell.text.strip() for cell in row.cells])
                        content_parts.append(row_text)
                sow_content = '\n'.join(content_parts)
            else:
                sow_content = sow_bytes.decode('utf-8', errors='ignore')
        
        print(f"[DEBUG] CIS content length: {len(cis_content)}")
        print(f"[DEBUG] SOW content length: {len(sow_content) if sow_content else 'No SOW provided'}")
        print(f"[DEBUG] CIS first 500 chars: {cis_content[:500]}")
        
        # Store uploaded documents
        UploadedDocument.objects.create(
            user=user,
            generation_request=gen_request,
            doc_type='cis',
            file=cis_file,
            original_filename=cis_file.name,
            content_text=cis_content[:5000]
        )
        if sow_file:
            UploadedDocument.objects.create(
                user=user,
                generation_request=gen_request,
                doc_type='sow',
                file=sow_file,
                original_filename=sow_file.name,
                content_text=sow_content[:5000]
            )
        
        # Initialize LLM service
        llm_service = None
        if settings.GROQ_API_KEY:
            llm_service = GroqLLMService(api_key=settings.GROQ_API_KEY)
            print(f"[DEBUG] LLM Service initialized with API key")
        else:
            print(f"[DEBUG] No GROQ_API_KEY found!")
        
        # Initialize MTP engine with the EXACT same flow as desktop app
        engine = MTPEngine(llm_service=llm_service)
        
        # Load content exactly like desktop app does
        engine.cis_raw_content = cis_content
        engine.sow_raw_content = sow_content
        
        # Also do regex extraction as fallback (like desktop app)
        from .services.mtp_engine import DocumentExtractor as EngineExtractor
        engine.cis_data = EngineExtractor.from_content(cis_content).extract()
        engine.sow_data = EngineExtractor.from_content(sow_content).extract()
        
        print(f"[DEBUG] CIS Data extracted: {engine.cis_data.get('course_name', 'N/A')}")
        print(f"[DEBUG] SOW Data extracted: {len(engine.sow_data.get('weekly_plan', []))} weeks")
        
        # Get form settings
        mtp_settings = {
            'lecturer': form.cleaned_data.get('lecturer', ''),
            'programme_manager': form.cleaned_data.get('programme_manager', ''),
            'hod': form.cleaned_data.get('hod', ''),
            'venue': form.cleaned_data.get('venue', 'A0712 / A0713'),
            'total_students': form.cleaned_data.get('total_students', '20'),
            'lecture_time': form.cleaned_data.get('lecture_time', '2:00pm - 3:00pm'),
            'lab_time': form.cleaned_data.get('lab_time', '2:30pm - 5:30pm'),
        }
        
        # Generate MTP
        mtp_data = engine.generate_mtp(mtp_settings)
        
        # Update request info
        course_code = mtp_data.get('course_code', 'MTP')
        gen_request.course_code = course_code
        gen_request.course_name = mtp_data.get('course_name', '')
        
        # Generate outputs
        # Markdown
        md_generator = MTPMarkdownGenerator(mtp_data)
        md_content = md_generator.generate()
        gen_request.markdown_file.save(
            f'MTP_{course_code}.md',
            ContentFile(md_content.encode('utf-8'))
        )
        
        # Word document
        docx_generator = MTPDocxGenerator(mtp_data)
        docx_bytes = docx_generator.save_to_bytes()
        gen_request.docx_file.save(
            f'MTP_{course_code}.docx',
            ContentFile(docx_bytes)
        )
        
        # Update tokens
        if llm_service:
            gen_request.tokens_used = llm_service.get_total_tokens()
        
        # Mark complete
        gen_request.status = 'completed'
        gen_request.completed_at = timezone.now()
        gen_request.processing_time_ms = int((time.time() - start_time) * 1000)
        gen_request.save()
        
        # Update user usage
        user.increment_usage('mtp', gen_request.tokens_used)
        
        messages.success(request, f'MTP generated successfully for {mtp_data.get("course_name", "course")}!')
        
        # Return to home with HTMX or redirect
        if request.htmx:
            return render(request, 'generator/partials/generation_result.html', {
                'request': gen_request,
                'success': True,
            })
        
        return redirect('generator:home')
    
    except Exception as e:
        gen_request.status = 'failed'
        gen_request.error_message = str(e)
        gen_request.save()
        
        messages.error(request, f'Generation failed: {str(e)}')
        return redirect('generator:home')


@login_required
@require_http_methods(["POST"])
def generate_sow(request):
    """Generate SOW from uploaded CIS file."""
    user = request.user
    
    if not user.can_generate_sow():
        messages.error(request, 'You have reached your monthly SOW generation limit. Please upgrade your plan.')
        return redirect('generator:home')
    
    form = SOWGeneratorForm(request.POST, request.FILES)
    
    if not form.is_valid():
        messages.error(request, 'Please fix the errors in the form.')
        return render(request, 'generator/home.html', {
            'mtp_form': MTPGeneratorForm(),
            'sow_form': form,
        })
    
    start_time = time.time()
    
    gen_request = GenerationRequest.objects.create(
        user=user,
        type='sow',
        status='processing',
        llm_provider='groq',
        llm_model=settings.GROQ_MODEL,
    )
    
    try:
        # Parse CIS file
        cis_file = form.cleaned_data['cis_file']
        cis_extractor = DocumentExtractor.from_file_obj(cis_file, cis_file.name)
        cis_content = cis_extractor.content
        cis_data = cis_extractor.extract()
        
        # Store uploaded document
        UploadedDocument.objects.create(
            user=user,
            generation_request=gen_request,
            doc_type='cis',
            file=cis_file,
            original_filename=cis_file.name,
            content_text=cis_content[:5000]
        )
        
        # Add form data
        cis_data['semester'] = form.cleaned_data.get('semester', '')
        cis_data['faculty'] = form.cleaned_data.get('faculty', 'FISE')
        cis_data['department'] = form.cleaned_data.get('department', 'Information Sciences & Computing')
        
        course_code = cis_data.get('course_code', 'SOW')
        gen_request.course_code = course_code
        gen_request.course_name = cis_data.get('course_name', '')
        
        # Initialize SOW generator
        llm_service = None
        if settings.GROQ_API_KEY:
            llm_service = GroqLLMService(api_key=settings.GROQ_API_KEY)
        
        sow_generator = SOWGenerator(llm_service=llm_service)
        
        # Generate Markdown
        md_content = sow_generator.generate_markdown(cis_data)
        gen_request.markdown_file.save(
            f'SOW_{course_code}.md',
            ContentFile(md_content.encode('utf-8'))
        )
        
        # Generate Word document
        docx_bytes = sow_generator.generate_docx(cis_data)
        gen_request.docx_file.save(
            f'SOW_{course_code}.docx',
            ContentFile(docx_bytes)
        )
        
        # Mark complete
        gen_request.status = 'completed'
        gen_request.completed_at = timezone.now()
        gen_request.processing_time_ms = int((time.time() - start_time) * 1000)
        gen_request.save()
        
        # Update user usage
        user.increment_usage('sow', 0)
        
        messages.success(request, f'SOW generated successfully for {cis_data.get("course_name", "course")}!')
        
        if request.htmx:
            return render(request, 'generator/partials/generation_result.html', {
                'request': gen_request,
                'success': True,
            })
        
        return redirect('generator:home')
    
    except Exception as e:
        gen_request.status = 'failed'
        gen_request.error_message = str(e)
        gen_request.save()
        
        messages.error(request, f'Generation failed: {str(e)}')
        return redirect('generator:home')


@login_required
def download_file(request, request_id, file_type):
    """Download generated file."""
    gen_request = get_object_or_404(GenerationRequest, id=request_id, user=request.user)
    
    if file_type == 'markdown':
        if not gen_request.markdown_file:
            messages.error(request, 'Markdown file not available.')
            return redirect('generator:home')
        
        response = HttpResponse(gen_request.markdown_file.read(), content_type='text/markdown')
        response['Content-Disposition'] = f'attachment; filename="{gen_request.markdown_file.name.split("/")[-1]}"'
        return response
    
    elif file_type == 'docx':
        if not gen_request.docx_file:
            messages.error(request, 'Word file not available.')
            return redirect('generator:home')
        
        response = HttpResponse(
            gen_request.docx_file.read(),
            content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )
        response['Content-Disposition'] = f'attachment; filename="{gen_request.docx_file.name.split("/")[-1]}"'
        return response
    
    messages.error(request, 'Invalid file type.')
    return redirect('generator:home')


@login_required
def history(request):
    """View generation history."""
    requests = GenerationRequest.objects.filter(user=request.user).order_by('-created_at')
    
    return render(request, 'generator/history.html', {
        'requests': requests,
    })
